"""Exercise a matched PostgreSQL + evidence recovery in disposable databases only."""

import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import sql
from sqlalchemy import URL, create_engine, func, select, text


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


@contextmanager
def pg_server(bin_dir, root):
    """Run a private local cluster, or use the dedicated CI service when explicitly set."""
    if bin_dir is None:
        port = int(os.environ["SENTINEL_TEST_PORT"])
        password = os.environ["SENTINEL_TEST_PASSWORD"]
        require(1024 <= port <= 65535 and len(password) >= 16, "Expected dedicated CI service")
        yield port, password
        return
    binaries = bin_dir.resolve(strict=True)
    data = root / "pgdata"
    pw = secrets.token_hex(32)
    pwfile = root / "bootstrap"
    pwfile.write_text(pw)
    pwfile.chmod(0o600)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    subprocess.run(
        [
            binaries / "initdb",
            "--encoding=UTF8",
            "--locale=C",
            "--auth=scram-sha-256",
            "-U",
            "postgres",
            f"--pwfile={pwfile}",
            "-D",
            data,
        ],
        input=(pw + "\n").encode(),
        stdout=subprocess.DEVNULL,
        check=True,
    )
    cmd = [binaries / "pg_ctl", "-w", "-D", data]
    try:
        subprocess.run(
            [
                *cmd,
                "-l",
                root / "pg.log",
                "-o",
                f"-p {port} -h 127.0.0.1 -c unix_socket_directories='' -c shared_buffers=128MB -c max_connections=25",
                "start",
            ],
            stdout=subprocess.DEVNULL,
            check=True,
        )
        yield port, pw
    finally:
        if (data / "postmaster.pid").is_file():
            subprocess.run([*cmd, "-m", "fast", "stop"], stdout=subprocess.DEVNULL, check=True)


@contextmanager
def databases(server, n):
    """Names are generated here. Never select the operator's application database."""
    port, password = server
    names = []
    with psycopg.connect(
        host="127.0.0.1",
        port=port,
        user="postgres",
        password=password,
        dbname="postgres",
        autocommit=True,
    ) as conn:
        try:
            for _ in range(n):
                name = "sentinel_trial_" + secrets.token_hex(10)
                conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
                names.append(name)
            yield [
                URL.create(
                    "postgresql+psycopg",
                    host="127.0.0.1",
                    port=port,
                    username="postgres",
                    password=password,
                    database=name,
                    query={"connect_timeout": "5"},
                ).render_as_string(hide_password=False)
                for name in names
            ]
        finally:
            for name in names:
                conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def recovery(root, urls):
    require("backend.db" not in sys.modules, "Use a new interpreter")
    source, target = urls
    os.environ.update(DATABASE_URL=source, SENTINEL_DATA=str(root / "vault"))
    from fastapi.testclient import TestClient

    from backend import auth, db, lab, operations, pg_backup, pipeline
    from backend.main import app

    def counts():
        with db.Session(db.engine) as s:
            return {
                t.name: s.scalar(select(func.count()).select_from(t))
                for t in db.Base.metadata.sorted_tables
            }

    def reject(fn, what, reason=None):
        try:
            fn()
        except (ValueError, FileExistsError) as exc:
            if reason is not None:
                require(reason in str(exc), f"Unexpected refusal for {what}")
            return
        raise RuntimeError("Expected refusal: " + what)

    db.migrate()
    archive = root / "archive"
    pending_states = ("queued", "running", "cancelling")
    pending_reason = "Pending background imports"
    key = secrets.token_urlsafe(24)
    viewer = secrets.token_urlsafe(24)
    vault = root / "restored"
    try:
        with db.Session(db.engine) as s, s.begin():
            pipeline.initialize(s)
            user = db.User(username="owner", role=auth.ADMIN, password_hash=auth.password(key))
            s.add(user)
            s.flush()
            operations.create(
                s, user, "users", {"username": "reader", "password": viewer, "role": "Viewer"}
            )
            lab.seed(s, user)
            attempt = db.Attempt(
                token=str(uuid4()),
                actor_id=user.id,
                data={"background": True, "status": "completed"},
            )
            s.add(attempt)
            db.audit(s, "owner", "synthetic", "recovery")
            attempt_id = attempt.id
            old_session, _ = auth.login(s, "owner", key)
            blob = s.scalar(select(db.Evidence)).blob
            source_build = s.scalar(text("SHOW server_version"))
            max_user = s.scalar(select(func.max(db.User.id)))
        original = counts()
        require(
            original["sessions"]
            and original["alert_events"]
            and original["incident_events"]
            and original["evidence"],
            "Missing links or active session",
        )
        metadata = pg_backup.snapshot(archive)
        for state in pending_states:
            with db.Session(db.engine) as s, s.begin():
                s.get(db.Attempt, attempt_id).data = {"background": True, "status": state}
            blocked = root / "blocked"
            reject(lambda: pg_backup.snapshot(blocked), "pending snapshot", pending_reason)
            require(not blocked.exists(), "Pending snapshot left a partial directory")
            # Model an archive from an older tool with no queue preflight. Use the
            # actual JSONB projection and a matching digest to exercise restore's
            # state check rather than the unrelated corrupted-file check.
            fixture = shutil.copytree(archive, root / state)
            manifest = json.loads((fixture / "manifest.json").read_text())
            with (
                db.engine.connect() as conn,
                conn.connection.driver_connection.cursor() as cur,
                (fixture / "attempts.copy").open("wb") as stream,
            ):
                manifest["tables"]["attempts"] = pg_backup.export_table(
                    cur, db.Attempt.__table__, stream
                )
            (fixture / "manifest.json").write_text(json.dumps(manifest))
        with db.Session(db.engine) as s, s.begin():
            s.get(db.Attempt, attempt_id).data = {"background": True, "status": "completed"}
        sample = db.DATA / blob
        original_bytes = sample.read_bytes()
        sample.write_bytes(b"synthetic change")
        reject(lambda: pg_backup.snapshot(root / "bad"), "modified source copy")
        require(not (root / "bad").exists(), "Partial backup was visible after failure")
        sample.write_bytes(original_bytes)
    finally:
        db.engine.dispose()
    # Only this dedicated short-lived process changes the engine binding.
    db.engine = create_engine(target, hide_parameters=True)
    db.migrate()
    try:
        for state in pending_states:
            reject(
                lambda state=state: pg_backup.restore(root / state, vault),
                "pending restore",
                pending_reason,
            )
            require(
                not vault.exists() and not any(counts().values()),
                "Pending import left restored files or rows",
            )
        copy = archive / blob
        copy.write_bytes(b"broken")
        reject(lambda: pg_backup.restore(archive, vault), "modified archive")
        require(
            not vault.exists() and not any(counts().values()), "Failed import left files or rows"
        )
        copy.write_bytes(original_bytes)
        result = pg_backup.restore(archive, vault)
        expected = {**original, "sessions": 0}
        require(
            counts() == expected and result["blobs"] == original["evidence"],
            "Different restored inventory",
        )
        reject(lambda: pg_backup.restore(archive, root / "again"), "non-empty target")
        require(not (root / "again").exists(), "Unexpected directory after refusal")
        db.DATA = operations.DATA = vault
        with db.Session(db.engine) as s, s.begin():
            require(db.check_audit(s), "Restored audit mismatch")
            require(
                s.get(db.Attempt, attempt_id).data == {"background": True, "status": "completed"},
                "Terminal import history changed during restore",
            )
            copies = s.scalars(select(db.Evidence)).all()
            require(
                all(operations.verify(ev, "owner")["valid"] for ev in copies),
                "Custody check failed",
            )
            new = db.User(
                username="post-restore",
                role="Viewer",
                password_hash=auth.password(secrets.token_urlsafe(24)),
            )
            s.add(new)
            s.flush()
            require(new.id > max_user, "Restored sequence did not advance")
        with TestClient(app, base_url="https://testserver") as client:
            client.cookies.set("session", old_session)
            require(client.get("/api/v1/me").status_code == 401, "Old session remained valid")
            client.cookies.clear()
            for name, secret, code in [("reader", viewer, 403), ("owner", key, 200)]:
                client.post(
                    "/api/v1/login", json={"username": name, "password": secret}
                ).raise_for_status()
                require(
                    client.get("/api/v1/evidence").status_code == code,
                    "Restored permission mismatch",
                )
                client.post("/api/v1/logout").raise_for_status()
        print(
            json.dumps(
                dict(
                    postgresql=source_build,
                    revision=result["revision"],
                    restored_counts=expected,
                    table_contents_rehashed=result["tables"],
                    verified_evidence=metadata["blobs"],
                    audit_valid=True,
                    session_invalidated=True,
                    admin_evidence_status=200,
                    viewer_evidence_status=403,
                    sequence_advanced=True,
                    terminal_history_verified=True,
                    pending_snapshot_rejected=pending_states,
                    pending_restore_rolled_back=pending_states,
                    failures_rejected=[
                        "changed source",
                        "damaged archive with transaction rollback",
                        "populated destination",
                    ],
                ),
                indent=2,
            )
        )
    finally:
        db.engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--postgres-bin",
        type=Path,
        help="Trusted PostgreSQL bin directory, or omit for the dedicated CI service",
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="sentinel-recovery-") as name:
        root = Path(name).resolve()
        with pg_server(args.postgres_bin, root) as server, databases(server, 2) as urls:
            recovery(root, urls)


if __name__ == "__main__":
    main()
