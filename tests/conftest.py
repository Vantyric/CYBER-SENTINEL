"""The suite must never migrate or write to the operator's workspace."""

import os
import tempfile
from pathlib import Path

import pytest

sandbox = tempfile.TemporaryDirectory(prefix="sentinel-suite-")
os.environ.pop("DATABASE_URL", None)
os.environ["SECURE_COOKIE"] = "0"
os.environ["SENTINEL_DATA"] = sandbox.name


@pytest.fixture()
def api():
    import secrets

    from fastapi.testclient import TestClient

    from backend import auth, db, main

    assert db.DATA == Path(sandbox.name).resolve() and db.engine.name == "sqlite"
    with db.engine.begin() as conn:
        db.Base.metadata.drop_all(conn)
        conn.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
    with TestClient(main.app) as c:
        key = secrets.token_urlsafe(24)
        with db.Session(db.engine) as s, s.begin():
            s.add(db.User(username="operator", role=auth.ADMIN, password_hash=auth.password(key)))
        c.base_url = "http://testserver/api/v1/"
        c.key = key
        result = c.post("login", json=dict(username="operator", password=key))
        assert result.status_code == 200 and "httponly" in result.headers["set-cookie"].lower()
        yield c


def pytest_sessionfinish(session, exitstatus):
    """Return pooled handles before Windows removes the disposable suite directory."""
    import sys

    if "backend.db" in sys.modules:
        sys.modules["backend.db"].engine.dispose()
