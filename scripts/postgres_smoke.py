"""Smoke-test an explicitly provisioned empty, throwaway PostgreSQL 17 database.

Set SENTINEL_TEST_PORT and SENTINEL_TEST_PASSWORD for a loopback-only PostgreSQL
instance with a blank sentinel_ci database. The operator disposes of that instance
afterward. Never uses an application DATABASE_URL or a real evidence directory.
"""

import json
import os
import secrets
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import URL, inspect, text


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def exercise(client, secret):
    from backend.analysis import demo_pcap

    def request(method, endpoint, **kwargs):
        response = client.request(method, "/api/v1/" + endpoint, **kwargs)
        require(response.is_success, f"{method} {endpoint} failed with HTTP {response.status_code}")
        return response.json()

    def upload(endpoint, name, data):
        return request("POST", endpoint, files={"file": (name, data)})

    request("POST", "login", json={"username": "pg-check", "password": secret})
    seed = request("POST", "lab/seed")
    require(seed["scenarios"] == 10 and seed["alerts"] > 0 and not seed["rejected"], "Lab seed")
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
    request("POST", "logout")
    require(client.get("/api/v1/me").status_code == 401, "Session revocation")
    return {
        "seed_events": seed["accepted"],
        "seed_alerts": seed["alerts"],
        "ssh_events": imported["accepted"],
        "ssh_alerts": imported["alerts"],
        "duplicates": duplicate["duplicates"],
        "filtered_events": query["total"],
        "packets": capture["packet_count"],
        "marker": marker["matches"],
        "evidence_verified": True,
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
