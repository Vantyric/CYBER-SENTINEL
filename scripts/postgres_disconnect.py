"""Drop a real client connection during an uncommitted job, only in a new test database."""

import argparse
import json
import os
import secrets
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from scripts.postgres_recovery import databases, pg_server, require


def drill(root, urls):
    require("backend.db" not in sys.modules, "Run in a separate interpreter")
    os.environ.update(DATABASE_URL=urls[0], SENTINEL_DATA=str(root / "vault"), SECURE_COOKIE="0")
    from fastapi.testclient import TestClient
    from sqlalchemy import func, select

    from backend import auth, db, main, pg_backup, pipeline

    try:
        with TestClient(main.app) as c:
            c.base_url = "http://testserver/api/v1/"
            password = secrets.token_urlsafe(24)
            with db.Session(db.engine) as s, s.begin():
                s.add(
                    db.User(username="lab", role=auth.ADMIN, password_hash=auth.password(password))
                )
            c.post("login", json=dict(username="lab", password=password)).raise_for_status()

            def job(query=""):
                sample = Path("sample-data/log-ssh.txt").read_bytes()
                key = (
                    c.post("ingest/jobs?format=ssh" + query, files={"file": ("test.log", sample)})
                    .raise_for_status()
                    .json()["id"]
                )
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    result = c.get(f"ingest/jobs/{key}").raise_for_status().json()
                    if result["status"] in ("completed", "failed"):
                        return result
                    time.sleep(0.01)
                raise RuntimeError("Job deadline")

            observed = []

            def drop(session, *args, **kwargs):
                observed.append(session.scalar(select(func.count()).select_from(db.Event)))
                conn = session.connection().connection.driver_connection
                conn.close()
                require(conn.closed, "client connection remained open")
                session.execute(select(db.Event.id).limit(1))

            with patch.object(pipeline, "correlate", drop):
                lost = job()
            require(observed == [6] and lost["status"] == "failed", "disconnect not observed")
            for resource in ("events", "alerts", "imports"):
                require(c.get(resource).json()["total"] == 0, "partial import")
            recovered = job("&retry_of=" + str(lost["id"]))
            require(
                recovered["status"] == "completed" and recovered["accepted"] == 6, "retry failed"
            )
            require(job()["duplicates"] == 6, "duplicate replay")
            require(c.get("events").json()["total"] == 6, "wrong event count")
            row = (
                c.post("files", files={"file": ("test.bin", b"synthetic")})
                .raise_for_status()
                .json()
            )
            with db.Session(db.engine) as s, s.begin():
                s.get(db.File, row["id"]).created_at = "2001-01-01T00:00:00+00:00"
            p = c.post("retention/preview", json={}).raise_for_status().json()
            result = (
                c.post(
                    "retention/execute",
                    json=dict(preview=p["preview"], ids=[row["id"]], confirm="REMOVE"),
                )
                .raise_for_status()
                .json()
            )
            archive = db.DATA / "retention-backups" / result["backup"]
            with db.Session(db.engine) as s:
                require(
                    db.check_audit(s) and s.get(db.File, row["id"]) is None, "retention transaction"
                )
        db.engine.dispose()
        db.engine = db.sa.create_engine(urls[1], hide_parameters=True)
        db.migrate()
        pg_backup.restore(archive, root / "restore")
        with db.Session(db.engine) as s:
            require(
                db.check_audit(s) and s.get(db.File, row["id"]) is not None, "recovery snapshot"
            )
        print(
            json.dumps(
                dict(
                    database="PostgreSQL",
                    disconnect="psycopg close before correlation",
                    uncommitted_rows=observed[0],
                    partial_rows=0,
                    retry=6,
                    duplicates=6,
                    retention_restore=True,
                    audit=True,
                )
            )
        )
    finally:
        db.engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--postgres-bin", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        with pg_server(args.postgres_bin, root) as server, databases(server, 2) as urls:
            drill(root, urls)
