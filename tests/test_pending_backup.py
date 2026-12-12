"""Backups preserve completed work and reject a queue whose payloads are not archived."""

import json
import secrets
import sqlite3
from contextlib import closing, nullcontext
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from backend import backup, db, pg_backup


@pytest.fixture()
def workspace():
    """Exercise the real backup engine without importing unrelated network analyzers."""
    assert db.DATA.name.startswith("sentinel-suite-") and db.engine.name == "sqlite"
    with db.engine.begin() as conn:
        db.Base.metadata.drop_all(conn)
        conn.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
    db.migrate()
    with db.Session(db.engine) as session, session.begin():
        session.add(
            db.User(username="backup-test", role="Administrator", password_hash="unused-test-hash")
        )


def attempt(data):
    with db.Session(db.engine) as session, session.begin():
        row = db.Attempt(token=str(uuid4()), actor_id=1, data=data)
        session.add(row)
        session.flush()
        return row.id


def snapshot_with_evidence(tmp_path):
    content = b"Synthetic evidence"
    blob = secrets.token_hex(24)
    (db.DATA / blob).write_bytes(content)
    with db.Session(db.engine) as session, session.begin():
        case = db.Incident(data={"title": "Queue recovery"})
        session.add(case)
        session.flush()
        session.add(
            db.Evidence(incident_id=case.id, blob=blob, data={"sha256": db.digest(content)})
        )
    folder = tmp_path / "snapshot"
    assert backup.snapshot(folder) == 2
    return folder


def refresh_database_hash(folder):
    path = folder / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest["sentinel.sqlite"] = backup.fingerprint(folder / "sentinel.sqlite")
    path.write_text(json.dumps(manifest))


@pytest.mark.parametrize("status", ["queued", "running", "cancelling"])
def test_pending_snapshot_refused_before_copy(workspace, tmp_path, monkeypatch, status):
    key = attempt({"background": True, "status": status})

    def no_destination(*args):
        pytest.fail("A pending import must be rejected before creating or copying a snapshot")

    monkeypatch.setattr(backup, "private_destination", no_destination)
    target = tmp_path / "blocked"
    with pytest.raises(ValueError, match="Pending background imports"):
        backup.snapshot(target)
    assert not target.exists()
    with db.Session(db.engine) as session:
        assert session.get(db.Attempt, key).data["status"] == status


@pytest.mark.parametrize("status", ["queued", "running", "cancelling"])
def test_pending_restore_refused_with_cleanup(workspace, tmp_path, monkeypatch, status):
    folder = snapshot_with_evidence(tmp_path)
    with closing(sqlite3.connect(folder / "sentinel.sqlite")) as conn:
        conn.execute(
            "INSERT INTO attempts(created_at,data,token,actor_id) VALUES(?,?,?,1)",
            (db.now(), json.dumps({"background": True, "status": status}), str(uuid4())),
        )
        conn.commit()
    refresh_database_hash(folder)
    source_hash = backup.fingerprint(folder / "sentinel.sqlite")
    copied = []
    real_copy = backup.copy_verified

    def tracked_copy(source, target, expected):
        copied.append(source.name)
        return real_copy(source, target, expected)

    monkeypatch.setattr(backup, "copy_verified", tracked_copy)
    target = tmp_path / "restored"
    with pytest.raises(ValueError, match="Pending background imports"):
        backup.restore(folder, target)
    assert not target.exists()
    assert copied == ["sentinel.sqlite"]
    assert backup.fingerprint(folder / "sentinel.sqlite") == source_hash
    with db.Session(db.engine) as session:
        assert session.scalar(db.sa.select(db.sa.func.count()).select_from(db.Evidence)) == 1


def test_terminal_jobs_and_legacy_attempts_round_trip(workspace, tmp_path):
    records = [
        {"background": True, "status": state}
        for state in ("completed", "partial", "failed", "cancelled")
    ] + [{"status": "running"}, {"background": False, "status": "queued"}]
    for data in records:
        attempt(data)
    source = tmp_path / "snapshot"
    target = tmp_path / "restored"
    assert backup.snapshot(source) == backup.restore(source, target) == 1
    with closing(sqlite3.connect(target / "sentinel.sqlite")) as conn:
        restored = [json.loads(row[0]) for row in conn.execute("SELECT data FROM attempts")]
    assert restored == records


def test_rc1_snapshot_without_attempts_remains_restorable(workspace, tmp_path):
    folder = snapshot_with_evidence(tmp_path)
    with closing(sqlite3.connect(folder / "sentinel.sqlite")) as conn:
        conn.execute("DROP TABLE attempts")
        conn.execute("UPDATE alembic_version SET version_num = '002'")
        conn.commit()
    refresh_database_hash(folder)
    target = tmp_path / "restored-rc1"
    assert backup.restore(folder, target) == 2
    with closing(sqlite3.connect(target / "sentinel.sqlite")) as conn:
        assert conn.execute("SELECT count(*) FROM evidence").fetchone()[0] == 1
        assert not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='attempts'"
        ).fetchone()


def test_postgres_snapshot_preflight_uses_decoded_metadata(tmp_path, monkeypatch):
    """Exercise the PG guard with its DB boundary mocked, without claiming a PG run."""
    conn = MagicMock()
    conn.scalars.return_value = [{"background": True, "status": "queued"}]
    monkeypatch.setattr(
        db, "engine", SimpleNamespace(name="postgresql", begin=lambda: nullcontext(conn))
    )
    monkeypatch.setattr(pg_backup, "verify_schema", lambda connection: "003")

    def no_evidence(*args):
        pytest.fail("The PostgreSQL guard must run before evidence or table export")

    monkeypatch.setattr(pg_backup, "evidence", no_evidence)
    target = tmp_path / "postgres-snapshot"
    with pytest.raises(ValueError, match="Pending background imports"):
        pg_backup.snapshot(target)
    assert not target.exists()
    statement = conn.scalars.call_args.args[0].compile(dialect=postgresql.dialect())
    assert "attempts.data" in str(statement) and not statement.params
    conn.connection.driver_connection.cursor.assert_not_called()


@pytest.mark.parametrize(
    "data",
    [
        {"background": True},
        {"background": True, "status": "unknown"},
        {"background": 1, "status": "running"},
        {"background": "true", "status": "queued"},
        {"background": True, "status": ["queued"]},
    ],
)
def test_corrupt_background_metadata_blocks_snapshot_and_restore(workspace, tmp_path, data):
    # A missing status cannot survive startup. SQLite and PostgreSQL can also
    # interpret non-boolean JSON as active while Python's "is True" misses it.
    source = tmp_path / "clean"
    backup.snapshot(source)
    attempt(data)
    with pytest.raises(ValueError, match="Invalid import attempt metadata"):
        backup.snapshot(tmp_path / "blocked")
    assert not (tmp_path / "blocked").exists()
    with closing(sqlite3.connect(source / "sentinel.sqlite")) as conn:
        conn.execute(
            "INSERT INTO attempts(created_at,data,token,actor_id) VALUES(?,?,?,1)",
            (db.now(), json.dumps(data), str(uuid4())),
        )
        conn.commit()
    refresh_database_hash(source)
    with pytest.raises(ValueError, match="Invalid import attempt metadata"):
        backup.restore(source, tmp_path / "rejected")
    assert not (tmp_path / "rejected").exists()
