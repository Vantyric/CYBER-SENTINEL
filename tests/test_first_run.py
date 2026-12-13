"""Install-independent checks. Every new workspace lives in pytest's private directory."""

import json
import os
import secrets
import subprocess
import sys

import pytest

from scripts import workspace


def test_first_run_then_reopen(tmp_path):
    # The wizard imports storage once per process, exactly as the launcher does.
    # Stand in for the console build on backend-only CI.
    code = """
import sys, os, secrets
from pathlib import Path
from scripts import workspace
workspace.ROOT=Path(sys.argv[1])
mode = sys.argv[2]
secret=secrets.token_urlsafe(32)
if mode == 'setup':
    answers=iter(['ar','sqlite','analyst','1'])
    import builtins
    builtins.input=lambda prompt:next(answers)
    workspace.getpass.getpass=lambda prompt:secret
sys.argv=['workspace','--data',sys.argv[3], '--setup-only' if mode=='setup' else '--check']
workspace.main()
from backend import db,auth
with db.Session(db.engine) as session:
    user=session.get(db.User,1)
    assert user.role==auth.ADMIN and user.username=='analyst'
    if mode=='setup':
        assert auth.matches(user,secret)
    assert session.query(db.Event).count()==0
assert secret not in (db.DATA/'sentinel-workspace.json').read_text()
"""
    root = tmp_path / "code"
    (root / "frontend/dist").mkdir(parents=True)
    (root / "frontend/dist/index.html").write_text("console")
    path = tmp_path / "my workspace"
    for mode in ("setup", "check"):
        result = subprocess.run(
            [sys.executable, "-c", code, str(root), mode, str(path)],
            env=dict(os.environ, DATABASE_URL="ignored"),
            capture_output=True,
            text=True,
            check=True,
        )
        assert "جاهز" in result.stdout
    assert json.loads((path / workspace.MARKER).read_text()) == {
        "language": "ar",
        "database": "sqlite",
        "target": "sqlite",
    }


def test_empty_folder_cannot_replace_workspace(tmp_path, monkeypatch):
    root = tmp_path / "src"
    (root / "frontend/dist").mkdir(parents=True)
    (root / "frontend/dist/index.html").touch()
    monkeypatch.setattr(workspace, "ROOT", root)
    from types import SimpleNamespace

    for path in [root, root / "data", tmp_path, tmp_path / "no-such-folder"]:
        with pytest.raises(ValueError):
            workspace.run(SimpleNamespace(data=str(path), check=True))
    assert not (tmp_path / "no-such-folder").exists()


def test_db_requires_dedicated_local_endpoint(monkeypatch):
    for url in [
        "",
        "postgresql+psycopg://example.invalid/private",
        "postgresql+psycopg://localhost/postgres",
        "postgresql+psycopg://localhost/lab?host=elsewhere",
    ]:
        monkeypatch.setenv("DATABASE_URL", url)
        with pytest.raises(ValueError):
            workspace.database("postgresql")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://127.0.0.1/lab")
    target = workspace.database("postgresql")
    assert len(target) == 64
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://127.0.0.1/lab2")
    assert workspace.database("postgresql") != target
    assert workspace.database("sqlite") == "sqlite"
    assert "DATABASE_URL" not in os.environ


def test_password_confirmation(monkeypatch):
    for values in (["a" * 25], [secrets.token_urlsafe(24), secrets.token_urlsafe(24)]):
        inputs = iter(values)
        monkeypatch.setattr(workspace.getpass, "getpass", lambda _: next(inputs))
        with pytest.raises(ValueError):
            workspace.password("user", lambda x, y: x)


def test_launcher_preserves_active_port_and_can_restart():
    import socket

    with socket.socket() as listener:
        if os.name == "posix":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        host, port = listener.getsockname()
        with pytest.raises(OSError):
            workspace.check_port(port)
        with socket.create_connection((host, port), timeout=5) as client:
            conn, _ = listener.accept()
            conn.close()
            assert client.recv(1) == b""
    if os.name == "posix":
        workspace.check_port(port)
