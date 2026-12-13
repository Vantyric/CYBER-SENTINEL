"""Destructive paths run exclusively inside the test suite's temporary SQLite vault."""

import json
import sqlite3
from contextlib import closing

import pytest

from backend import backup, db, retention

RAW = b"temporary analysis"


def analysis(api, raw=RAW):
    result = api.post("files", files={"file": ("synthetic", raw)}).raise_for_status().json()
    with db.Session(db.engine) as session, session.begin():
        session.get(db.File, result["id"]).created_at = "2001-01-01T00:00:00+00:00"
    return result["id"]


def preview(api):
    return api.post("retention/preview", json={}).raise_for_status().json()


def execute(api, p, ids=(1,)):
    return api.post(
        "retention/execute", json={"preview": p["preview"], "ids": list(ids), "confirm": "REMOVE"}
    )


def test_hold_report_and_late_case(api):
    analysis(api)
    p = preview(api)
    assert p["items"][0]["eligible"] and not p["automatic"] and p["storage"]["queue_slots"] == 8

    def hold(row, value):
        return api.post(
            "retention/files/1/hold", json=dict(enabled=value, revision=row["revision"])
        )

    hold(p["items"][0], True).raise_for_status()
    assert execute(api, p).status_code == 409
    p = preview(api)
    assert p["items"][0]["reasons"] == ["held"] and execute(api, p).status_code == 409
    hold(p["items"][0], False).raise_for_status()
    p = preview(api)
    api.post("incidents", json={"title": "related"}).raise_for_status()
    api.post(
        "evidence?incident_id=1&source=generated", files={"file": ("archive", RAW)}
    ).raise_for_status()
    assert execute(api, p).status_code == 409
    p = preview(api)
    assert p["items"][0]["cases"] == [1] and not p["items"][0]["eligible"]
    analysis(api, b"other")
    p = preview(api)
    api.post("reports", json={"resource": "files", "title": "keep"}).raise_for_status()
    assert execute(api, p, [2]).status_code == 409
    assert preview(api)["items"][1]["reports"] == [1]
    assert api.get("files").json()["total"] == 2
    assert api.post("evidence/1/verify", json={}).json()["valid"]


def test_recoverable_manual_execution(api, tmp_path):
    analysis(api)
    api.post("files", files={"file": ("new", b"new")}).raise_for_status()
    api.post("incidents", json={"title": "case"}).raise_for_status()
    api.post(
        "evidence?incident_id=1&source=lab", files={"file": ("exhibit", b"case")}
    ).raise_for_status()
    p = preview(api)
    assert p["items"][1]["reasons"] == ["recent"]
    assert execute(api, p, [1, 2]).status_code == 409
    p = preview(api)
    r = execute(api, p).raise_for_status().json()
    assert r["removed"] == 1 and execute(api, p).status_code == 409
    assert api.get("files").json()["total"] == 1
    archive = db.DATA / "retention-backups" / r["backup"]
    assert backup.fingerprint(archive / "manifest.json") == r["manifest_sha256"]
    target = tmp_path / "restored"
    backup.restore(archive, target)
    with closing(sqlite3.connect(target / "sentinel.sqlite")) as conn:
        assert conn.execute("select count(*) from files").fetchone() == (2,)
        blob, record = conn.execute("select blob,data from evidence").fetchone()
        assert db.digest((target / blob).read_bytes()) == json.loads(record)["sha256"]
    with db.Session(db.engine) as session:
        assert db.check_audit(session)
        assert (
            r["backup"]
            in session.scalars(db.sa.select(db.Audit).order_by(db.Audit.id.desc()))
            .first()
            .data["target"]
        )


def test_role_capacity_and_pending(api, monkeypatch):
    analysis(api)
    p = preview(api)
    with db.Session(db.engine) as session, session.begin():
        session.add(
            db.Attempt(token="job", actor_id=1, data={"background": True, "status": "queued"})
        )
    assert not preview(api)["idle"] and execute(api, p).status_code == 409
    assert execute(api, preview(api)).status_code == 409
    with db.Session(db.engine) as session, session.begin():
        session.get(db.Attempt, 1).data = {"background": True, "status": "cancelled"}

    def full(*args):
        raise OSError(28, "no space")

    monkeypatch.setattr(backup, "snapshot", full)
    assert execute(api, preview(api)).status_code == 503
    with db.Session(db.engine) as session, session.begin():
        assert session.get(db.File, 1) and db.check_audit(session)
        session.get(db.User, 1).role = "SOC Analyst"
    assert api.post("retention/preview", json={}).status_code == 403
    assert execute(api, p).status_code == 403
    assert (
        api.post(
            "retention/files/1/hold", json={"enabled": True, "revision": p["items"][0]["revision"]}
        ).status_code
        == 403
    )


def test_interruption_rolls_back_with_audit(api, monkeypatch):
    analysis(api)

    def interrupt(*args):
        args[0].flush()
        raise InterruptedError

    monkeypatch.setattr(db, "audit", interrupt)
    with db.Session(db.engine) as session:
        cache = {}
        actor = session.get(db.User, 1)
        p = retention.preview(session, actor, cache, "files", 0)
        with pytest.raises(InterruptedError):
            retention.execute(session, actor, cache, p["preview"], [1])
        session.rollback()
    with db.Session(db.engine) as session:
        assert session.get(db.File, 1) and db.check_audit(session)


def test_real_exit_during_manual_removal(tmp_path):
    import os
    import subprocess
    import sys

    env = dict(os.environ, SENTINEL_DATA=str(tmp_path / "child"))
    env.pop("DATABASE_URL", None)
    script = """
import os
from backend import auth,db,retention
db.migrate()
with db.Session(db.engine) as s,s.begin():
    s.add(db.User(username="operator",password_hash="disabled-fixture",role=auth.ADMIN))
    s.add(db.File(created_at="2001-01-01T00:00:00+00:00", data=dict(sha256=db.digest(b"lab"))))
    db.audit(s, "lab", "start","synthetic")
with db.Session(db.engine) as s:
    cache={}
    user=s.get(db.User,1)
    p=retention.preview(s,user,cache,"files",0)
    retention.execute(s,user,cache,p["preview"],[1])
    assert s.get(db.File,1) is None
    os._exit(73)
"""
    child = subprocess.run([sys.executable, "-c", script], env=env, timeout=30, cwd=db.ROOT)
    assert child.returncode == 73
    vault = tmp_path / "child"
    restore = tmp_path / "restore"
    archives = list((vault / "retention-backups").iterdir())
    assert len(archives) == 1
    backup.restore(archives[0], restore)
    for folder in (vault, restore):
        database = db.sa.create_engine(f"sqlite:///{folder}/sentinel.sqlite")
        try:
            with db.Session(database) as s:
                assert db.check_audit(s)
                assert s.get(db.File, 1).data["sha256"] == db.digest(b"lab")
                assert s.scalar(db.sa.select(db.sa.func.count()).select_from(db.Audit)) == 1
        finally:
            database.dispose()


def test_scope_override_is_bound_to_confirmation(api, monkeypatch):
    analysis(api)
    monkeypatch.setenv("SENTINEL_RETENTION_DAYS", "50")
    monkeypatch.setenv("SENTINEL_RETENTION_FILES_DAYS", "70")
    p = preview(api)
    assert p["days"] == 70 and retention.days("network") == 50
    monkeypatch.setenv("SENTINEL_RETENTION_FILES_DAYS", "100")
    assert execute(api, p).status_code == 409
    assert api.get("files").json()["total"] == 1
    monkeypatch.setenv("SENTINEL_RETENTION_NETWORK_DAYS", "0")
    assert api.post("retention/preview?scope=network", json={}).status_code == 422
