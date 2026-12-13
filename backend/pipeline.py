"""Bounded replay and duplicate-resistant batch import."""

import os
import time
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa

from . import analysis, engine, parsers
from .db import (
    Alert,
    Asset,
    CaseEvent,
    Event,
    Evidence,
    Incident,
    Indicator,
    Link,
    Rule,
    Source,
    audit,
    digest,
    now,
)

HISTORY_LIMIT = 5_000
RESCAN_LIMIT = 25_000
EXPECTED_LIMIT = 200


def _limit(setting, default, ceiling):
    value = os.environ.get(setting, str(default))
    if not (
        value.isascii()
        and value.isdecimal()
        and len(value) <= 5
        and default <= int(value) <= ceiling
    ):
        raise ValueError(f"{setting} must be an integer between {default} and {ceiling}")
    return int(value)


def replay_limits():
    return (
        _limit("SENTINEL_HISTORY_LIMIT", HISTORY_LIMIT, 20_000),
        _limit("SENTINEL_RESCAN_LIMIT", RESCAN_LIMIT, 50_000),
    )


def _rule_event(row):
    # Raw inputs are not a rule field. Avoid keeping large nested source
    # documents in memory throughout a replay. The stored record stays intact.
    event = row.view()
    event.pop("raw_event", None)
    return event


def initialize(db):
    replay_limits()

    known = set(db.scalars(sa.select(Rule.key)))
    for rule in engine.RULES:
        if rule["id"] not in known:
            db.add(Rule(key=rule["id"], data={**rule, "kind": "builtin", "license": "MIT"}))
    if not known:
        lab = analysis.yara_rule(analysis.MARKER)
        db.add(
            Rule(
                key=lab["id"],
                data={**lab, "enabled": True, "license": "MIT", "source": "CYBER SENTINEL"},
            )
        )
        db.flush()


def views(db, model):
    return [r.view() for r in db.scalars(sa.select(model))]


def existing(db, model, keys):
    found = set()
    for i in range(0, len(keys), 500):
        found.update(
            db.scalars(sa.select(model.fingerprint).where(model.fingerprint.in_(keys[i : i + 500])))
        )
    return found


def newer_evidence(db, report):
    """Compare an already authorized snapshot with its sources, without editing it."""
    model = {"incidents": Incident, "alerts": Alert, "evidence": Evidence}.get(
        report.get("resource")
    )
    if model is None:
        return False
    data = report["data"]
    items = [data] if report.get("target_id") else data.get("items", [])
    saved = {item["id"]: item for item in items}
    for row in db.scalars(sa.select(model).where(model.id.in_(list(saved)))):
        before = saved[row.id]
        current = row.data
        if model is Evidence:
            if len(current["custody"]) > len(before["custody"]):
                return True
            continue
        if set(current["event_ids"]).difference(before["event_ids"]):
            return True
        if model is Incident:
            if set(current["alert_ids"]).difference(before["alert_ids"]):
                return True
            # New evidence can enrich an alert with an event already linked to its case.
            added = current["timeline"][len(before["timeline"]) :]
            if any(entry.get("kind") == "evidence" for entry in added):
                return True
            # Only a single-case snapshot includes evidence chain heads.
            if "evidence" in before:
                heads = {e["id"]: e.get("chain_head") for e in before["evidence"]}
                for copy in db.scalars(sa.select(Evidence).where(Evidence.incident_id == row.id)):
                    # RC1 recorded evidence IDs and hashes without custody heads.
                    if copy.id not in heads or (
                        heads[copy.id] and heads[copy.id] != copy.data["custody"][-1]["signature"]
                    ):
                        return True
    return False


def _enrich(db, alert, hit, events):
    """Keep cumulative support and an explicit replay receipt; retain analyst decisions.

    A late observation can replace the nearest supporting login without changing
    the rule/version/terminal-event identity. Old support remains part of the
    review record, not a claim that it belongs to the latest matching window.
    """
    previous = alert.data["event_ids"]
    known = set(previous)
    added = [key for key in hit["event_ids"] if key not in known]
    if not added:
        return
    stamp = now()
    support = dict(
        replay=hit["replay"],
        matched_event_ids=list(hit["event_ids"]),
        matched_first_observed=hit["first_observed"],
        matched_last_observed=hit["last_observed"],
    )
    update = dict(
        actor="service",
        kind="evidence",
        time=stamp,
        text=(
            "Replay added supporting observations. Earlier support and analyst decisions "
            "are preserved; the cumulative evidence is not the latest matching window."
        ),
        added_event_ids=added,
        previous_event_ids=list(previous),
        matched_reason=hit["reason"],
        **support,
    )
    alert.data = {
        **alert.data,
        **support,
        "event_ids": [*previous, *added],
        "evidence_policy": "cumulative",
        "first_observed": min(
            alert.data.get("first_observed", hit["first_observed"]), hit["first_observed"]
        ),
        "last_observed": max(
            alert.data.get("last_observed", hit["last_observed"]), hit["last_observed"]
        ),
        "history": [*alert.data.get("history", []), update],
    }
    db.add_all(Link(alert_id=alert.id, event_id=key) for key in added)
    if alert.incident_id:
        case = db.get(Incident, alert.incident_id)
        if case:
            recorded = set(case.data["event_ids"])
            extra = [key for key in added if key not in recorded]
            entries = []
            for key in extra:
                row = events[key]
                db.add(CaseEvent(incident_id=case.id, event_id=key))
                entries.append(
                    dict(
                        actor="service",
                        kind="event",
                        time=row["timestamp"],
                        text=f"#{key} {row['host']} · {row['event_type']} · ingested {row['created_at']}",
                    )
                )
            case.data = {
                **case.data,
                "event_ids": sorted(recorded | set(extra)),
                "timeline": [
                    *case.data["timeline"],
                    *entries,
                    {**update, "alert_id": alert.id, "case_added_event_ids": extra},
                ],
            }
            audit(db, "service", "incident.evidence_enriched", case.id)
    audit(db, "service", "alert.evidence_enriched", alert.id)


def correlate(db, batch=None, training=False, *, replay=None):
    rules = [r for r in views(db, Rule) if r["kind"] != "yara" and r["enabled"]]
    expected = list(
        db.scalars(
            sa.select(Asset.host)
            .where(Asset.data["expected"].as_boolean().is_(True))
            .order_by(Asset.id)
            .limit(EXPECTED_LIMIT + 1)
        )
    )
    history_limit, rescan_limit = replay_limits()
    limit = rescan_limit if batch is None else history_limit
    receipt = dict(
        mode="rescan" if batch is None else "batch",
        limit=limit,
        selected=0,
        truncated=False,
        expected_hosts_truncated=len(expected) > EXPECTED_LIMIT,
    )
    expected = expected[:EXPECTED_LIMIT]
    evaluated = datetime.now(UTC)
    query = sa.select(Event).order_by(Event.id.desc())
    events = {}

    def history(selection):
        # The extra row distinguishes a full window from one that lost context.
        for row in db.scalars(selection.limit(limit + 1).execution_options(yield_per=256)):
            if receipt["selected"] == limit:
                receipt["truncated"] = True
                break
            events[row.id] = _rule_event(row)
            receipt["selected"] += 1

    if batch is None:
        history(query)
    else:
        # Separate the selective batch lookup from the descending history scan.
        events = {
            r.id: _rule_event(r)
            for r in db.scalars(
                sa.select(Event)
                .where(Event.batch == batch)
                .limit(20000)
                .execution_options(yield_per=256)
            )
        }
        # Limit replay to context that can affect this batch, including later observations
        # already present when a delayed log arrives. Two-sided bound uses CS-012's window.
        kinds = ("login_failed", "login_success", "account_change")
        context = [r for r in events.values() if r["event_type"] in kinds]
        if context:
            stamps = [r["timestamp"] for r in context]
            pad = timedelta(minutes=15)
            first = datetime.fromisoformat(min(stamps))
            last = datetime.fromisoformat(max(stamps))
            low = max(first, datetime.min.replace(tzinfo=UTC) + pad) - pad
            high = min(last, datetime.max.replace(tzinfo=UTC) - pad) + pad
            recent = query.where(
                Event.event_type.in_(kinds),
                Event.batch != batch,
                Event.timestamp.between(
                    low.isoformat(timespec="microseconds"), high.isoformat(timespec="microseconds")
                ),
            )
            hosts = {r["host"] for r in context}
            if len(hosts) <= 100:
                recent = recent.where(Event.host.in_(hosts))
            history(recent)
    if replay is not None:
        replay.update(receipt)
    for host in expected:
        last = db.scalar(
            sa.select(Event)
            .where(
                Event.host == host, Event.timestamp <= evaluated.isoformat(timespec="microseconds")
            )
            .order_by(Event.timestamp.desc(), Event.id.desc())
            .limit(1)
        )
        if last:
            events[last.id] = _rule_event(last)
    if len(events) * len(rules) > 1_500_000:
        raise ValueError("Reduce active rule count or import size")
    hits = engine.detect(list(events.values()), views(db, Indicator), rules, evaluated, expected)
    if len(hits) > 10000:
        raise ValueError("Too many matches. Narrow rules or input")
    fingerprints = [h["fingerprint"] for h in hits]
    stored = {}
    for i in range(0, len(fingerprints), 500):
        stored.update(
            (row.fingerprint, row)
            for row in db.scalars(
                sa.select(Alert).where(Alert.fingerprint.in_(fingerprints[i : i + 500]))
            )
        )
    seen = set(stored)
    rows = []
    for h in hits:
        h["replay"] = receipt
        if h["fingerprint"] in stored:
            _enrich(db, stored[h["fingerprint"]], h, events)
            continue
        if h["fingerprint"] in seen:
            continue
        seen.add(h["fingerprint"])
        stamp = events[h["event_ids"][-1]]["timestamp"] if training else now()
        rows.append(
            dict(
                fingerprint=h["fingerprint"],
                created_at=stamp,
                data={**h, "status": "New", "owner": "", "notes": [], "history": []},
            )
        )
    for i in range(0, len(rows), 200):
        part = rows[i : i + 200]
        ids = db.scalars(sa.insert(Alert).returning(Alert.id, sort_by_parameter_order=True), part)
        db.execute(
            sa.insert(Link),
            [
                dict(alert_id=k, event_id=e)
                for k, r in zip(ids, part)
                for e in r["data"]["event_ids"]
            ],
        )
    return len(rows)


def ingest(db, content, fmt, training=False, progress=None):
    start = time.perf_counter()
    if progress:
        progress("parsing", 5)

    def tick(i, n):
        progress("normalizing", 10 + int(40 * i / max(1, n)), i, n)

    sha = digest(content)
    batch = db.scalar(sa.select(Source).where(Source.fingerprint == sha))
    legacy_evtx = batch is not None and "parser_version" not in batch.data
    records, errors = parsers.parse(
        content, fmt, progress=tick if progress else None, legacy_evtx=legacy_evtx
    )
    if progress:
        progress("storing", 50, 0, len(records))
    if not records:
        return dict(
            accepted=0,
            rejected=len(errors) or 1,
            duplicates=0,
            errors=errors[:30] or ["No records"],
            alerts=0,
        )
    parsed = time.perf_counter()
    unique = {r["fingerprint"]: r for r in records}
    seen = existing(db, Event, list(unique))
    if not batch:
        batch = Source(
            fingerprint=sha,
            data=dict(
                sha256=sha,
                format=fmt,
                size=len(content),
                training=training,
                parser_version=parsers.VERSION,
            ),
        )
        db.add(batch)
        db.flush()
    rows = []
    for key, r in unique.items():
        if key not in seen:
            rows.append(
                dict(
                    fingerprint=key,
                    timestamp=r["timestamp"],
                    host=r["host"],
                    source=r["source_type"],
                    event_type=r["event_type"],
                    severity=r["severity"],
                    batch=batch.id,
                    data={**r, "import_id": batch.id, "source_sha256": sha, "training": training},
                )
            )
    for i in range(0, len(rows), 500):
        db.execute(sa.insert(Event), rows[i : i + 500])
        done = min(i + 500, len(rows))
        if progress:
            progress("storing", 50 + int(30 * done / len(rows)), done, len(rows))
    if progress:
        progress("detecting", 85, len(rows), len(rows))
    inserted = time.perf_counter()
    replay = {}
    alerts = correlate(db, batch.id, training, replay=replay) if rows else 0
    result = dict(
        accepted=len(rows),
        duplicates=len(records) - len(rows),
        rejected=len(errors),
        errors=errors[:30],
        alerts=alerts,
        parse_ms=round((parsed - start) * 1000, 2),
        insert_ms=round((inserted - parsed) * 1000, 2),
        detect_ms=round((time.perf_counter() - inserted) * 1000, 2),
    )
    if replay:
        result["replay"] = replay
    if rows or "accepted" not in batch.data:
        batch.data = {**batch.data, **result}
    return result
