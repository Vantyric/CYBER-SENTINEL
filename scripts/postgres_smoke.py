"""Smoke-test an explicitly provisioned empty, throwaway PostgreSQL 17 database.

Set SENTINEL_TEST_PORT and SENTINEL_TEST_PASSWORD for a loopback-only PostgreSQL
instance with a blank sentinel_ci database. The operator disposes of that instance
afterward. Never uses an application DATABASE_URL or a real evidence directory.
"""

import json
import os
import secrets
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import URL, inspect, text


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def exercise(client, secret):
    from backend import db, pipeline
    from backend.analysis import demo_pcap

    def request(method, endpoint, **kwargs):
        response = client.request(method, "/api/v1/" + endpoint, **kwargs)
        require(response.is_success, f"{method} {endpoint} failed with HTTP {response.status_code}")
        return response.json()

    def upload(endpoint, name, data):
        return request("POST", endpoint, files={"file": (name, data)})

    def job_result(key):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            result = request("GET", f"ingest/jobs/{key}")
            if result["status"] in ("completed", "partial", "failed", "cancelled"):
                return result
            time.sleep(0.01)
        raise RuntimeError("Background import did not finish within the smoke-test deadline")

    request("POST", "login", json={"username": "pg-check", "password": secret})
    seed = request("POST", "lab/seed")
    require(seed["scenarios"] == 30 and seed["alerts"] > 0 and not seed["rejected"], "Lab seed")
    require(request("POST", "lab/seed")["accepted"] == 0, "Lab reseed was not idempotent")
    dashboard = request("GET", "overview")
    require(dashboard["training"] and dashboard["total"] == seed["accepted"], "Overview total")
    require(sum(dashboard["severity"].values()) == seed["alerts"], "Alert grouping")
    require(sum(p["events"] for p in dashboard["series"]) == dashboard["period"], "Event buckets")
    sample = Path("sample-data/log-ssh.txt").read_bytes()
    imported = upload("ingest?format=ssh", "sample.txt", sample)
    require(imported["accepted"] == 6 and imported["alerts"] == 2, "SSH detection")
    duplicate = upload("ingest?format=ssh", "sample.txt", sample)
    require(duplicate["duplicates"] == 6 and not duplicate["accepted"], "Replay")
    queued = client.post(
        "/api/v1/ingest/jobs?format=ssh", files={"file": ("duplicate.txt", sample)}
    )
    require(queued.status_code == 202, "Background import acceptance")
    background = job_result(queued.json()["id"])
    require(
        background["status"] == "completed"
        and background["duplicates"] == 6
        and background["accepted"] == background["alerts"] == 0,
        "Background duplicate replay",
    )

    # Pause after insertion inside the real transaction, then cancel through the API.
    # Readers must see the old snapshot and all inserted data must roll back together.
    before_cancel = {
        name: request("GET", name)["total"] for name in ("events", "alerts", "imports")
    }
    entered, release = threading.Event(), threading.Event()
    original_correlate = pipeline.correlate

    def paused_correlate(*args, **kwargs):
        entered.set()
        require(release.wait(15), "Cancellation barrier timed out")
        return original_correlate(*args, **kwargs)

    cancellable = json.dumps(
        {
            "timestamp": "2026-12-12T12:00:00Z",
            "event_id": "pg-cancel-" + secrets.token_hex(8),
            "host": "pg-cancel-unique",
            "event_type": "login_success",
            "severity": "low",
            "username": "synthetic-cancel-check",
            "source_ip": "192.0.2.77",
        }
    ).encode()
    with patch.object(pipeline, "correlate", paused_correlate):
        try:
            cancellation = client.post(
                "/api/v1/ingest/jobs?format=jsonl", files={"file": ("cancel.jsonl", cancellable)}
            )
            require(cancellation.status_code == 202, "Cancellable background import acceptance")
            cancel_id = cancellation.json()["id"]
            require(entered.wait(15), "Background job did not enter its database transaction")
            require(
                request("GET", "events", params={"host": "pg-cancel-unique"})["total"] == 0,
                "Uncommitted background event became visible",
            )
            response = client.post(f"/api/v1/ingest/jobs/{cancel_id}/cancel")
            require(response.status_code == 202, "Background cancellation request")
        finally:
            release.set()
        cancelled = job_result(cancel_id)
    require(cancelled["status"] == "cancelled", "Background cancellation result")
    require(
        {name: request("GET", name)["total"] for name in before_cancel} == before_cancel,
        "Cancelled background import left committed rows",
    )
    with db.Session(db.engine) as session:
        require(db.check_audit(session), "Background import audit continuity")
    query = request("GET", "events", params={"q": "username:trainee host:lab-gateway"})
    require(query["total"] == 6, "JSONB event filter")
    alerts = request("GET", "alerts", params={"rule_id": "CS-002", "status": "open"})
    require(alerts["total"] > 0, "JSONB alert filter")
    alert = alerts["items"][0]
    require(request("GET", f"events?alert_id={alert['id']}")["total"] == 4, "Alert links")
    capture = upload("network", "training.pcap", demo_pcap())
    require(capture["packet_count"] > 0 and capture["flows"], "PCAP metadata")
    marker = upload("files", "marker.txt", b"SENTINEL_TEST")
    require("LabMarker" in marker["matches"], "Static marker")
    case = request("GET", "incidents")["items"][0]
    receipt = upload(
        f"evidence?incident_id={case['id']}&source=lab", "receipt.txt", b"Synthetic receipt"
    )
    require(request("POST", f"evidence/{receipt['id']}/verify")["valid"], "Evidence integrity")
    summary = request("POST", "reports", json={"resource": "rules", "title": "Rule summary"})
    signal_counts = summary["data"]["alert_counts"]
    require(sum(signal_counts.values()) == seed["alerts"] + imported["alerts"], "Rule grouping")
    # Exercise the JSONB case grants and report source predicates with a
    # second authenticated account. Keep its original session after revocation.
    admin = {"Cookie": "session=" + client.cookies["session"]}
    account = {"username": "pg-reader", "password": secrets.token_urlsafe(24)}
    request("POST", "users", json={**account, "role": "Incident Responder"})
    policy = {"manager": "pg-check", "readers": ["pg-reader"], "editors": []}
    endpoint = f"incidents/{case['id']}/access"
    request("PATCH", endpoint, json=policy)
    request("POST", "login", json=account)
    require(request("GET", "incidents")["total"] == 1, "Case query isolation")
    require(request("GET", "incidents?q=_members")["total"] == 0, "Hidden membership")
    require(request("GET", "incidents?q=Synthetic")["total"] == 1, "Public case fields")
    require(
        request("GET", "overview")["active"] + request("GET", "overview")["closed"] == 1,
        "Case overview isolation",
    )
    require(request("GET", "lab")["total"] > 0, "Case exercises")
    require(
        request("GET", f"evidence/{receipt['id']}/manifest")["incident_id"] == case["id"],
        "Manifest access",
    )
    require(not request("GET", f"incidents/{case['id']}")["can_edit"], "Case read grant")
    saved = request(
        "POST",
        "reports",
        json={"resource": "incidents", "target_id": case["id"], "title": "PG read grant"},
    )
    report_id = saved["id"]
    require(request("GET", f"reports/{report_id}")["data"] == saved["data"], "Targeted report")
    require(request("GET", f"export/reports?q=id:{report_id}"), "Report export")
    request("PATCH", endpoint, headers=admin, json={**policy, "readers": []})
    for path in (
        f"incidents/{case['id']}",
        f"evidence/{receipt['id']}/manifest",
        f"reports/{report_id}",
    ):
        require(client.get("/api/v1/" + path).status_code == 404, "Revocation did not take effect")
    require(request("GET", "reports")["total"] == 0, "Snapshot totals after revocation")
    require(
        request("GET", f"export/reports?q=id:{report_id}") == [], "Snapshot export after revocation"
    )
    request("POST", "logout")
    require(client.get("/api/v1/me").status_code == 401, "Session revocation")
    return {
        "seed_events": seed["accepted"],
        "seed_alerts": seed["alerts"],
        "ssh_events": imported["accepted"],
        "ssh_alerts": imported["alerts"],
        "duplicates": duplicate["duplicates"],
        "background_duplicates": background["duplicates"],
        "background_cancelled": cancelled["status"] == "cancelled",
        "background_cancel_rollback": True,
        "filtered_events": query["total"],
        "packets": capture["packet_count"],
        "marker": marker["matches"],
        "evidence_verified": True,
        "case_grant_and_revocation": True,
        "overview_events": dashboard["total"],
        "rule_report_counts": signal_counts,
    }


def main():
    port = int(os.environ["SENTINEL_TEST_PORT"])
    password = os.environ["SENTINEL_TEST_PASSWORD"]
    require(1024 <= port <= 65535 and len(password) >= 16, "Use a disposable instance")
    url = URL.create(
        "postgresql+psycopg",
        host="127.0.0.1",
        port=port,
        username="postgres",
        password=password,
        database="sentinel_ci",
        query={"connect_timeout": "5"},
    )
    with tempfile.TemporaryDirectory(prefix="sentinel-pg-check-") as tmp:
        os.environ["SENTINEL_DATA"] = tmp
        os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
        from backend import auth, db
        from backend.main import app

        require(db.engine.url == url and db.DATA == Path(tmp).resolve(), "Isolation guard")
        try:
            with db.engine.connect() as conn:
                version = conn.scalar(text("SHOW server_version"))
                require(version.startswith("17."), "Expected PostgreSQL 17")
                require(not inspect(conn).get_table_names(), "Refusing a populated database")
            db.migrate()
            with db.Session(db.engine) as session:
                revision = session.scalar(text("SELECT version_num FROM alembic_version"))
                require(revision == "003", "Unexpected migration head")
                dtype = session.scalar(
                    text("SELECT pg_typeof(data)::text FROM (SELECT (NULL::events).data) AS e")
                )
                require(dtype == "jsonb", "Expected JSONB")
                secret = secrets.token_urlsafe(24)
                session.add(
                    db.User(
                        username="pg-check", password_hash=auth.password(secret), role=auth.ADMIN
                    )
                )
                session.commit()
            with TestClient(app, base_url="https://testserver") as client:
                results = exercise(client, secret)
            with db.Session(db.engine) as session:
                audits = session.scalar(text("SELECT count(*) FROM audit"))
                require(audits >= 9 and db.check_audit(session), "Audit chain")
            print(
                json.dumps(
                    {
                        "postgresql": version,
                        "revision": revision,
                        "storage": dtype,
                        "audit_entries": audits,
                        "audit_verified": True,
                        **results,
                    },
                    indent=2,
                )
            )
        finally:
            db.engine.dispose()


if __name__ == "__main__":
    main()
