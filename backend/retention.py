"""A bounded, manual policy over derived analysis rows. The evidence vault is never pruned."""

import json
import os
import re
import secrets
import shutil
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import func, select

from . import auth, backup, db, jobs, parsers, pg_backup

RESOURCES = {"files": db.File, "network": db.Capture}
MAX_REVIEW = 100


def admin(user):
    if user.role != auth.ADMIN or not user.enabled:
        raise HTTPException(403, "Administrator required")


def days(scope=None):
    value = int(
        os.getenv(
            f"SENTINEL_RETENTION_{scope.upper()}_DAYS", os.getenv("SENTINEL_RETENTION_DAYS", "90")
        )
        if scope
        else os.getenv("SENTINEL_RETENTION_DAYS", "90")
    )
    if not 1 <= value <= 36500:
        raise ValueError("Retention days must be between 1 and 36500")
    return value


def usage():
    sizes = {"vault": 0, "queue": 0, "backups": 0, "database": 0, "other": 0}
    for root, dirs, files in os.walk(db.DATA, followlinks=False):
        for name in files:
            path = Path(root) / name
            if path.is_symlink():
                continue
            prefix = path.relative_to(db.DATA).parts[0]
            kind = (
                "vault"
                if backup.BLOB.fullmatch(prefix)
                else "queue"
                if prefix == "pending-imports"
                else "backups"
                if prefix == "retention-backups"
                else "database"
                if prefix.startswith("sentinel.sqlite")
                else "other"
            )
            try:
                sizes[kind] += path.stat().st_size
            except FileNotFoundError:
                continue  # Progress checkpoints can rotate during a storage read.
    return {
        **sizes,
        "free": shutil.disk_usage(db.DATA).free,
        "queue_limit": jobs.MAX_PENDING * (parsers.MAX_FILE + 4096),
        "input_limit": parsers.MAX_FILE,
        "queue_slots": jobs.MAX_PENDING,
    }


def protected(session):
    linked = {}
    for case, record in session.execute(select(db.Evidence.incident_id, db.Evidence.data)):
        linked.setdefault(record["sha256"], set()).add(case)
    reports = {}
    for key, record in session.execute(select(db.Report.id, db.Report.data)):
        if record.get("resource") not in RESOURCES:
            continue
        scope = record["resource"]
        if record.get("target_id"):
            reports.setdefault(f"{scope}/{record['target_id']}", set()).add(key)
        for ref in record.get("references", []):
            reports.setdefault(ref, set()).add(key)
        if not record.get("target_id"):
            for item in record.get("data", {}).get("items", []):
                reports.setdefault(f"{scope}/{item['id']}", set()).add(key)
            if not record.get("references") and not record.get("data", {}).get("items"):
                reports.setdefault(scope, set()).add(key)
    return linked, reports


def review(session, scope, offset, age):
    model = RESOURCES[scope]
    linked, reports = protected(session)
    cutoff = datetime.now(UTC) - timedelta(days=age)
    rows = []
    for row in session.scalars(select(model).order_by(model.id).offset(offset).limit(MAX_REVIEW)):
        data = row.data
        digest = data.get("sha256", "")
        cases = sorted(linked.get(digest, ()))
        refs = sorted(reports.get(f"{scope}/{row.id}", set()) | reports.get(scope, set()))
        hold = data.get("retention_hold", False) is not False
        reasons = []
        if not re.fullmatch("[0-9a-f]{64}", digest):
            reasons.append("unknown")
        if datetime.fromisoformat(row.created_at) > cutoff:
            reasons.append("recent")
        if hold:
            reasons.append("held")
        if cases:
            reasons.append("evidence")
        if refs:
            reasons.append("report")
        rows.append(
            dict(
                id=row.id,
                name=data.get("name", ""),
                created=row.created_at,
                digest=digest,
                revision=db.signed("", row.view()),
                bytes=len(json.dumps(data, ensure_ascii=False).encode()),
                hold=hold,
                cases=cases,
                reports=refs,
                reasons=reasons or ["expired"],
                eligible=not reasons,
            )
        )
    return rows


def hold(session, user, scope, key, revision, enabled):
    admin(user)
    row = session.get(RESOURCES[scope], key)
    if not row or db.signed("", row.view()) != revision:
        raise HTTPException(409, "Refresh the retention preview")
    row.data = {**row.data, "retention_hold": enabled}
    db.audit(
        session,
        user.username,
        "retention.hold" if enabled else "retention.release",
        f"{scope}/{key} {revision}",
    )
    return {"hold": enabled}


def idle(session):
    try:
        backup.reject_pending_imports(session.scalars(select(db.Attempt.data)))
    except ValueError:
        return False
    return True


def preview(session, user, cache, scope, offset):
    admin(user)
    age = days(scope)
    rows = review(session, scope, offset, age)
    token = secrets.token_hex(24)
    cache[user.id] = (token, time.monotonic() + 600, scope, offset, age, db.signed("", rows))
    return {
        "items": rows,
        "scope": scope,
        "offset": offset,
        "days": age,
        "preview": token,
        "total": session.scalar(select(func.count()).select_from(RESOURCES[scope])),
        "idle": idle(session),
        "storage": usage(),
        "automatic": False,
    }


def safeguard():
    root = db.DATA / "retention-backups"
    if root.is_symlink():
        raise ValueError("Unsafe backup directory")
    root.mkdir(mode=0o700, exist_ok=True)
    target = root / secrets.token_hex(16)
    if db.engine.name == "sqlite":
        backup.snapshot(target)
    else:
        pg_backup.snapshot(target)
    # Finish writing the recovery point before starting the mutation.
    for path in target.iterdir():
        with backup.regular(path).open("rb") as stream:
            os.fsync(stream.fileno())
    if os.name == "posix":
        for directory in (target, root, db.DATA):
            fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    return target.name, backup.fingerprint(target / "manifest.json")


def execute(session, user, cache, token, selection):
    admin(user)
    entry = cache.get(user.id)
    if not entry or not secrets.compare_digest(entry[0], token):
        raise HTTPException(409, "Refresh the retention preview")
    _, expiry, scope, offset, age, binding = cache.pop(user.id)
    if (
        time.monotonic() > expiry
        or age != days(scope)
        or not idle(session)
        or not db.check_audit(session)
    ):
        raise HTTPException(409, "Retention blocked")
    rows = review(session, scope, offset, age)
    chosen = {
        row["id"]: row["revision"] for row in rows if row["eligible"] and row["id"] in selection
    }
    if db.signed("", rows) != binding or not chosen or len(chosen) != len(selection):
        raise HTTPException(409, "Refresh the retention preview")
    try:
        backup_id, checksum = safeguard()
    except Exception as exc:
        raise HTTPException(503, "Recovery snapshot failed") from exc
    for key, revision in chosen.items():
        row = session.get(RESOURCES[scope], key)
        if db.signed("", row.view()) != revision:
            raise HTTPException(409, "Refresh the retention preview")
        session.delete(row)
        db.audit(
            session,
            user.username,
            "retention.remove",
            f"{scope}/{key} {revision} backup {backup_id} {checksum}",
        )
    return {"removed": len(chosen), "backup": backup_id, "manifest_sha256": checksum}
