"""Bounded local import jobs. A saved input is replayed atomically after interruption."""

import asyncio
import json
import logging
import os
import stat
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from . import auth, parsers, pipeline
from .db import Attempt, User, audit, digest, now

PENDING = ("queued", "running", "cancelling")
TERMINAL = ("completed", "partial", "failed", "cancelled")
MAX_PENDING = 8
MAX_RESTARTS = 3
log = logging.getLogger(__name__)


class Cancelled(Exception):
    pass


class Interrupted(Exception):
    pass


@dataclass
class Control:
    guard: threading.RLock = field(default_factory=threading.RLock)
    cancel: threading.Event = field(default_factory=threading.Event)
    progress: dict = field(default_factory=dict)
    finished: bool = False


class Manager:
    def __init__(self, engine, data: Path, writer):
        self.engine = engine
        self.root = data / "pending-imports"
        self.root.mkdir(mode=0o700, exist_ok=True)
        if self.root.is_symlink() or not self.root.is_dir():
            raise ValueError("Unsafe import queue directory")
        self.root.chmod(0o700)
        self.writer = writer
        self.loop = asyncio.get_running_loop()
        self.queue = asyncio.Queue()
        self.controls = {}
        self.stopping = threading.Event()
        self.task = None

    def path(self, token, suffix):
        return self.root / (str(UUID(str(token))) + "." + suffix)

    def sync_directory(self):
        if os.name == "posix":
            fd = os.open(self.root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(fd)
            finally:
                os.close(fd)

    def write(self, token, suffix, content):
        """Atomic private writes; the public API never accepts a filesystem path."""
        target = self.path(token, suffix)
        temporary = self.root / (str(uuid4()) + ".tmp")
        try:
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
            self.sync_directory()
        finally:
            temporary.unlink(missing_ok=True)

    def read(self, token, suffix, maximum):
        path = self.path(token, suffix)
        if path.is_symlink():
            raise ValueError("Unsafe saved import")
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("Unsafe saved import")
            raw = stream.read(maximum + 1)
        if len(raw) > maximum:
            raise ValueError("Saved import exceeds its limit")
        return raw

    def cleanup(self, token):
        for suffix in ("input", "state", "cancel"):
            self.path(token, suffix).unlink(missing_ok=True)
        self.sync_directory()

    def checkpoint(self, token, state):
        fields = ("stage", "percent", "processed", "total")
        self.write(token, "state", json.dumps({k: state[k] for k in fields}).encode())

    def saved_progress(self, token):
        try:
            data = json.loads(self.read(token, "state", 2048))
            if data["stage"] not in (
                "queued",
                "parsing",
                "normalizing",
                "storing",
                "detecting",
            ) or any(
                type(data[k]) is not int or data[k] < 0 for k in ("percent", "processed", "total")
            ):
                return {}
            return {k: data[k] for k in ("stage", "percent", "processed", "total")}
        except (OSError, ValueError, KeyError, TypeError):
            return {}

    @staticmethod
    def owned(db, user, key):
        row = db.get(Attempt, key)
        if not row or row.actor_id != user.id or not row.data.get("background"):
            raise HTTPException(404, "Import job unavailable")
        return row

    def view(self, row):
        data = {**row.view(), "attempt_id": row.id}
        state = data["status"]
        data.update(stage=state, percent=100 if state in TERMINAL else 0, processed=0, total=0)
        if state in PENDING:
            control = self.controls.get(row.id)
            if control:
                with control.guard:
                    data.update(control.progress)
                    if control.cancel.is_set():
                        data.update(status="cancelling", stage="cancelling", cancel_requested=True)
            else:
                data.update(self.saved_progress(row.token))
        else:
            total = sum(data.get(k, 0) for k in ("accepted", "rejected", "duplicates"))
            data.update(processed=total, total=total)
        return data

    def listing(self, db, user):
        conditions = (
            Attempt.actor_id == user.id,
            Attempt.data["background"].as_boolean().is_(True),
        )
        rows = db.scalars(select(Attempt).where(*conditions).order_by(Attempt.id.desc()).limit(25))
        total = db.scalar(select(func.count()).select_from(Attempt).where(*conditions))
        return {"items": [self.view(r) for r in rows], "total": total}

    def submit(self, db, user, content, fmt, token=None, retry_of=None):
        if self.stopping.is_set():
            raise HTTPException(503, "Import service is stopping")
        if not 0 < len(content) <= parsers.MAX_FILE or fmt not in parsers.FORMATS:
            raise ValueError("Choose a supported format and a nonempty file up to 10 MiB")
        sha = digest(content)
        if retry_of:
            prior = db.get(Attempt, retry_of)
            if not prior or prior.actor_id != user.id:
                raise HTTPException(404, "Original attempt unavailable")
            if prior.data["sha256"] != sha or prior.data["status"] not in (
                "failed",
                "partial",
                "cancelled",
            ):
                raise HTTPException(
                    409, "Retry requires identical bytes and a failed, partial or cancelled attempt"
                )
        key = str(token or uuid4())
        if db.scalar(select(Attempt.id).where(Attempt.token == key)):
            raise HTTPException(409, "Import token already used")
        if any(self.path(key, suffix).exists() for suffix in ("input", "state", "cancel")):
            raise HTTPException(409, "Saved import token already used")
        pending = db.scalar(
            select(func.count())
            .select_from(Attempt)
            .where(
                Attempt.data["background"].as_boolean().is_(True),
                Attempt.data["status"].as_string().in_(PENDING),
            )
        )
        if pending >= MAX_PENDING:
            raise HTTPException(429, "Import queue full. Finish or cancel a pending job")
        entries = list(self.root.iterdir())
        size = sum(p.lstat().st_size for p in entries)
        inputs = sum(p.suffix == ".input" for p in entries)
        if inputs >= MAX_PENDING or size + len(content) > MAX_PENDING * (parsers.MAX_FILE + 4096):
            raise HTTPException(429, "Saved import quota reached")
        row = Attempt(
            token=key,
            actor_id=user.id,
            data=dict(
                actor=user.username,
                background=True,
                status="queued",
                format=fmt,
                size=len(content),
                sha256=sha,
                retry_of=retry_of,
                restarts=0,
            ),
        )
        try:
            self.write(key, "input", content)
            self.checkpoint(key, dict(stage="queued", percent=0, processed=0, total=0))
            db.add(row)
            db.flush()
            audit(db, user.username, "ingest.queued", row.id)
            db.commit()
        except Exception:
            db.rollback()
            # COMMIT can succeed on the server before a connection failure is
            # reported here. Preserve its saved input unless absence is verified.
            persisted = db.scalar(select(Attempt).where(Attempt.token == key))
            if not persisted:
                self.cleanup(key)
                raise
            row = persisted
        self.controls[row.id] = Control()
        self.loop.call_soon_threadsafe(self.queue.put_nowait, row.id)
        return self.view(row)

    def cancel(self, db, user, key):
        row = self.owned(db, user, key)
        control = self.controls.get(row.id)
        if row.data["status"] not in PENDING or control is None:
            raise HTTPException(409, "Import already finished. Refresh its result")
        with control.guard:
            if control.finished:
                raise HTTPException(409, "Import already finished. Refresh its result")
            self.write(row.token, "cancel", b"cancel\n")
            control.cancel.set()
        return self.view(row)

    def recover(self, db):
        """Only saved, bounded inputs can be replayed. Completed results are never replayed."""
        pending = []
        query = (
            select(Attempt)
            .where(
                Attempt.data["background"].as_boolean().is_(True),
                Attempt.data["status"].as_string().in_(PENDING),
            )
            .order_by(Attempt.id)
        )
        for row in db.scalars(query):
            try:
                if self.path(row.token, "cancel").exists():
                    row.data = {**row.data, "status": "cancelled", "finished_at": now()}
                    audit(db, "service", "ingest.cancelled", row.id)
                    continue
                raw = self.read(row.token, "input", parsers.MAX_FILE)
                if not raw or digest(raw) != row.data["sha256"]:
                    raise ValueError("Saved input changed")
                restarts = row.data.get("restarts", 0) + int(
                    row.data["status"] == "running" or row.data.get("interrupted", False)
                )
                if restarts > MAX_RESTARTS or len(pending) >= MAX_PENDING:
                    raise ValueError("Restart limit reached")
                row.data = {
                    **row.data,
                    "status": "queued",
                    "restarts": restarts,
                    "interrupted": False,
                }
                self.controls[row.id] = Control()
                self.checkpoint(row.token, dict(stage="queued", percent=0, processed=0, total=0))
                pending.append(row.id)
                audit(db, "service", "ingest.requeued", row.id)
            except (OSError, ValueError, KeyError, TypeError):
                row.data = {
                    **row.data,
                    "status": "failed",
                    "finished_at": now(),
                    "error": "Saved input unavailable, changed or restart limit reached. Re-submit the original file.",
                }
                audit(db, "service", "ingest.failed", row.id)
        return pending

    def prune_recovered(self, db):
        """Only discard terminal and orphaned inputs after the recovery commit."""
        removed = False
        disposable = {}
        for path in self.root.iterdir():
            if path.suffix not in (".input", ".state", ".cancel", ".tmp"):
                continue
            try:
                token = str(UUID(path.stem))
            except ValueError:
                continue
            if path.suffix != ".tmp":
                if token not in disposable:
                    row = db.scalar(select(Attempt).where(Attempt.token == token))
                    disposable[token] = row is None or (
                        isinstance(row.data, dict)
                        and row.data.get("background") is True
                        and row.data.get("status") in TERMINAL
                    )
                if not disposable[token]:
                    continue
            path.unlink(missing_ok=True)
            removed = True
        if removed:
            self.sync_directory()

    def start(self, pending):
        for key in pending:
            self.queue.put_nowait(key)
        self.task = asyncio.create_task(self.run())

    async def close(self):
        self.stopping.set()
        self.queue.put_nowait(None)
        # Cancelling to_thread would leave its thread writing after the lock was released.
        if self.task:
            await self.task

    async def run(self):
        while True:
            key = await self.queue.get()
            if key is None or self.stopping.is_set():
                return
            async with self.writer:
                try:
                    await asyncio.to_thread(self.execute, key)
                except Exception:
                    # A database outage must not terminate the queue consumer. Preserve
                    # the saved input whenever its durable result cannot be established.
                    log.error("Import worker could not persist its outcome for attempt %s", key)
                    await asyncio.to_thread(self.failed_execution, key)

    def failed_execution(self, key):
        try:
            with Session(self.engine) as db:
                row = db.get(Attempt, key)
                if not row:
                    return
                if row.data["status"] not in TERMINAL:
                    row.data = {
                        **row.data,
                        "status": "failed",
                        "finished_at": now(),
                        "error": "Import worker was interrupted. Re-submit the original file.",
                    }
                    audit(db, "service", "ingest.failed", key)
                    db.commit()
                self.cleanup(row.token)
        except Exception:
            log.error("Saved import retained for recovery at startup: attempt %s", key)
        finally:
            self.controls.pop(key, None)

    def execute(self, key):
        control = self.controls[key]
        started = time.perf_counter()
        saved_at = 0.0
        previous_stage = None
        token = None
        terminal_committed = False

        def check():
            if control.cancel.is_set():
                raise Cancelled
            if self.stopping.is_set():
                raise Interrupted

        def progress(stage, percent, processed=0, total=0):
            nonlocal saved_at, previous_stage
            check()
            state = dict(stage=stage, percent=min(99, percent), processed=processed, total=total)
            with control.guard:
                control.progress = state
            current = time.monotonic()
            if stage != previous_stage or current - saved_at >= 0.25:
                self.checkpoint(token, state)
                saved_at, previous_stage = current, stage

        with Session(self.engine, expire_on_commit=False) as db:
            row = db.get(Attempt, key)
            if not row or row.data["status"] not in PENDING:
                return
            token = row.token
            try:
                check()
                user = db.get(User, row.actor_id)
                if not user or not user.enabled:
                    raise HTTPException(403, "Import owner unavailable")
                auth.authorize(user, "ingest", True)
                raw = self.read(token, "input", parsers.MAX_FILE)
                if not raw or digest(raw) != row.data["sha256"]:
                    raise ValueError("Saved input changed")
                row.data = {**row.data, "status": "running", "started_at": now()}
                db.commit()
                result = pipeline.ingest(db, raw, row.data["format"], progress=progress)
                state = "completed"
                if result["rejected"]:
                    state = "partial" if result["accepted"] + result["duplicates"] else "failed"
                if state == "failed":
                    result["error"] = "No valid records. Check format and retry."
                with control.guard:
                    check()
                    row.data = {
                        **row.data,
                        **result,
                        "status": state,
                        "finished_at": now(),
                        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                    }
                    audit(db, row.data["actor"], "ingest." + state, key)
                    db.commit()
                    terminal_committed = True
                    control.finished = True
            except Exception as exc:
                db.rollback()
                row = db.get(Attempt, key)
                if not row:
                    return
                # A server can commit before a connection failure reaches its client.
                # A freshly read final result is authoritative in that case.
                if row.data["status"] in TERMINAL:
                    terminal_committed = True
                    with control.guard:
                        control.finished = True
                    return
                with control.guard:
                    state = (
                        "cancelled"
                        if isinstance(exc, Cancelled) or control.cancel.is_set()
                        else "failed"
                    )
                    if isinstance(exc, Interrupted) and state != "cancelled":
                        row.data = {**row.data, "status": "queued", "interrupted": True}
                        audit(db, "service", "ingest.interrupted", key)
                    else:
                        detail = (
                            "Import cancelled. No records from this job were committed."
                            if state == "cancelled"
                            else "Import failed. Check the saved file, format, permissions and storage, then retry."
                        )
                        row.data = {
                            **row.data,
                            "status": state,
                            "error": detail,
                            "finished_at": now(),
                            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                        }
                        audit(db, "service", "ingest." + state, key)
                    db.commit()
                    terminal_committed = row.data["status"] in TERMINAL
                    control.finished = True
                if not isinstance(
                    exc,
                    (Cancelled, Interrupted, ValueError, OSError, SQLAlchemyError, HTTPException),
                ):
                    log.error("Unexpected import worker failure for attempt %s", key)
            finally:
                with control.guard:
                    control.finished = True
                if terminal_committed:
                    try:
                        self.cleanup(token)
                    except OSError:
                        log.warning("Saved input cleanup pending for attempt %s", key)
                self.controls.pop(key, None)
