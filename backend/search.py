import csv
import html
import io
import json
from collections import Counter
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import String, cast, func, select

from .db import TABLES, Alert, Asset, Event, Incident, Lab, Link, Rule, User


def model(name):
    if name not in TABLES:
        raise HTTPException(404, "Unknown resource")
    return TABLES[name]


def get(db, name, key):
    cls = model(name)
    r = db.scalar(select(cls).where(cls.key == str(key))) if cls == Rule else db.get(cls, int(key))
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


def search(db, name, args, limit=None, *, selected_ids=None):
    cls = model(name)
    q = select(cls)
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
    if cls == Event and args.get("alert_id"):
        q = q.join(Link).where(Link.alert_id == int(args["alert_id"]))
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
            col = cls.username if cls == User else cast(cls.data, String)
            q = q.where(col.icontains(word, autoescape=True))
    for k, v in filters:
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
    offset = 0 if limit else max(0, min(1000000, int(args.get("page", 1)) - 1)) * size
    sort = column if args.get("order") == "asc" else column.desc()
    rows = [
        r.view() for r in db.scalars(q.order_by(sort, cls.id.desc()).limit(size).offset(offset))
    ]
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


def overview(db, hours):
    end = datetime.now(UTC)
    step = timedelta(hours=hours) / 24
    start = end - 24 * step
    series = [dict(time=(start + i * step).isoformat(), events=0, alerts=0) for i in range(24)]
    sources = Counter()
    severity = Counter()
    titles = Counter()
    for i, bucket in enumerate(series):
        lo, hi = bucket["time"], (start + (i + 1) * step).isoformat()
        for source, n in db.execute(
            select(Event.source, func.count())
            .where(Event.timestamp >= lo, Event.timestamp < hi)
            .group_by(Event.source)
        ):
            sources[source] += n
            bucket["events"] += n
        bucket["alerts"] = count(db, Alert, Alert.created_at >= lo, Alert.created_at < hi)
    opened = 0
    dimensions = [Alert.data[k].as_string() for k in ("severity", "title", "status")]
    for s, title, state, n in db.execute(
        select(*dimensions, func.count())
        .where(Alert.created_at >= start.isoformat(), Alert.created_at < end.isoformat())
        .group_by(*dimensions)
    ):
        severity[s] += n
        titles[title] += n
        if state not in ["Resolved", "False Positive"]:
            opened += n
    closed = count(db, Incident, Incident.data["status"].as_string() == "Closed")
    mean = db.scalar(select(func.avg(Alert.data["minutes"].as_float())))
    techniques = sorted(
        {
            r.data["technique"]
            for r in db.scalars(select(Rule))
            if r.data.get("enabled") and r.data.get("technique")
        }
    )
    return dict(
        training=training(db),
        total=count(db, Event),
        period=sum(sources.values()),
        open=opened,
        active=count(db, Incident) - closed,
        closed=closed,
        assets=count(db, Asset),
        mean_minutes=round(float(mean), 1) if mean is not None else None,
        sources=dict(sources.most_common()),
        severity=severity,
        top_rules=dict(titles.most_common(8)),
        techniques=techniques,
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


def render(rows, fmt):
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

        return html_report(rows), "text/html"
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
