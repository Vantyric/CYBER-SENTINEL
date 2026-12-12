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
        "Open the shared client case",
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


# A guide pairs a detection hypothesis with a check that can falsify it.
DEBRIEF = [
    (
        0,
        ["CS-001"],
        "Group failures by client, host and account. Compare first and fifth event time.",
        "What can create a false positive?",
        "A service still using an outdated credential.",
    ),
    (
        0,
        ["CS-002"],
        "Follow the success backwards. Check the previous failures in the same group.",
        "Which clock controls the window?",
        "The normalized occurrence time, independent of import order.",
    ),
    (
        4,
        ["CS-009"],
        "Compare the sensor alert with directional flows in the separate lab capture.",
        "Is a TCP conversation complete if a gap is shown?",
        "No. Incomplete streams cannot support a complete transcript.",
    ),
    (
        1,
        ["CS-006"],
        "Check the source and expiry, then find the observed IP in an event.",
        "Should an inactive indicator produce a new hit?",
        "No. Historical alerts remain visible.",
    ),
    (
        2,
        ["CS-010"],
        "Find the policy observation and check the asset owner before suggesting action.",
        "What would close this finding?",
        "An independently confirmed authorization and matching change window.",
    ),
    (
        3,
        ["CS-008"],
        "Compare the harmless file digest with the event hash. The separate YARA example uses SENTINEL_TEST.",
        "Are a literal and a hash equivalent?",
        "No. The literal may be one part of a larger file.",
    ),
    (
        0,
        ["CS-001"],
        "Export the custody manifest. Compare its head with a separately stored receipt.",
        "What can a local chain miss?",
        "A privileged rewrite or removal of a suffix without an independent anchor.",
    ),
    (
        5,
        ["CS-005"],
        "Check the expected source, its last event and the one-hour threshold.",
        "Which alternative should be tested?",
        "A delayed export or maintenance window could explain silence.",
    ),
    (
        6,
        ["CS-011", "CS-012"],
        "Compare a client shared across accounts to a separate success and account change.",
        "Does the second rule establish who made the change?",
        "No. The association needs independent administrative records.",
    ),
    (
        0,
        ["CS-001", "CS-002"],
        "Review the sign-in case. Verify the evidence and generate a new targeted report.",
        "Why count event IDs only once?",
        "Two signals can share observations. The case links their union.",
    ),
]


def attach_exercises(db, u, cases):
    for i, (title, objective, s1, s2, question, answer) in enumerate(LESSONS):
        index, expected, guide, extra, explanation = DEBRIEF[i]
        case = cases[index]
        linked = [db.get(Alert, k) for k in case.data["alert_ids"]]
        matches = [a for a in linked if a.data["rule_id"] in expected]
        event_ids = sorted({e for a in matches for e in a.data["event_ids"]})
        matched = [a.data["rule_id"] for a in matches]
        # Preserve the actual observations used in each exercise as a private evidence copy.
        sheet = json.dumps(
            {
                "exercise": title,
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
        summary = f"Synthetic case #{case.id}. Reviewed {len(event_ids)} distinct observations in exhibit #{artifact.id}. Matched {', '.join(matched) or 'no enabled rules'}. {answer} {explanation} Next check — {s2}."
        db.add(
            Lab(
                data=dict(
                    title=title,
                    objective=objective,
                    task=f"{objective}. {s1}. {s2}.",
                    steps=[s1, s2, guide],
                    question=question,
                    questions=[question, extra],
                    answer=answer,
                    answers=[answer, explanation],
                    expected=expected,
                    matched=matched,
                    guide=guide,
                    incident_id=case.id,
                    event_ids=event_ids,
                    alert_ids=[a.id for a in matches],
                    evidence_ids=[artifact.id],
                    success="Name the supporting IDs, identify a missing fact and state a defensible next step.",
                    report=summary,
                )
            )
        )
