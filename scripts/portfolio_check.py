"""Replay the interview exercise in a new disposable SQLite workspace.

Run from the checkout using python -m scripts.portfolio_check.
"""

import hashlib
import json
import os
import secrets
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def exercise(directory):
    if "backend.db" in sys.modules:
        raise RuntimeError("Run the check in its own Python process")
    os.environ.update(
        SENTINEL_DATA=directory,
        SECURE_COOKIE="0",
        DATABASE_URL=f"sqlite:///{directory}/portfolio.sqlite",
    )
    from fastapi.testclient import TestClient

    from backend import auth, db, main

    fixture = (Path(__file__).resolve().parents[1] / "sample-data/log-ssh.txt").read_bytes()
    source_hash = hashlib.sha256(fixture).hexdigest()
    origin = "http://127.0.0.1"
    with TestClient(main.app, base_url=origin, headers={"Origin": origin}) as client:
        secret = secrets.token_urlsafe(24)
        with db.Session(db.engine) as session:
            session.add(
                db.User(username="reviewer", password_hash=auth.password(secret), role=auth.ADMIN)
            )
            session.commit()

        def api(method, path, **opts):
            response = client.request(method, "/api/v1/" + path, **opts)
            check(response.status_code == 200, f"{method} {path} returned {response.status_code}")
            return response.json()

        api("POST", "login", json={"username": "reviewer", "password": secret})
        seeded = api("POST", "lab/seed", json={})
        check(seeded["scenarios"] == 30, "Incomplete training seed")
        files = {"file": ("log-ssh.txt", fixture)}
        first = api("POST", "ingest?format=ssh", files=files)
        replay = api("POST", "ingest?format=ssh", files=files)
        check(first["accepted"] == 6 and first["alerts"] == 2, "Unexpected SSH findings")
        check(
            replay["duplicates"] == 6 and not replay["accepted"] and not replay["alerts"],
            "Replay created new records",
        )
        events = api("GET", "events?q=host:lab-gateway")["items"]
        alerts = api("GET", "alerts?q=host:lab-gateway")["items"]
        check(
            len(events) == 6 and {a["rule_id"] for a in alerts} == {"CS-001", "CS-002"},
            "Unexpected search result",
        )
        case = api(
            "POST",
            "incidents",
            json={
                "title": "Synthetic SSH review",
                "alert_ids": [a["id"] for a in alerts],
                "tasks": ["Check time", "Confirm with owner"],
            },
        )
        check(set(case["event_ids"]) == {e["id"] for e in events}, "Missing event linkage")
        evidence = api(
            "POST", f"evidence?incident_id={case['id']}&source=Local+training+fixture", files=files
        )
        verified = api("POST", f"evidence/{evidence['id']}/verify", json={})
        check(verified["valid"] and verified["sha256"] == source_hash, "Invalid evidence")
        report = api(
            "POST",
            "reports",
            json={
                "title": "Synthetic SSH review",
                "resource": "incidents",
                "target_id": case["id"],
            },
        )
        check(
            report["data"]["evidence"][0]["sha256"] == source_hash and report["training"],
            "Report lost provenance",
        )
        print(
            json.dumps(
                {
                    "utc": datetime.now(UTC).isoformat(),
                    "environment": "Synthetic | FastAPI TestClient | temporary SQLite",
                    "training": seeded,
                    "first_batch": first,
                    "replay": replay,
                    "supporting_events": {a["rule_id"]: a["event_ids"] for a in alerts},
                    "case_event_ids": case["event_ids"],
                    "verified": verified["valid"],
                    "source_and_report_sha256": source_hash,
                    "report_scope": report["scope"],
                    "report_training": report["training"],
                },
                indent=2,
            )
        )
    db.engine.dispose()


if __name__ == "__main__":
    with TemporaryDirectory() as root:
        exercise(root)
