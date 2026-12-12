"""Offline, non-overwriting snapshots of a local SQLite workspace."""

import hashlib
import json
import os
import re
import shutil
import sqlite3
from pathlib import Path

from . import db


def fingerprint(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def snapshot(target: Path):
    if db.engine.name != "sqlite" or db.URL != f"sqlite:///{db.DATA}/sentinel.sqlite":
        raise ValueError("Use pg_dump or the backup tool for your custom database")
    if not (db.DATA / "sentinel.sqlite").is_file():
        raise ValueError("No workspace")
    target.mkdir(mode=0o700)
    conn = sqlite3.connect(db.DATA / "sentinel.sqlite")
    dest = sqlite3.connect(target / "sentinel.sqlite")
    try:
        conn.backup(dest)
        # Checkpoint the copied WAL before computing the immutable file digest.
        dest.execute("pragma journal_mode=delete")
        dest.execute("delete from sessions")
        dest.commit()
        dest.execute("vacuum")
        manifest = {"sentinel.sqlite": fingerprint(target / "sentinel.sqlite")}
        for (name,) in dest.execute("select blob from evidence"):
            if not re.fullmatch("[a-f0-9]{48}", name) or (db.DATA / name).is_symlink():
                raise ValueError("Unexpected blob")
            shutil.copyfile(db.DATA / name, target / name)
            manifest[name] = fingerprint(target / name)
        (target / "manifest.json").write_text(json.dumps(manifest, indent=2))
    finally:
        conn.close()
        dest.close()
    return len(manifest)


def restore(source: Path, target: Path):
    manifest = json.loads((source / "manifest.json").read_text())
    if "sentinel.sqlite" not in manifest:
        raise ValueError("Missing database")
    for name, expected in manifest.items():
        if name != "sentinel.sqlite" and not re.fullmatch("[a-f0-9]{48}", name):
            raise ValueError("Invalid backup entry")
        if (source / name).is_symlink() or fingerprint(source / name) != expected:
            raise ValueError("Backup integrity mismatch")
    target.mkdir(mode=0o700)
    for name in manifest:
        shutil.copyfile(source / name, target / name)
        os.chmod(target / name, 0o600)
    return len(manifest)
