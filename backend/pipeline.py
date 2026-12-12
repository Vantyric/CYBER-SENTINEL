"""Bounded replay and duplicate-resistant batch import."""

import time
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa

from . import analysis, engine, parsers
from .db import Alert, Asset, Event, Indicator, Link, Rule, Source, digest, now


def initialize(db):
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


def correlate(db, batch=None, training=False):
    rules = [r for r in views(db, Rule) if r["kind"] != "yara" and r["enabled"]]
    expected = [a["host"] for a in views(db, Asset) if a.get("expected")]
    query = sa.select(Event).order_by(Event.id.desc())
    if batch is None:
        events = {r.id: r.view() for r in db.scalars(query.limit(25000))}
    else:
        # Separate the selective batch lookup from the descending history scan.
        events = {
            r.id: r.view()
            for r in db.scalars(sa.select(Event).where(Event.batch == batch).limit(20000))
        }
        # Limit replay to context that can affect this batch, including later observations
        # already present when a delayed log arrives. Two-sided bound uses CS-012's window.
        kinds = ("login_failed", "login_success", "account_change")
        context = [r for r in events.values() if r["event_type"] in kinds]
        if context:
            stamps = [r["timestamp"] for r in context]
            pad = timedelta(minutes=15)
            low = (
                datetime.fromisoformat(min(stamps)) - pad
                if min(stamps)[:4] != "0001"
                else datetime.min.replace(tzinfo=UTC)
            )
            high = (
                datetime.fromisoformat(max(stamps)) + pad
                if max(stamps)[:4] != "9999"
                else datetime.max.replace(tzinfo=UTC)
            )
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
            for r in db.scalars(recent.limit(5000)):
                events[r.id] = r.view()
    for host in expected[:200]:
        last = db.scalar(
            sa.select(Event)
            .where(Event.host == host, Event.timestamp <= now())
            .order_by(Event.timestamp.desc())
            .limit(1)
        )
        if last:
            events[last.id] = last.view()
    if len(events) * len(rules) > 1_500_000:
        raise ValueError("Reduce active rule count or import size")
    hits = engine.detect(
        list(events.values()), views(db, Indicator), rules, datetime.now(UTC), expected
    )
    if len(hits) > 10000:
        raise ValueError("Too many matches. Narrow rules or input")
    seen = existing(db, Alert, [h["fingerprint"] for h in hits])
    rows = []
    for h in hits:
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

    records, errors = parsers.parse(content, fmt, progress=tick if progress else None)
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
    sha = digest(content)
    unique = {r["fingerprint"]: r for r in records}
    seen = existing(db, Event, list(unique))
    batch = db.scalar(sa.select(Source).where(Source.fingerprint == sha))
    if not batch:
        batch = Source(
            fingerprint=sha, data=dict(sha256=sha, format=fmt, size=len(content), training=training)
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
    alerts = correlate(db, batch.id, training) if rows else 0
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
    if rows or "accepted" not in batch.data:
        batch.data = {**batch.data, **result}
    return result
