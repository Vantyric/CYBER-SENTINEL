"""Crash a disposable subprocess with uncommitted events, then reopen the actual database."""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend import db


def test_abrupt_exit_replays_once(tmp_path):
    env = dict(os.environ, SENTINEL_DATA=str(tmp_path), SECURE_COOKIE="0")
    env.pop("DATABASE_URL", None)
    child = """
import os, secrets, time
from pathlib import Path
from fastapi.testclient import TestClient
from backend import auth, db, main, pipeline

with TestClient(main.app) as client:
    if os.environ['PHASE'] == 'interrupt':
        password = secrets.token_urlsafe(24)
        with db.Session(db.engine) as s, s.begin():
            s.add(db.User(username='reviewer',role=auth.ADMIN,password_hash=auth.password(password)))
        client.post('/api/v1/login',json={'username':'reviewer','password':password}).raise_for_status()
        def interrupt(*args, **kwargs):
            os._exit(73)
        pipeline.correlate = interrupt
        raw = Path('sample-data/log-ssh.txt').read_bytes()
        r = client.post('/api/v1/ingest/jobs?format=ssh',files={'file':('synthetic.txt',raw)})
        assert r.status_code == 202
        time.sleep(8)
        raise AssertionError('worker never reached correlation')
    for _ in range(400):
        with db.Session(db.engine) as s:
            if s.get(db.Attempt, 1).data['status'] == 'completed':
                break
        time.sleep(0.025)
    else:
        raise AssertionError('recovered job never completed')
"""
    storage = create_engine(f"sqlite:///{tmp_path}/sentinel.sqlite")
    try:
        for phase in ("interrupt", "restart", "reopen"):
            process = subprocess.run(
                [sys.executable, "-c", child],
                cwd=Path(__file__).resolve().parents[1],
                env=dict(env, PHASE=phase),
                timeout=30,
            )
            crashed = phase == "interrupt"
            assert process.returncode == (73 if crashed else 0)
            with Session(storage) as s:
                counts = [
                    s.scalar(select(func.count()).select_from(model))
                    for model in (db.Attempt, db.Source, db.Event, db.Alert, db.Link)
                ]
                assert counts == ([1, 0, 0, 0, 0] if crashed else [1, 1, 6, 2, 9])
                row = s.get(db.Attempt, 1)
                assert row.data["status"] == ("running" if crashed else "completed")
                assert row.data["restarts"] == int(not crashed)
                assert db.check_audit(s)
                path = tmp_path / "pending-imports" / (row.token + ".input")
                assert path.exists() == crashed
    finally:
        storage.dispose()
