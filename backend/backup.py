"""Offline non-overwriting backups. Keep the service stopped for both operations."""

import hashlib
import json
import os
import re
import shutil
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from . import db

BLOB = re.compile(r"[a-f0-9]{48}")
PENDING_IMPORT_STATES = ("queued", "running", "cancelling")
TERMINAL_IMPORT_STATES = ("completed", "partial", "failed", "cancelled")


def reject_pending_imports(records):
    """Queue payloads are not archived; never accept a snapshot that needs them."""
    for record in records:
        data = json.loads(record) if isinstance(record, str) else record
        if not isinstance(data, dict) or not isinstance(data.get("background", False), bool):
            raise ValueError("Invalid import attempt metadata")
        if not data.get("background"):
            continue  # Legacy synchronous attempts do not depend on a saved input.
        if data.get("status") in PENDING_IMPORT_STATES:
            raise ValueError("Pending background imports are not supported in backups")
        if data.get("status") not in TERMINAL_IMPORT_STATES:
            raise ValueError("Invalid import attempt metadata")


def sqlite_pending_imports(conn):
    # RC1 snapshots predate the attempts table; their recovery remains supported.
    if conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'attempts'"
    ).fetchone():
        reject_pending_imports(row[0] for row in conn.execute("SELECT data FROM attempts"))


def fingerprint(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


@contextmanager
def private_destination(target: Path):
    """Own only a newly created directory. Remove partial results on handled failure."""
    target.mkdir(mode=0o700)
    try:
        yield target
    except BaseException:
        shutil.rmtree(target)
        raise


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or unsafe backup entry")
    return path


def copy_verified(source, target, expected):
    with regular(source).open("rb") as inp, target.open("xb") as out:
        if os.name == "posix":
            os.fchmod(out.fileno(), 0o600)
        shutil.copyfileobj(inp, out)
    if fingerprint(target) != expected:
        raise ValueError("Backup integrity mismatch")


def evidence_map(rows):
    files = {}
    for name, record in rows:
        if not BLOB.fullmatch(name) or name in files:
            raise ValueError("Unexpected blob reference")
        data = json.loads(record) if isinstance(record, str) else record
        files[name] = data["sha256"]
    return files


def sqlite_inventory(conn):
    if (
        conn.execute("pragma quick_check").fetchone()[0] != "ok"
        or conn.execute("pragma foreign_key_check").fetchone()
    ):
        raise ValueError("Database integrity mismatch")
    if conn.execute("select 1 from sessions limit 1").fetchone():
        raise ValueError("Refusing active sessions in a backup")
    sqlite_pending_imports(conn)
    return evidence_map(conn.execute("select blob,data from evidence"))


def snapshot(target: Path):
    if db.engine.name != "sqlite" or db.URL != f"sqlite:///{db.DATA}/sentinel.sqlite":
        raise ValueError("Use pg-backup for PostgreSQL or a tool for your custom database")
    regular(db.DATA / "sentinel.sqlite")
    with closing(sqlite3.connect(db.DATA / "sentinel.sqlite")) as src:
        sqlite_pending_imports(src)
        with private_destination(target):
            dest = target / "sentinel.sqlite"
            with closing(sqlite3.connect(dest)) as conn:
                src.backup(conn)
                conn.execute("pragma journal_mode=delete")
                conn.execute("delete from sessions")
                conn.commit()
                conn.execute("vacuum")
                files = sqlite_inventory(conn)
            for name, expected in files.items():
                copy_verified(db.DATA / name, target / name, expected)
            manifest = {"sentinel.sqlite": fingerprint(dest), **files}
            (target / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return len(manifest)


def restore(source: Path, target: Path):
    manifest = json.loads(regular(source / "manifest.json").read_text())
    if "sentinel.sqlite" not in manifest:
        raise ValueError("Missing database")
    with private_destination(target):
        dest = target / "sentinel.sqlite"
        copy_verified(source / dest.name, dest, manifest.pop(dest.name))
        with closing(sqlite3.connect(dest.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            conn.execute("pragma trusted_schema=off")
            if manifest != sqlite_inventory(conn):
                raise ValueError("Evidence inventory mismatch")
        for name, expected in manifest.items():
            copy_verified(source / name, target / name, expected)
    return len(manifest) + 1
