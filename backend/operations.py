"""Transactional case workflows and custody. Only allowlisted fields cross into storage."""

import ipaddress
import os
import re
import secrets
from datetime import UTC, datetime
from urllib.parse import urlsplit

from fastapi import HTTPException
from sqlalchemy import delete, func, select

from . import analysis, auth, engine
from .db import (
    DATA,
    Alert,
    Asset,
    Capture,
    CaseEvent,
    Event,
    Evidence,
    File,
    Finding,
    Hunt,
    Incident,
    Indicator,
    Report,
    Rule,
    Ticket,
    User,
    digest,
    now,
    signed,
)
from .search import clean, get, overview, search, stamp, training

STATES = {
    "alerts": ["New", "Acknowledged", "Investigating", "Escalated", "Resolved", "False Positive"],
    "incidents": [
        "New",
        "Triage",
        "Investigation",
        "Containment Planning",
        "Remediation Planning",
        "Recovery",
        "Closed",
    ],
}
FIELDS = {
    "assets": "host os address environment owner criticality type expected sources",
    "incidents": "title description severity status owner tasks lessons actions",
    "alerts": "status owner severity",
    "indicators": "type value source confidence severity tags status expires_at notes",
    "hunts": "title q notes host source event_type hours severity outcome",
    "users": "role enabled",
    "rules": "enabled",
    "reviews": "status",
}


def require(b, k):
    if not isinstance(b.get(k), str) or not b[k].strip():
        raise ValueError(f"{k} required")
    return b[k].strip()


def fields(name, b):
    out = {}
    for k in FIELDS[name].split():
        if k not in b:
            continue
        v = b[k]
        if k in ("expected", "enabled"):
            if type(v) is not bool:
                raise ValueError("Expected boolean")
        elif k in ("tasks", "tags", "sources"):
            if (
                not isinstance(v, list)
                or len(v) > 100
                or any(not isinstance(i, str) or len(i) > 512 for i in v)
            ):
                raise ValueError("Expected list of short strings")
        elif k == "expires_at":
            v = stamp(v) if v else None
        elif k in ("hours", "confidence"):
            v = int(v or 0)
            if v < 0 or v > (100 if k == "confidence" else 87600):
                raise ValueError("Outside allowed range")
        elif not isinstance(v, str) or len(v) > 4096:
            raise ValueError("Invalid text field")
        if (
            k == "severity"
            and v
            and v not in ("informational", "low", "medium", "high", "critical")
        ):
            raise ValueError("Unknown severity")
        if k == "role" and v not in auth.RIGHTS:
            raise ValueError("Unknown role")
        if k == "status" and name in STATES and v not in STATES[name]:
            raise ValueError("Unknown state")
        out[k] = v
    return out


def indicator(d):
    value = require(d, "value")
    require(d, "source")
    kind = d["type"]
    if d.get("status", "active") not in ("active", "inactive"):
        raise ValueError("Invalid status")
    if kind == "ip":
        value = str(ipaddress.ip_address(value))
    elif kind == "hash":
        value = value.lower()
        if len(value) not in (32, 40, 64, 128) or not re.fullmatch("[0-9a-f]+", value):
            raise ValueError("Invalid digest")
    elif kind == "domain":
        value = value.lower().rstrip(".")
        if not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9-]{1,63}\.)+[a-z]{2,63}", value):
            raise ValueError("Invalid domain")
    elif kind == "url":
        parts = urlsplit(value)
        if (
            parts.scheme not in ("http", "https")
            or not parts.hostname
            or parts.username is not None
            or parts.query
            or parts.fragment
            or len(value) > 1024
        ):
            raise ValueError("Use URL without credentials, query or fragment")
    else:
        raise ValueError("Unknown indicator type")
    d.update(value=value, reviewed_at=now())
    return value


def entry(actor, kind, text, time=None):
    return dict(actor=actor, kind=kind, text=text, time=time or now())


def line(case, item):
    case.data = {**case.data, "timeline": [*case.data["timeline"], item]}


def ids(items):
    if not isinstance(items, list) or len(items) > 100:
        raise ValueError("Supply up to 100 identifiers")
    return list(dict.fromkeys(map(int, items)))


def link(db, case, actor, alerts, events):
    refs = set(case.data["alert_ids"])
    ev = set(case.data["event_ids"])
    more = set(ids(events))
    for key in ids(alerts):
        alert = get(db, "alerts", key)
        if alert.incident_id and alert.incident_id != case.id:
            raise HTTPException(409, "Alert already linked")
        if key not in refs:
            refs.add(key)
            alert.incident_id = case.id
            alert.data = {
                **alert.data,
                "history": [*alert.data["history"], entry(actor, "incident", str(case.id))],
            }
            more.update(alert.data["event_ids"])
            line(case, entry(actor, "alert", f"#{key} {alert.data['title']}", alert.created_at))
    for key in sorted(more - ev):
        event = get(db, "events", key)
        db.add(CaseEvent(incident_id=case.id, event_id=key))
        line(
            case,
            entry(
                actor,
                "event",
                f"#{key} {event.host} · {event.event_type} · ingested {event.created_at}",
                event.timestamp,
            ),
        )
    case.data = {**case.data, "alert_ids": sorted(refs), "event_ids": sorted(ev | more)}


def rule(b):
    text = require(b, "definition")
    kind = b["kind"]
    if kind == "yara":
        d = analysis.yara_rule(text)
    elif kind == "sigma":
        d = engine.sigma(text)
    else:
        raise ValueError("Unknown rule family")
    return {
        **d,
        "kind": kind,
        "definition": text,
        "enabled": True,
        "source": b.get("source") or d["source"],
        "license": b.get("license") or d["license"],
    }


def report(db, u, b):
    scope = require(b, "resource")
    if (
        scope
        not in "overview events alerts incidents indicators network files evidence rules".split()
    ):
        raise ValueError("Unsupported report")
    auth.authorize(u, scope)
    key = b.get("target_id")
    if scope == "overview":
        rows = overview(db, 24)
    elif key:
        rows = get(db, scope, key).view()
    else:
        rows = search(db, scope, {}, limit=50)
    if scope == "rules":
        rows = {
            "catalog": rows,
            "alert_counts": dict(
                db.execute(
                    select(Alert.data["rule_id"].as_string(), func.count()).group_by(
                        Alert.data["rule_id"].as_string()
                    )
                ).all()
            ),
        }
    if scope == "incidents" and key:
        rows["evidence"] = [
            {"id": r.id, "sha256": r.data["sha256"]}
            for r in db.scalars(select(Evidence).where(Evidence.incident_id == int(key)))
        ]
    return Report(
        data=dict(
            title=require(b, "title"),
            resource=scope,
            target_id=key,
            training=training(db),
            data=clean(rows),
            confidence="Requires analyst review",
            scope="Single record"
            if key
            else "24 hours and inventory"
            if scope == "overview"
            else "Latest 50 records",
            recommendation="Verify times and source provenance before escalation.",
            limitations="Local observations only. Redacted fields omitted.",
            author=u.username,
        )
    )


def create(db, u, name, b):
    actor = u.username
    if name == "reports":
        obj = report(db, u, b)
    elif name == "rules":
        d = rule(b)
        if d["kind"] == "yara":
            current = [r.data for r in db.scalars(select(Rule)) if r.data["kind"] == "yara"]
            analysis.static(b"SENTINEL_TEST", [*current, d])
        obj = Rule(key=d["id"], data=d)
    elif name == "reviews":
        obj = review(b)
    elif name in FIELDS and name != "alerts":
        d = fields(name, b)
        if name == "users":
            username = require(b, "username")
            if not re.fullmatch("[A-Za-z0-9._-]{2,64}", username):
                raise ValueError("Invalid username")
            obj = User(
                username=username,
                role=d.get("role", "Viewer"),
                password_hash=auth.password(require(b, "password")),
            )
        elif name == "assets":
            obj = Asset(
                host=require(d, "host"),
                data={
                    "expected": False,
                    "sources": [],
                    "criticality": "medium",
                    **d,
                    "host": require(d, "host"),
                },
            )
        elif name == "indicators":
            value = indicator(d)
            obj = Indicator(
                value=value,
                data={"confidence": 50, "severity": "medium", "tags": [], "status": "active", **d},
            )
        elif name == "hunts":
            require(d, "title")
            obj = Hunt(data={"q": "", "notes": "", "hours": 0, **d})
        else:
            require(d, "title")
            obj = Incident(
                data={
                    "status": "New",
                    "description": "",
                    "owner": "",
                    "severity": "medium",
                    "tasks": [],
                    "lessons": "",
                    "event_ids": [],
                    "alert_ids": [],
                    "timeline": [entry(actor, "created", d["title"])],
                    **d,
                }
            )
            db.add(obj)
            db.flush()
            link(db, obj, actor, b.get("alert_ids", []), b.get("event_ids", []))
    else:
        raise HTTPException(405, "Read only")
    db.add(obj)
    db.flush()
    return obj


def change(db, u, name, obj, b):
    if name not in FIELDS:
        raise HTTPException(405, "Read only")
    d = fields(name, b)
    actor = u.username
    if name == "rules" and d.get("enabled") and obj.data["kind"] == "yara":
        current = [
            r.data for r in db.scalars(select(Rule)) if r.data["kind"] == "yara" and r.id != obj.id
        ]
        analysis.static(b"SENTINEL_TEST", [*current, {**obj.data, "enabled": True}])
    if name == "users":
        if u.id == obj.id:
            raise ValueError("Cannot modify your own role or access")
        for k, v in d.items():
            setattr(obj, k, v)
        db.execute(delete(Ticket).where(Ticket.user_id == obj.id))
        return
    if name == "indicators":
        d = {**obj.data, **d}
        obj.value = indicator(d)
    if name == "assets" and "host" in d:
        obj.host = d["host"] = require(d, "host")
    if name == "alerts":
        if d.get("severity", obj.data["severity"]) != obj.data["severity"]:
            require(b, "reason")
        if b.get("incident_id"):
            link(db, get(db, "incidents", b["incident_id"]), actor, [obj.id], [])
        if b.get("note"):
            d["notes"] = [*obj.data["notes"], require(b, "note")]
        if d.get("status") in ("Resolved", "False Positive") and "minutes" not in obj.data:
            d["minutes"] = (
                datetime.now(UTC) - datetime.fromisoformat(obj.created_at)
            ).total_seconds() / 60
        d["history"] = [
            *obj.data["history"],
            entry(
                actor,
                "update",
                str(
                    {
                        k: v
                        for k, v in b.items()
                        if k in ("owner", "severity", "status", "reason", "note")
                    }
                ),
            ),
        ]
    if name == "incidents":
        link(db, obj, actor, b.get("alert_ids", []), b.get("event_ids", []))
        for k in ("note", "decision"):
            if b.get(k):
                line(obj, entry(actor, k, require(b, k)))
        for k, v in d.items():
            if v != obj.data.get(k):
                line(obj, entry(actor, k, str(v)))
    obj.data = {**obj.data, **d}
    db.flush()


def view(db, obj):
    d = obj.view()
    if isinstance(obj, Asset):
        d["last_event"] = db.scalar(select(func.max(Event.timestamp)).where(Event.host == obj.host))
        d["sources"] = sorted(
            set(d["sources"])
            | set(db.scalars(select(Event.source).where(Event.host == obj.host).distinct()))
        )
    return d


def custody(obj, action, actor, **extra):
    chain = obj.data["custody"]
    record = dict(
        action=action,
        time=now(),
        actor=actor,
        sha256=obj.data["sha256"],
        incident_id=obj.incident_id,
        evidence_id=obj.id,
        **extra,
    )
    sig = signed(chain[-1].get("signature", "") if chain else "", record)
    obj.data = {**obj.data, "custody": [*chain, {**record, "signature": sig}]}


def verify(obj, actor):
    prev = ""
    chain = obj.data["custody"]
    intact = bool(chain) and chain[0].get("action") == "receive"
    for item in obj.data["custody"]:
        prev = signed(prev, {k: v for k, v in item.items() if k != "signature"})
        intact &= (
            prev == item.get("signature")
            and item.get("sha256") == obj.data["sha256"]
            and item.get("incident_id") == obj.incident_id
            and item.get("evidence_id") == obj.id
        )
    path = DATA / obj.blob
    valid = bool(
        intact
        and not path.is_symlink()
        and path.is_file()
        and path.stat().st_size == obj.data["size"]
        and digest(path.read_bytes()) == obj.data["sha256"]
    )
    custody(obj, "verify", actor, valid=valid)
    obj.data = {**obj.data, "valid": valid}
    return obj.view()


def upload(db, u, name, filename, data, case_id=None, source=None):
    if not 0 < len(data) <= analysis.MAX_BYTES:
        raise ValueError("Upload 1 byte to 8 MiB")
    base = dict(name=filename[:180], size=len(data))
    if name == "network":
        obj = Capture(data={**base, **analysis.pcap(data), "sha256": digest(data)})
    elif name == "files":
        rules = [r.data for r in db.scalars(select(Rule)) if r.data["kind"] == "yara"]
        obj = File(data={**base, **analysis.static(data, rules)})
    else:
        case = get(db, "incidents", case_id)
        blob = secrets.token_hex(24)
        path = DATA / blob
        with open(path, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as f:
            db.info.setdefault("pending", []).append(path)
            f.write(data)
        obj = Evidence(
            blob=blob,
            incident_id=case.id,
            data={
                **base,
                **analysis.hashes(data),
                "type": analysis._identify(data)[0],
                "incident_id": case.id,
                "source": source,
                "owner": u.username,
                "custody": [],
            },
        )
        db.add(obj)
        db.flush()
        custody(obj, "receive", u.username, source=source)
        line(case, entry(u.username, "evidence", f"#{obj.id} {obj.data['sha256']}"))
    db.add(obj)
    db.flush()
    return obj


def review(b):
    checks = {
        "firewall": ("enabled", "Confirm firewall policy"),
        "updates": ("current", "Review patch records"),
        "ssh_root": ("disabled", "Review privileged remote access"),
        "mfa": ("enabled", "Review second factor enrollment"),
        "public_write": ("disabled", "Review write permissions"),
        "services_reviewed": ("yes", "Review the approved service inventory"),
    }
    results = [
        dict(
            control=k,
            evidence=b[k],
            expected=v,
            priority="high" if b[k] != v else "informational",
            recommendation=rec,
            reference="CIS Controls v8",
        )
        for k, (v, rec) in checks.items()
        if k in b and isinstance(b[k], str)
    ]
    if not results:
        raise ValueError("No recognized reported settings")
    return Finding(data=dict(source=require(b, "source"), results=results, status="New"))
