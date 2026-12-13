"""Transactional case workflows and custody. Only allowlisted fields cross into storage."""

import os
import re
import secrets
from datetime import UTC, datetime
from urllib.parse import urlsplit

from fastapi import HTTPException
from sqlalchemy import delete, func, select

from . import access, analysis, auth, engine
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
    Link,
    Report,
    Rule,
    Ticket,
    User,
    digest,
    now,
    signed,
)
from .parsers import canonical_ip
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
    "incidents": "title description severity status owner tasks completed_tasks lessons actions",
    "alerts": "status owner severity",
    "indicators": "type value source confidence severity tags status expires_at notes",
    "hunts": "title q notes host source event_type hours severity outcome since until",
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
        elif k in ("tasks", "completed_tasks", "tags", "sources"):
            if (
                not isinstance(v, list)
                or len(v) > 100
                or any(not isinstance(i, str) or len(i) > 512 for i in v)
            ):
                raise ValueError("Expected list of short strings")
        elif k in ("expires_at", "since", "until"):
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
        if k == "q" and (len(v) > 400 or len(v.split()) > 12):
            raise ValueError("Search too long")
        if k in ("title", "host") and not v.strip() and name != "hunts":
            raise ValueError("Empty name")
        out[k] = v
    return out


def indicator(d):
    value = require(d, "value")
    require(d, "source")
    kind = d["type"]
    if d.get("status", "active") not in ("active", "inactive"):
        raise ValueError("Invalid status")
    if kind == "ip":
        value = canonical_ip(value)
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
        value = parts._replace(netloc=parts.netloc.lower()).geturl()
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


def link(db, case, u, alerts, events):
    actor = u.username
    refs = set(case.data["alert_ids"])
    ev = set(case.data["event_ids"])
    more = set(ids(events))
    last_report = None
    for key in ids(alerts):
        alert = get(db, "alerts", key, actor=u, write=True)
        if alert.incident_id and alert.incident_id != case.id:
            raise HTTPException(409, "Alert already linked")
        if key not in refs:
            refs.add(key)
            if last_report is None:
                last_report = db.scalar(select(func.max(Report.id))) or 0
            alert.incident_id = case.id
            alert.data = {
                **alert.data,
                "_linked_after_report": last_report,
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
        not in "overview events alerts incidents indicators network files evidence rules hunts reviews".split()
    ):
        raise ValueError("Unsupported report")
    auth.authorize(u, scope)
    key = b.get("target_id")
    if scope == "overview" and key:
        raise ValueError("Overview does not use a target ID")
    if key is not None and scope != "rules" and (type(key) is not int or key < 1):
        raise ValueError("Invalid target ID")
    if scope == "overview":
        rows = overview(db, 24, actor=u)
    elif key:
        rows = access.present(db, u, get(db, scope, key, actor=u), flags=False)
    else:
        rows = search(db, scope, {}, limit=5 if scope == "network" else 50, actor=u, flags=False)
    if scope == "hunts":
        # Reverse case references are not part of a reusable research snapshot.
        for saved in [rows] if key else rows["items"]:
            saved.pop("incident_ids", None)
    if scope == "rules":
        rule_key = Alert.data["rule_id"].as_string()
        counts = (
            select(rule_key, func.count()).where(access.visible(db, u, Alert)).group_by(rule_key)
        )
        if key:
            counts = counts.where(rule_key == str(key))
        rows = {
            "catalog": rows,
            "alert_counts": dict(db.execute(counts).all()),
        }
    if scope == "incidents" and key:
        rows["evidence"] = [
            {
                "id": r.id,
                "sha256": r.data["sha256"],
                "last_verified": r.data.get("valid"),
                "chain_head": r.data["custody"][-1]["signature"],
            }
            for r in db.scalars(select(Evidence).where(Evidence.incident_id == int(key)))
        ]
    if scope == "overview":
        references = []
        summary = f"{rows['period']} events in 24h, {rows['open']} open alerts and {rows['active']} active cases in the visible scope."
    elif key:
        references = [f"{scope}/{key}"]
        if scope in ("incidents", "alerts"):
            references.extend(f"events/{i}" for i in rows["event_ids"])
        if scope == "incidents":
            references.extend(f"alerts/{i}" for i in rows["alert_ids"])
            references.extend(f"evidence/{item['id']}" for item in rows["evidence"])
            summary = f"{rows['title']} · {rows['status']} · {len(rows['event_ids'])} observations, {len(rows['alert_ids'])} alerts and {len(rows['evidence'])} evidence copies."
        elif scope == "alerts":
            summary = rows["reason"]
        elif scope == "files":
            summary = (
                f"{rows['type']} · {rows['size']} bytes · {len(rows['matches'])} rule matches."
            )
        elif scope == "network":
            summary = f"{rows['packet_count']} packets in {rows['duration']} seconds. {len(rows['flows'])} recorded flows."
        elif scope == "rules":
            summary = f"{rows['catalog']['title']} · {rows['alert_counts'].get(str(key), 0)} stored alerts."
        else:
            summary = f"{scope} #{key} · {rows['created_at']}"
    else:
        page = rows["catalog"] if scope == "rules" else rows
        references = [f"{scope}/{item['id']}" for item in page["items"]]
        summary = f"{len(references)} of {page['total']} recorded {scope} included."
    return Report(
        data=dict(
            title=require(b, "title"),
            _sources=access.sources(db, u, scope, key, rows),
            resource=scope,
            target_id=key,
            training=training(db),
            data=clean(rows),
            summary=summary,
            references=references,
            confidence="Requires analyst review",
            scope="Single record"
            if key
            else "24 hours and inventory"
            if scope == "overview"
            else "Latest 5 captures"
            if scope == "network"
            else "Latest 50 records",
            recommendation="Verify times and source provenance before escalation.",
            limitations="Local observations only. Redacted fields omitted.",
            author=u.username,
        )
    )


def validate_state(name, d):
    if name == "hunts":
        require(d, "title")
        if d.get("since") and d.get("until") and d["until"] <= d["since"]:
            raise ValueError("Invalid time window")
    if name == "incidents":
        if not set(d.get("completed_tasks", [])) <= set(d.get("tasks", [])):
            raise ValueError("Unknown task")
        if len(d.get("tasks", [])) != len(set(d.get("tasks", []))):
            raise ValueError("Task names must be unique")


def promote(db, u, key, b):
    hunt = get(db, "hunts", key)
    selected = ids(b.get("event_ids"))
    if not selected:
        raise ValueError("Select at least one result")
    criteria = {
        k: v
        for k, v in hunt.data.items()
        if k in {"q", "host", "event_type", "source", "severity", "hours", "since", "until"}
    }
    matches = search(db, "events", criteria, selected_ids=selected, limit=100)
    if matches["total"] != len(selected):
        raise HTTPException(409, "Selection no longer matches saved hunt")
    case = create(
        db,
        u,
        "incidents",
        dict(
            title=b.get("title") or hunt.data["title"],
            event_ids=selected,
            description=f"Reviewed results from hunt #{key}",
        ),
    )
    case.data = {**case.data, "hunt_id": key, "criteria": criteria}
    line(case, entry(u.username, "hunt", f"#{key} · {hunt.data['title']}"))
    hunt.data = {**hunt.data, "incident_ids": [*hunt.data.get("incident_ids", []), case.id]}
    return case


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
        validate_state(name, d)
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
                    "completed_tasks": [],
                    "lessons": "",
                    "event_ids": [],
                    "alert_ids": [],
                    "timeline": [entry(actor, "created", d["title"])],
                    "_members": {str(u.id): "manager"} if u.id is not None else {},
                    **d,
                }
            )
            db.add(obj)
            db.flush()
            link(db, obj, u, b.get("alert_ids", []), b.get("event_ids", []))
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
    validate_state(name, {**obj.data, **d})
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
        if obj.host != require(d, "host") and db.scalar(
            select(Event.id).where(Event.host == obj.host).limit(1)
        ):
            raise HTTPException(409, "Cannot rename a host with recorded observations")
        obj.host = d["host"] = require(d, "host")
    if name == "alerts":
        if d.get("severity", obj.data["severity"]) != obj.data["severity"]:
            require(b, "reason")
        if b.get("incident_id"):
            auth.authorize(u, "incidents", True)
            link(db, access.require_case(db, u, b["incident_id"], write=True), u, [obj.id], [])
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
        link(db, obj, u, b.get("alert_ids", []), b.get("event_ids", []))
        for k in ("note", "decision"):
            if b.get(k):
                line(obj, entry(actor, k, require(b, k)))
        for k, v in d.items():
            if v != obj.data.get(k):
                line(obj, entry(actor, k, str(v)))
    obj.data = {**obj.data, **d}
    db.flush()


def view(db, obj, *, actor=None, detail=False):
    d = access.present(db, actor, obj, detail=detail)
    if isinstance(obj, Asset):
        d["last_event"] = db.scalar(select(func.max(Event.timestamp)).where(Event.host == obj.host))
        d["sources"] = sorted(
            set(d["sources"])
            | set(db.scalars(select(Event.source).where(Event.host == obj.host).distinct()))
        )
    return d


def detail(db, obj, *, actor=None):
    result = view(db, obj, actor=actor, detail=True)
    if isinstance(obj, Asset):
        result["event_count"] = db.scalar(
            select(func.count()).select_from(Event).where(Event.host == obj.host)
        )
        result["open_alerts"] = db.scalar(
            select(func.count())
            .select_from(Alert)
            .where(
                access.visible(db, actor, Alert),
                Alert.data["host"].as_string() == obj.host,
                Alert.data["status"].as_string().not_in(["Resolved", "False Positive"]),
            )
        )
        result["incident_ids"] = list(
            db.scalars(
                select(CaseEvent.incident_id)
                .join(Event)
                .where(Event.host == obj.host, CaseEvent.incident_id.in_(access.case_ids(actor)))
                .distinct()
                .limit(100)
            )
        )
        result["monitoring"] = "Last observation only" if result["last_event"] else "Never observed"
    if isinstance(obj, Incident):
        result["hosts"] = list(
            db.scalars(
                select(Event.host)
                .join(CaseEvent)
                .where(CaseEvent.incident_id == obj.id)
                .distinct()
                .order_by(Event.host)
            )
        )
        result["evidence_ids"] = (
            []
            if actor and actor.role == "Viewer"
            else list(db.scalars(select(Evidence.id).where(Evidence.incident_id == obj.id)))
        )
    if isinstance(obj, Event):
        result["alert_ids"] = list(
            db.scalars(
                select(Link.alert_id)
                .join(Alert)
                .where(Link.event_id == obj.id, access.visible(db, actor, Alert))
            )
        )
        result["related_ids"] = (
            list(
                db.scalars(
                    select(Event.id)
                    .where(
                        Event.host == obj.host, Event.id != obj.id, Event.timestamp <= obj.timestamp
                    )
                    .order_by(Event.timestamp.desc(), Event.id.desc())
                    .limit(8)
                )
            )
            if obj.host != "unknown"
            else []
        )
    return result


def manifest(obj):
    receipt = {k: obj.data[k] for k in ("size", "sha256", "sha512", "source", "owner", "custody")}
    receipt.update(
        schema="sentinel-custody-1",
        incident_id=obj.incident_id,
        evidence_id=obj.id,
        chain_head=receipt["custody"][-1]["signature"],
    )
    receipt["checksum_sha256"] = signed("", receipt)
    return receipt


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
    owner = chain[0].get("actor") if chain else None
    for item in chain[1:]:
        if item.get("action") == "transfer":
            intact &= item.get("previous") == owner
            owner = item.get("owner")
        elif item.get("action") != "verify":
            intact = False
    intact &= (
        owner == obj.data["owner"] and bool(chain) and chain[0].get("source") == obj.data["source"]
    )
    if not re.fullmatch("[0-9a-f]{48}", obj.blob):
        intact = False
    path = DATA / obj.blob
    valid = bool(
        intact
        and not path.is_symlink()
        and path.is_file()
        and path.stat().st_size == obj.data["size"]
        and digest(path.read_bytes()) == obj.data["sha256"]
    )
    if valid:
        valid = analysis.hashes(path.read_bytes())["sha512"] == obj.data["sha512"]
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
        auth.authorize(u, "evidence", True)
        case = access.require_case(db, u, case_id, write=True)
        blob = secrets.token_hex(24)
        path = DATA / blob
        with open(path, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as f:
            db.info.setdefault("pending", []).append(path)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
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
