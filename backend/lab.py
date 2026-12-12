"""No network I/O. All addresses and identifiers belong to the exercise."""

import json
import random
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select

from . import analysis, engine
from .db import Alert, Asset, Event, Incident, Indicator, Lab
from .operations import change, create, upload, verify
from .pipeline import ingest
from .search import count
from .training import EXHIBITS, LESSONS


def generate(anchor, seed=42):
    rng = random.Random(seed)
    rows = []
    hosts = [
        "auth-01",
        "edge-02",
        "workstation-07",
        "proxy-01",
        "mail-03",
        "app-04",
        "db-02",
        "gateway-01",
    ]

    def add(minutes, category, host, source, **extra):
        rows.append(
            dict(
                timestamp=(anchor - timedelta(minutes=minutes)).isoformat(),
                event_type=category,
                source_type=source,
                host=host,
                tags=["synthetic"],
                event_id=str(len(rows) + 1),
                **extra,
            )
        )

    for hour, n in enumerate(
        [
            93,
            162,
            130,
            106,
            200,
            165,
            98,
            77,
            122,
            102,
            154,
            214,
            160,
            94,
            78,
            92,
            66,
            39,
            58,
            72,
            42,
            38,
            62,
            81,
        ]
    ):
        for _ in range(n):
            source = rng.choices(
                ["ssh", "nginx", "zeek", "suricata", "firewall"], [33, 27, 18, 14, 8]
            )[0]
            add(
                hour * 60 + rng.uniform(1, 59),
                "activity",
                rng.choice(hosts),
                source,
                message="Routine synthetic observation",
                source_ip=f"192.0.2.{rng.randint(1, 90)}",
            )
        if hour % 3 == 0:
            for i in range(6):
                add(
                    hour * 60 + 12 - i,
                    "login_failed" if i < 5 else "login_success",
                    "auth-01",
                    "ssh",
                    source_ip="198.51.100.13",
                    username="lab-user",
                    message="Synthetic sign-in audit",
                )
        for _ in range(rng.randint(1, 5)):
            kind = rng.choice(
                [
                    "security_change",
                    "account_change",
                    "unusual_auth",
                    "file",
                    "alert",
                    "network",
                    "activity",
                ]
            )
            props = {
                "file": {"file_hash": engine.TEST_HASH},
                "alert": {"severity": "high"},
                "network": {"destination_port": 55000, "bytes_out": 1500000},
                "activity": {"source_ip": "192.0.2.99"},
            }.get(kind, {})
            add(
                hour * 60 + rng.uniform(1, 59),
                kind,
                rng.choice(hosts),
                "suricata" if kind == "alert" else "linux",
                message="Lab · " + kind,
                **props,
            )
    for minute, user in [(42, "iris"), (41.5, "nora"), (41, "kai")]:
        add(
            minute,
            "login_failed",
            "workstation-07",
            "windows",
            username=user,
            source_ip="203.0.113.45",
            event_code="4625",
            message="Training · Windows sign-in failure",
        )
    add(
        38,
        "login_success",
        "workstation-07",
        "windows",
        username="iris",
        source_ip="203.0.113.45",
        event_code="4624",
    )
    add(31, "account_change", "workstation-07", "windows", username="iris", event_code="4738")
    add(
        22,
        "alert",
        "edge-02",
        "suricata",
        severity="high",
        source_ip="192.0.2.10",
        destination_ip="198.51.100.10",
        message="Training · sensor review",
    )
    add(120, "heartbeat", "archive-01", "linux")
    return hosts, "\n".join(json.dumps(r) for r in rows).encode()


def seed(db, u):
    if count(db, Lab):
        return update_exercises(db)
    if any(count(db, c) for c in [Event, Asset, Indicator, Incident]):
        raise HTTPException(409, "Use an empty workspace for training")
    hosts, content = generate(datetime.now(UTC))
    for i, host in enumerate(hosts + ["archive-01"]):
        create(
            db,
            u,
            "assets",
            dict(
                host=host,
                environment="Lab",
                address=f"198.51.100.{i + 1}",
                os="Linux",
                type="Server",
                expected=host == "archive-01",
                owner="Lab team",
            ),
        )
    create(
        db,
        u,
        "indicators",
        dict(type="ip", value="192.0.2.99", confidence=85, source="Synthetic watchlist"),
    )
    result = ingest(db, content, "jsonl", True)
    cases = []
    for title, q in [
        ("Authentication failures", "event_type:login_failed"),
        ("Watchlist observation", "source_ip:192.0.2.99"),
        ("Configuration changes", "event_type:security_change"),
        ("Shared Windows client", "source_ip:203.0.113.45"),
        ("Sensor review", "source:suricata event_type:alert"),
    ]:
        create(db, u, "hunts", dict(title=title, q=q, notes="Synthetic exercise", hours=24))
    for i, (title, rules) in enumerate(
        [
            ("Sign-in sequence on auth-01", ["CS-001", "CS-002"]),
            ("Watchlist follow-up", ["CS-006"]),
            ("Policy change review", ["CS-010"]),
            ("Archived marker check", ["CS-008"]),
            ("Edge sensor review", ["CS-009"]),
            ("Missing archive telemetry", ["CS-005"]),
            ("Shared client and identity changes", ["CS-011", "CS-012"]),
        ]
    ):
        alerts = [
            a
            for a in db.scalars(select(Alert).order_by(Alert.created_at.desc()))
            if a.data["rule_id"] in rules
        ][: len(rules)]
        case = create(
            db,
            u,
            "incidents",
            dict(
                title=title,
                description="Synthetic investigation",
                alert_ids=[a.id for a in alerts],
                status=[
                    "Investigation",
                    "Triage",
                    "New",
                    "Closed",
                    "Triage",
                    "New",
                    "Investigation",
                ][i],
                severity=["critical", "high", "medium", "low", "high", "medium", "high"][i],
                tasks=["Verify source", "Review chronology"],
            ),
        )
        cases.append(case)
        if i == 0:
            evidence = upload(
                db,
                u,
                "evidence",
                "receipt.txt",
                b"Authorized synthetic case receipt",
                case.id,
                "Training Lab",
            )
            verify(evidence, u.username)
            create(
                db,
                u,
                "reports",
                dict(
                    title="Sign-in case · initial findings", resource="incidents", target_id=case.id
                ),
            )
        if i == 3:
            for a in alerts:
                change(db, u, "alerts", a, dict(status="Resolved", note="Confirmed test sample"))
    upload(db, u, "network", "exercise.pcap", analysis.demo_pcap())
    upload(db, u, "files", "marker.txt", b"SENTINEL_TEST")
    attach_exercises(db, u, cases)
    db.flush()
    return {**result, "scenarios": len(LESSONS)}


def update_exercises(db):
    """Refresh recognized RC3 training cards only on an explicit administrator seed."""
    rows = list(db.scalars(select(Lab).order_by(Lab.id)))
    if len(rows) == len(LESSONS):
        return {"scenarios": len(rows), "accepted": 0}
    if len(rows) != len(EXHIBITS) or any(
        row.data.get("title") != card["title"]
        or not all(
            row.data.get(k) for k in ("incident_id", "evidence_ids", "event_ids", "alert_ids")
        )
        for row, card in zip(rows, LESSONS)
    ):
        raise HTTPException(409, "Unrecognized training set. Start a fresh isolated lab")
    references = [row.data for row in rows]
    populate(db, references, rows)
    return {"scenarios": len(LESSONS), "accepted": 0}


def populate(db, references, existing=()):
    """Add teaching content only. Reuse each exhibit and keep the original references."""
    for i, card in enumerate(LESSONS):
        sample = references[card["exhibit"] - 1]
        fields = ("incident_id", "evidence_ids", "alert_ids", "event_ids", "matched", "expected")
        data = {**{k: sample[k] for k in fields}, **card, "lesson": i + 1}
        if i < len(existing):
            existing[i].data = {**existing[i].data, **data}
        else:
            db.add(Lab(data=data))
    db.flush()


def attach_exercises(db, u, cases):
    references = []
    for i, (index, expected) in enumerate(EXHIBITS):
        case = cases[index]
        linked = [db.get(Alert, k) for k in case.data["alert_ids"]]
        matches = [a for a in linked if a.data["rule_id"] in expected]
        event_ids = sorted({e for a in matches for e in a.data["event_ids"]})
        # These private excerpts preserve the lab's initial observations.
        sheet = json.dumps(
            {
                "exercise": LESSONS[i]["title"],
                "synthetic": True,
                "events": [db.get(Event, e).view() for e in event_ids],
            },
            sort_keys=True,
            indent=2,
        ).encode()
        artifact = upload(
            db,
            u,
            "evidence",
            f"exercise-{i + 1:02}.json",
            sheet,
            case.id,
            "Training Lab · event excerpt",
        )
        verify(artifact, u.username)
        references.append(
            dict(
                expected=list(expected),
                matched=[a.data["rule_id"] for a in matches],
                incident_id=case.id,
                event_ids=event_ids,
                alert_ids=[a.id for a in matches],
                evidence_ids=[artifact.id],
            )
        )
    populate(db, references)
