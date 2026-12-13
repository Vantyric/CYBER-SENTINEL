import csv
import html
import io
import json
from collections import Counter
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import String, Text, cast, func, select, true

from . import access, parsers
from .db import (
    TABLES,
    Alert,
    Asset,
    CaseEvent,
    Event,
    Evidence,
    Hunt,
    Incident,
    Indicator,
    Lab,
    Link,
    Report,
    Rule,
    User,
)


def model(name):
    if name not in TABLES:
        raise HTTPException(404, "Unknown resource")
    return TABLES[name]


def get(db, name, key, *, actor=None, write=False):
    cls = model(name)
    if actor is None:
        r = (
            db.scalar(select(cls).where(cls.key == str(key)))
            if cls == Rule
            else db.get(cls, int(key))
        )
    else:
        condition = cls.key == str(key) if cls == Rule else cls.id == int(key)
        r = db.scalar(select(cls).where(condition, access.visible(db, actor, cls, write)))
    if not r:
        raise HTTPException(404, "Record unavailable")
    return r


def period(hours):
    return (datetime.now(UTC) - timedelta(hours=int(hours))).isoformat(timespec="microseconds")


def stamp(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None:
        raise ValueError("Time zone required")
    return t.astimezone(UTC).isoformat(timespec="microseconds")


def keyword_text(db, actor, cls):
    """Exclude internal grants, aggregate cutoffs and hidden reverse links."""
    if cls is User:
        return cls.username
    private = {
        Incident: ("_members",),
        Hunt: ("incident_ids",),
        Alert: ("_linked_after_report",),
        Report: ("_sources",),
    }.get(cls, ())
    if cls is Incident and actor and actor.role == "Viewer":
        private += ("timeline",)
    column = cls.data
    if private:
        if db.get_bind().dialect.name == "postgresql":
            for key in private:
                column = column.op("-")(cast(key, Text))
        else:
            column = func.json_remove(column, *("$." + key for key in private))
    return cast(column, String)


def search(db, name, args, limit=None, *, selected_ids=None, actor=None, flags=True, export_page=1):
    cls = model(name)
    q = select(cls).where(access.visible(db, actor, cls))
    if selected_ids is not None:
        q = q.where(cls.id.in_(selected_ids))
    column = cls.timestamp if cls == Event else cls.created_at
    if args.get("since") and args.get("until") and stamp(args["since"]) >= stamp(args["until"]):
        raise ValueError("Time window is reversed")
    if args.get("hours") and int(args["hours"]) != 0:
        if not 1 <= int(args["hours"]) <= 87600:
            raise ValueError("Invalid hours")
        q = q.where(column >= period(args["hours"]))
    if args.get("since"):
        q = q.where(column >= stamp(args["since"]))
    if args.get("until"):
        q = q.where(column < stamp(args["until"]))
    if cls is Rule:
        if args.get("technique"):
            q = q.where(Rule.data["technique"].as_string() == args["technique"])
        if args.get("enabled"):
            if args["enabled"] not in ("true", "false"):
                raise ValueError("Expected true or false")
            q = q.where(Rule.data["enabled"].as_boolean() == (args["enabled"] == "true"))
    if cls == Event and args.get("alert_id"):
        q = (
            q.join(Link)
            .join(Alert, Alert.id == Link.alert_id)
            .where(Link.alert_id == int(args["alert_id"]), access.visible(db, actor, Alert))
        )
    if args.get("incident_id") and cls in (Event, Alert, Evidence):
        key = int(args["incident_id"])
        if cls == Event:
            q = q.join(CaseEvent).where(
                CaseEvent.incident_id == key,
                CaseEvent.incident_id.in_(access.case_ids(actor)),
            )
        else:
            q = q.where(cls.incident_id == key)
    fields = set(
        [
            "host",
            "event_type",
            "source",
            "severity",
            "status",
            "rule_id",
            "username",
            "destination_ip",
            "source_ip",
            "file_hash",
            "domain",
            "url",
            "process_name",
            "owner",
            "type",
            "event_code",
        ]
    )
    filters = [(k, args[k]) for k in fields if args.get(k)]
    words = args.get("q", "").split()
    if len(words) > 12:
        raise ValueError("Use at most twelve search terms")
    for word in words:
        k, sep, v = word.partition(":")
        if sep and k in fields:
            filters.append((k, v))
        elif sep and k == "id":
            q = q.where(cls.key == v if cls == Rule else cls.id == int(v))
        else:
            q = q.where(keyword_text(db, actor, cls).icontains(word, autoescape=True))
    for k, v in filters:
        if cls is Event and k in ("source_ip", "destination_ip"):
            try:
                v = parsers.canonical_ip(v)
            except ValueError:
                # Preserve literal matching for unrecognized values.
                pass
        col = (
            getattr(cls, k)
            if cls == Event and k in ("host", "source", "event_type", "severity")
            else cls.data[k].as_string()
        )
        if k == "status" and v.lower() == "open":
            q = q.where(col.not_in(["Resolved", "False Positive"]))
        elif k == "status" and v == "active" and cls == Incident:
            q = q.where(col != "Closed")
        else:
            q = q.where(col == v)
    size = limit or max(1, min(200, int(args.get("limit", 25))))
    offset = (
        (export_page - 1) * size
        if limit
        else max(0, min(1000000, int(args.get("page", 1)) - 1)) * size
    )
    sort = column if args.get("order") == "asc" else column.desc()
    records = list(db.scalars(q.order_by(sort, cls.id.desc()).limit(size).offset(offset)))
    rows = access.page(db, actor, cls, records, flags)
    # A short page ends the result set. An empty later page could be beyond
    # the end, so only infer its total if this was the first page.
    if len(rows) < size and (rows or not offset):
        total = offset + len(rows)
    else:
        total = db.scalar(select(func.count()).select_from(q.subquery()))
    if name == "network" and limit is None:
        rows = [
            {
                k: v
                for k, v in row.items()
                if k not in ("flows", "packets", "tcp_streams", "endpoints")
            }
            for row in rows
        ]
    return dict(items=rows, total=total)


def count(db, cls, *filters):
    return db.scalar(select(func.count()).select_from(cls).where(*filters))


def training(db):
    return bool(count(db, Lab))


def _response_time(db, cls, visible, start, end):
    """Time to the first recorded transition among visible rows created in [start, end).

    The JSON histories can be long. Project just the first matching time per
    record in SQL, never the notes, event details or membership dictionaries.
    """
    alert = cls is Alert
    path = "history" if alert else "timeline"
    if db.get_bind().dialect.name == "postgresql":
        items = func.jsonb_array_elements(cls.data[path]).table_valued("value")

        def field(key):
            return func.jsonb_extract_path_text(items.c.value, key)

    else:
        items = func.json_each(cls.data, "$." + path).table_valued("value")

        def field(key):
            return func.json_extract(items.c.value, "$." + key)

    query = (
        select(cls.created_at, func.min(field("time")))
        .select_from(cls)
        .join(items, true())
        .where(
            visible,
            cls.created_at >= start,
            cls.created_at < end,
            field("kind") == ("update" if alert else "status"),
        )
        .group_by(cls.id, cls.created_at)
    )
    if not alert:
        query = query.where(field("text") == "Closed")
    seconds = 0.0
    samples = 0
    for created, first in db.execute(query.execution_options(yield_per=256)):
        # Only server-generated UTC timestamps. Exclude incomplete or
        # clock-inconsistent histories rather than manufacturing zero times.
        if first and created <= first < end:
            elapsed = datetime.fromisoformat(first) - datetime.fromisoformat(created)
            seconds += elapsed.total_seconds()
            samples += 1
    return {
        "samples": samples,
        "mean_minutes": round(seconds / samples / 60, 1) if samples else None,
    }


def overview(db, hours, *, actor=None):
    alerts = access.visible(db, actor, Alert)
    incidents = access.case_filter(actor)
    end = datetime.now(UTC)
    step = timedelta(hours=hours) / 24
    start = end - 24 * step
    since = start.isoformat(timespec="microseconds")
    until = end.isoformat(timespec="microseconds")
    queue_before = (end - timedelta(hours=24)).isoformat(timespec="microseconds")
    series = [
        dict(time=(start + i * step).isoformat(timespec="microseconds"), events=0, alerts=0)
        for i in range(24)
    ]
    sources = Counter()
    severity = Counter()
    titles = Counter()
    rule_hits = Counter()
    rule_titles = {}
    for i, bucket in enumerate(series):
        lo, hi = bucket["time"], series[i + 1]["time"] if i < 23 else until
        for source, n in db.execute(
            select(Event.source, func.count())
            .where(Event.timestamp >= lo, Event.timestamp < hi)
            .group_by(Event.source)
        ):
            sources[source] += n
            bucket["events"] += n
        bucket["alerts"] = count(db, Alert, alerts, Alert.created_at >= lo, Alert.created_at < hi)
    opened = 0
    dimensions = [Alert.data[k].as_string() for k in ("severity", "title", "status", "rule_id")]
    for s, title, state, rule_id, n in db.execute(
        select(*dimensions, func.count())
        .where(alerts, Alert.created_at >= since, Alert.created_at < until)
        .group_by(*dimensions)
    ):
        severity[s] += n
        titles[title] += n
        if rule_id:
            rule_hits[rule_id] += n
            rule_titles[rule_id] = title
        if state not in ["Resolved", "False Positive"]:
            opened += n
    closed = count(db, Incident, incidents, Incident.data["status"].as_string() == "Closed")
    mean = db.scalar(select(func.avg(Alert.data["minutes"].as_float())).where(alerts))
    techniques = {}
    enabled_rules = mapped_rules = 0
    for rule in db.scalars(select(Rule).order_by(Rule.id)):
        if rule.data.get("enabled"):
            enabled_rules += 1
            if technique := rule.data.get("technique"):
                mapped_rules += 1
                techniques.setdefault(technique, rule.data.get("technique_name") or "")
    return dict(
        training=training(db),
        window_end=until,
        queue_before=queue_before,
        aged_active=count(
            db,
            Incident,
            incidents,
            Incident.data["status"].as_string() != "Closed",
            Incident.created_at < queue_before,
        ),
        first_update=_response_time(db, Alert, alerts, since, until),
        first_closure=_response_time(db, Incident, incidents, since, until),
        indicators=count(db, Indicator),
        total=count(db, Event),
        period=sum(sources.values()),
        open=opened,
        active=count(db, Incident, incidents) - closed,
        closed=closed,
        assets=count(db, Asset),
        mean_minutes=round(float(mean), 1) if mean is not None else None,
        sources=dict(sources.most_common()),
        severity=severity,
        top_rules=dict(titles.most_common(8)),
        detections=[
            dict(rule_id=key, title=rule_titles[key], hits=rule_hits[key])
            for key in sorted(rule_hits, key=lambda k: (-rule_hits[k], k))[:8]
        ],
        techniques=sorted(techniques),
        technique_names=techniques,
        mapped_rules=mapped_rules,
        enabled_rules=enabled_rules,
        series=series,
    )


def clean(value):
    if isinstance(value, dict):
        return {
            k: clean(v)
            for k, v in value.items()
            if k not in {"raw_event", "strings", "packets", "definition", "password_hash"}
        }
    if isinstance(value, list):
        return [clean(x) for x in value]
    return value


def render(rows, fmt, *, lang="en"):
    rows = clean(rows)
    txt = json.dumps(rows, ensure_ascii=False, indent=2)
    if fmt == "json":
        return txt, "application/json"
    if fmt == "md":
        return "# Cyber Sentinel · Local analysis\n\n" + "\n".join(
            "    " + line for line in txt.splitlines()
        ), "text/markdown"
    if (
        fmt == "html"
        and rows
        and all("resource" in r and "data" in r and "confidence" in r for r in rows)
    ):
        from .reporting import html_report

        return html_report(rows, lang=lang), "text/html"
    if fmt == "html":
        return (
            '<!doctype html><meta charset=utf-8><title>Cyber Sentinel</title><h1>Cyber Sentinel · Local analysis</h1><pre style="white-space:pre-wrap;overflow-wrap:anywhere">'
            + html.escape(txt)
            + "</pre>",
            "text/html",
        )
    if fmt != "csv":
        raise ValueError("Use json, md, html or csv")

    def cell(v):
        s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        return (
            "'" + s
            if s.lstrip().startswith(("=", "+", "-", "@")) or s.startswith(("\r", "\n", "\t"))
            else s
        )

    out = io.StringIO()
    writer = csv.writer(out)
    keys = sorted({k for row in rows for k in row})
    writer.writerow([cell(k) for k in keys])
    for row in rows:
        writer.writerow([cell(row.get(k, "")) for k in keys])
    return out.getvalue(), "text/csv"
