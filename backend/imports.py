"""Durable attempt metadata. The short-lived live counters never contain input data."""

from time import perf_counter
from uuid import uuid4

from fastapi import HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from . import pipeline
from .db import Attempt, audit, digest


def recover(db):
    for row in db.scalars(select(Attempt).where(Attempt.data["status"].as_string() == "running")):
        if row.data.get("background"):
            continue
        row.data = {
            **row.data,
            "status": "failed",
            "error": "Interrupted before commit. Re-submit the same file.",
        }
        audit(db, "service", "ingest.interrupted", row.id)


def status(db, u, token, active, manager):
    key = str(token)
    row = db.scalar(select(Attempt).where(Attempt.token == key, Attempt.actor_id == u.id))
    if not row:
        raise HTTPException(404, "Progress unavailable")
    if row.data.get("background"):
        job = manager.view(row)
        return {k: job[k] for k in ("attempt_id", "stage", "percent", "processed", "total")}
    if row.data["status"] == "running":
        return active.get(key, dict(stage="queued", percent=0, processed=0, total=0))
    total = sum(row.data.get(k, 0) for k in ("accepted", "rejected", "duplicates"))
    return dict(
        stage="failed" if row.data["status"] == "failed" else "completed",
        percent=100,
        processed=total,
        total=total,
        attempt_id=row.id,
    )


def run(db, u, content, fmt, token, retry_of, active):
    start = perf_counter()
    key = str(token or uuid4())
    sha = digest(content)
    if retry_of:
        prior = db.get(Attempt, retry_of)
        if not prior or prior.actor_id != u.id:
            raise HTTPException(404, "Original attempt unavailable")
        if prior.data["sha256"] != sha or prior.data["status"] not in (
            "failed",
            "partial",
            "cancelled",
        ):
            raise HTTPException(
                409, "Retry requires identical bytes and a failed or partial attempt"
            )
    actor = u.username
    record = Attempt(
        token=key,
        actor_id=u.id,
        data=dict(
            actor=actor,
            status="running",
            format=fmt,
            size=len(content),
            sha256=sha,
            retry_of=retry_of,
        ),
    )
    db.add(record)
    db.flush()
    attempt_id = record.id
    db.commit()

    def progress(stage, percent, processed=0, total=0):
        active[key] = dict(stage=stage, percent=percent, processed=processed, total=total)

    def elapsed():
        return round((perf_counter() - start) * 1000, 2)

    try:
        result = pipeline.ingest(db, content, fmt, progress=progress)
        state = "completed"
        if result["rejected"]:
            state = "partial" if result["accepted"] + result["duplicates"] else "failed"
        result.update(attempt_id=attempt_id, status=state, elapsed_ms=elapsed())
        if state == "failed":
            result["error"] = "No valid records. Check format and retry."
        record.data = {**record.data, **result}
        audit(db, actor, "ingest." + state, attempt_id)
        db.commit()
        return result
    except (ValueError, SQLAlchemyError, OverflowError, OSError) as exc:
        db.rollback()
        code = 422 if isinstance(exc, (ValueError, OverflowError)) else 503
        detail = (
            "Import rejected. Check file integrity, format and limits."
            if code == 422
            else "Storage unavailable. Check import history before retry."
        )
        record = db.get(Attempt, attempt_id)
        if not record or record.data.get("status") != "running":
            raise
        record.data = {**record.data, "status": "failed", "error": detail, "elapsed_ms": elapsed()}
        audit(db, actor, "ingest.failed", attempt_id)
        db.commit()
        return JSONResponse(dict(detail=detail, attempt_id=attempt_id, code=code), status_code=code)
    finally:
        active.pop(key, None)
