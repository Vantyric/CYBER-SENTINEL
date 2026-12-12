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

LESSONS = [
    (
        "Sign-in burst",
        "Correlate a five-minute window",
        "Open CS-001",
        "Compare the client, host and account",
        "How many failures are required?",
        "Five in five minutes for one tuple.",
    ),
    (
        "The next sign-in",
        "Distinguish success from compromise",
        "Open CS-002",
        "Check the linked event times",
        "Does the sequence prove misuse?",
        "No. Confirm the session with the account owner.",
    ),
    (
        "DNS in context",
        "Reconstruct a flow",
        "Open Network Analysis and the lab capture",
        "Review DNS and the endpoints",
        "Can a query prove execution?",
        "No. Look for independent host evidence.",
    ),
    (
        "Indicator review",
        "Assess a local match",
        "Find 192.0.2.99 in Threat Intelligence",
        "Compare with CS-006 and its event",
        "What should be checked before escalation?",
        "Source, confidence, expiry and context.",
    ),
    (
        "Policy drift",
        "Separate a change from authorization",
        "Find CS-010",
        "Compare the host to its registered owner",
        "Who should review the change?",
        "The responsible owner should check the change record.",
    ),
    (
        "Harmless marker",
        "Interpret literal rules",
        "Open File Analysis and marker.txt",
        "Check matches and SHA-256",
        "Which rule matched?",
        "LabMarker. The test string is harmless.",
    ),
    (
        "Verify a copy",
        "Document custody",
        "Open Digital Forensics",
        "Verify the lab evidence and compare custody records",
        "Which digest should be used?",
        "SHA-256 or SHA-512, with the original receipt.",
    ),
    (
        "Missing telemetry",
        "Recognize visibility gaps",
        "Open CS-005",
        "Inspect archive-01 in Assets",
        "Is this host offline?",
        "Unknown. Only its last recorded event is known.",
    ),
    (
        "One case, two signals",
        "Group without assuming causality",
        "Open the sign-in case",
        "Trace its alert references and note the times",
        "Do adjacent signals share a cause?",
        "A common account is a lead. Check independent records.",
    ),
    (
        "Brief the reviewer",
        "Communicate uncertainty",
        "Open Reports",
        "Create an incident report for the sign-in case",
        "What belongs in a handoff?",
        "Scope, times, evidence IDs, uncertainty and proposed review.",
    ),
]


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
    add(120, "heartbeat", "archive-01", "linux")
    return hosts, "\n".join(json.dumps(r) for r in rows).encode()


def seed(db, u):
    if count(db, Lab):
        return {"scenarios": count(db, Lab), "accepted": 0}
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
    for i, (title, objective, s1, s2, question, answer) in enumerate(LESSONS):
        db.add(
            Lab(
                data=dict(
                    title=title,
                    objective=objective,
                    task=objective,
                    steps=[s1, s2],
                    question=question,
                    answer=answer,
                    success="Identify a supporting record and explain the answer.",
                    report=f"Exercise {i + 1} · Synthetic data. {s1}. {s2}. Finding — {answer}",
                )
            )
        )
    for title, q in [
        ("Authentication failures", "event_type:login_failed"),
        ("Watchlist observation", "source_ip:192.0.2.99"),
        ("Configuration changes", "event_type:security_change"),
    ]:
        create(db, u, "hunts", dict(title=title, q=q, notes="Synthetic exercise", hours=24))
    for i, (title, rules) in enumerate(
        [
            ("Sign-in sequence on auth-01", ["CS-001", "CS-002"]),
            ("Watchlist follow-up", ["CS-006"]),
            ("Policy change review", ["CS-010"]),
            ("Archived marker check", ["CS-008"]),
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
                status=["Investigation", "Triage", "New", "Closed"][i],
                severity=["critical", "high", "medium", "low"][i],
                tasks=["Verify source", "Review chronology"],
            ),
        )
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
    return {**result, "scenarios": len(LESSONS)}
