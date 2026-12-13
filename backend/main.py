"""One loopback application, one writer and one investigation workspace."""

import asyncio
import csv
import io
import json
import os
import re
import secrets
import time
from collections import deque
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from swagger_ui_bundle import swagger_ui_path

from . import (
    access,
    analysis,
    assurance,
    auth,
    engine,
    imports,
    intelligence,
    jobs,
    lab,
    pipeline,
    search,
)
from . import db as store
from . import operations as ops
from .db import Asset, Session, Ticket, User, audit, digest

P = "/api/v1"


@asynccontextmanager
async def lifespan(app):
    store.migrate()
    app.state.progress = {}
    app.state.writer = asyncio.Lock()
    app.state.jobs = jobs.Manager(store.engine, store.DATA, app.state.writer)
    with Session(store.engine) as db:
        pipeline.initialize(db)
        imports.recover(db)
        pending = app.state.jobs.recover(db)
        db.commit()
        app.state.jobs.prune_recovered(db)
    app.state.attempts = deque()
    app.state.jobs.start(pending)
    try:
        yield
    finally:
        await app.state.jobs.close()


app = FastAPI(
    title="Cyber Sentinel",
    version="1.1.0",
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver", "[::1]"]
)


def error(status, detail):
    return JSONResponse(
        {"detail": detail, "code": status},
        status_code=status,
        headers={"X-Request-ID": secrets.token_hex(12), "Cache-Control": "no-store"},
    )


@app.middleware("http")
async def perimeter(req, call):
    write = req.method not in ("GET", "HEAD", "OPTIONS")
    if write:
        origin = req.headers.get("origin")
        if (
            origin
            and origin != f"{req.url.scheme}://{req.headers.get('host')}"
            or req.headers.get("sec-fetch-site") == "cross-site"
        ):
            return error(403, "Origin denied")
        length = req.headers.get("content-length", "")
        upload = req.headers.get("content-type", "").startswith("multipart/form-data")
        if (
            not length.isdigit()
            or len(length) > 10
            or int(length) > (11 * 1024**2 if upload else 65536)
            or "transfer-encoding" in req.headers
        ):
            return error(413, "Invalid request length")
        if req.url.path == P + "/login":
            queue = app.state.attempts
            while queue and queue[0] < time.monotonic() - 60:
                queue.popleft()
            if len(queue) >= 30:
                return error(429, "Try again in one minute")
            queue.append(time.monotonic())
        # Cancellation writes only a private signal, never application rows. It must
        # reach the worker while that worker owns the database writer lock.
        cancel = req.method == "POST" and re.fullmatch(
            P + r"/ingest/jobs/[1-9][0-9]*/cancel", req.url.path
        )
        if cancel:
            resp = await call(req)
        else:
            async with app.state.writer:
                resp = await call(req)
    else:
        resp = await call(req)
    resp.headers.update(
        {
            "X-Request-ID": secrets.token_hex(12),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
            + ("; script-src 'self' 'unsafe-inline'" if req.url.path == "/docs" else ""),
        }
    )
    return resp


@app.exception_handler(RequestValidationError)
async def invalid(req, err):
    return error(422, "Check request fields")


@app.exception_handler(ValueError)
async def bad(req, err):
    return error(
        422,
        str(err)[:240]
        if type(err) is ValueError
        and len(err.args) == 1
        and isinstance(err.args[0], str)
        and (
            "literal" not in str(err)
            or str(err).startswith(
                ("Unsupported YARA.", "Use at most 32 literal YARA", "Expected 1–16 literals")
            )
        )
        else "Invalid input",
    )


@app.exception_handler(SQLAlchemyError)
async def database_error(req, err):
    return (
        error(409, "Conflicting record")
        if isinstance(err, IntegrityError)
        else error(503, "Storage unavailable")
    )


async def malformed(req, err):
    return error(422, "Missing or malformed field")


for exc in [KeyError, TypeError, OverflowError, AttributeError, RecursionError]:
    app.add_exception_handler(exc, malformed)

DB = Annotated[Session, Depends(store.session, scope="function")]


def principal(req: Request, db: DB):
    return auth.current(db, req.cookies.get("session"))


Actor = Annotated[User, Depends(principal, scope="function")]
assurance.register(app, P, DB, Actor)


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class Password(BaseModel):
    current: str = Field(max_length=128)
    password: str = Field(min_length=12, max_length=128)


class Page(BaseModel):
    total: int
    items: list[dict]


@app.get("/docs", include_in_schema=False)
def docs():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Cyber Sentinel API",
        swagger_js_url="/swagger/swagger-ui-bundle.js",
        swagger_css_url="/swagger/swagger-ui.css",
        swagger_favicon_url="/sentinel.svg",
        swagger_ui_parameters={"validatorUrl": None},
    )


app.mount("/swagger", StaticFiles(directory=swagger_ui_path), name="swagger")


@app.get(P + "/health")
def health(db: DB):
    return {"status": "ok", "database": db.scalar(select(1)) == 1}


@app.post(P + "/login")
def login(payload: Login, resp: Response, db: DB):
    result = auth.login(db, payload.username, payload.password)
    if not result:
        return error(401, "Invalid credentials")
    key, user = result
    resp.set_cookie(
        "session",
        key,
        max_age=28800,
        httponly=True,
        samesite="strict",
        secure=os.getenv("SECURE_COOKIE") == "1",
    )
    return me(db, user)


@app.get(P + "/me")
def me(db: DB, u: Actor):
    return {**u.view(), "training": search.training(db)}


@app.post(P + "/logout")
def logout(req: Request, resp: Response, db: DB, u: Actor):
    db.execute(delete(Ticket).where(Ticket.key == digest(req.cookies["session"].encode())))
    resp.delete_cookie("session")
    audit(db, u.username, "logout", u.id)
    return {"ok": True}


@app.post(P + "/logout-all")
def logout_all(resp: Response, db: DB, u: Actor):
    """Invalidate every local session for the signed-in account, including this one."""
    db.execute(delete(Ticket).where(Ticket.user_id == u.id))
    resp.delete_cookie("session")
    audit(db, u.username, "logout.all", u.id)
    return {"ok": True}


@app.post(P + "/password")
def password(payload: Password, db: DB, u: Actor):
    if not auth.matches(u, payload.current):
        raise HTTPException(403, "Check current password")
    u.password_hash = auth.password(payload.password)
    db.execute(delete(Ticket).where(Ticket.user_id == u.id))
    audit(db, u.username, "password.changed", u.id)
    return {"ok": True}


@app.get(P + "/statistics")
def statistics(db: DB, u: Actor, hours: int = Query(24, ge=1, le=87600)):
    """Calculate local descriptive statistics only on explicit request."""
    return intelligence.summary(db, search.overview(db, hours, actor=u))


@app.get(P + "/overview")
def overview(db: DB, u: Actor, hours: int = Query(24, ge=1, le=87600)):
    return search.overview(db, hours, actor=u)


@app.post(P + "/lab/seed")
def seed(db: DB, u: Actor):
    auth.authorize(u, "lab", True)
    result = lab.seed(db, u)
    audit(db, u.username, "lab.seed", result["scenarios"])
    return result


@app.post(P + "/ingest")
def ingest(
    file: UploadFile,
    db: DB,
    u: Actor,
    format: str = Query("auto", max_length=24),
    token: UUID | None = None,
    retry_of: int | None = Query(None, ge=1),
):
    auth.authorize(u, "ingest", True)
    return imports.run(
        db, u, file.file.read(10 * 1024**2 + 1), format, token, retry_of, app.state.progress
    )


@app.get(P + "/progress/{token}")
def progress(token: UUID, db: DB, u: Actor):
    auth.authorize(u, "ingest", True)
    return imports.status(db, u, token, app.state.progress, app.state.jobs)


@app.post(P + "/ingest/jobs", status_code=202)
def queue_import(
    file: UploadFile,
    db: DB,
    u: Actor,
    format: str = Query("auto", max_length=24),
    token: UUID | None = None,
    retry_of: int | None = Query(None, ge=1),
):
    """Accept a private bounded input for atomic processing by the local worker."""
    auth.authorize(u, "ingest", True)
    try:
        return app.state.jobs.submit(
            db, u, file.file.read(10 * 1024**2 + 1), format, token, retry_of
        )
    except OSError as exc:
        raise HTTPException(503, "Saved import unavailable. Check local storage") from exc


@app.get(P + "/ingest/jobs")
def import_jobs(db: DB, u: Actor):
    auth.authorize(u, "ingest", True)
    return app.state.jobs.listing(db, u)


@app.get(P + "/ingest/jobs/{key}")
def import_job(key: int, db: DB, u: Actor):
    auth.authorize(u, "ingest", True)
    return app.state.jobs.view(app.state.jobs.owned(db, u, key))


@app.post(P + "/ingest/jobs/{key}/cancel", status_code=202)
def cancel_import(key: int, db: DB, u: Actor):
    auth.authorize(u, "ingest", True)
    try:
        return app.state.jobs.cancel(db, u, key)
    except OSError as exc:
        raise HTTPException(503, "Cancellation was not saved. Check storage and retry") from exc


@app.post(P + "/rescan")
def rescan(db: DB, u: Actor):
    auth.authorize(u, "alerts", True)
    replay = {}
    total = pipeline.correlate(db, replay=replay)
    audit(db, u.username, "rescan", total)
    return {"alerts": total, "replay": replay}


@app.post(P + "/rules/preview")
def preview(b: dict, db: DB, u: Actor):
    auth.authorize(u, "rules", True)
    rule = ops.rule(b)
    if rule["kind"] == "yara":
        hits = analysis.static(b"SENTINEL_TEST", [rule])["matches"]
    else:
        _, content = lab.generate(datetime.now(UTC))
        rows, _ = pipeline.parsers.parse(content, "jsonl")
        hits = engine.detect(
            [{**e, "id": i} for i, e in enumerate(rows, 1)], [], [rule], datetime.now(UTC), []
        )
    return {**rule, "synthetic_matches": len(hits), "examples": hits[:3]}


@app.post(P + "/indicators/import")
def indicators(file: UploadFile, db: DB, u: Actor):
    auth.authorize(u, "indicators", True)
    raw = file.file.read(1048577)
    if len(raw) > 1048576:
        raise ValueError("Indicator file exceeds 1 MiB")
    txt = raw.decode("utf-8-sig")
    rows = (
        json.loads(txt)
        if txt.lstrip().startswith(("[", "{"))
        else list(csv.DictReader(io.StringIO(txt)))
    )
    if isinstance(rows, dict):
        rows = intelligence.stix_observables(rows)
    if not 1 <= len(rows) <= 1000:
        raise ValueError("Use 1–1000 records")
    for r in rows:
        if isinstance(r.get("tags"), str):
            r["tags"] = json.loads(r["tags"]) if r["tags"].startswith("[") else r["tags"].split(",")
        if r.get("expires_at") == "null":
            r["expires_at"] = None
        ops.create(db, u, "indicators", r)
    audit(db, u.username, "indicator.import", len(rows))
    return {"accepted": len(rows)}


@app.post(P + "/files")
@app.post(P + "/network")
@app.post(P + "/evidence")
def upload(
    req: Request,
    file: UploadFile,
    db: DB,
    u: Actor,
    incident_id: int | None = None,
    source: str = Query("", max_length=256),
):
    name = req.url.path.split("/")[-1]
    auth.authorize(u, name, True)
    if name == "evidence" and (not incident_id or not source.strip()):
        raise ValueError("Case and source required")
    obj = ops.upload(
        db,
        u,
        name,
        (file.filename or "copy").replace(chr(92), "/").split("/")[-1],
        file.file.read(analysis.MAX_BYTES + 1),
        incident_id,
        source,
    )
    audit(db, u.username, name + ".add", obj.id)
    return access.present(db, u, obj)


@app.get(P + "/evidence/{key}/manifest")
def manifest(key: int, db: DB, u: Actor):
    receipt = ops.manifest(access.require_evidence(db, u, key))
    return JSONResponse(
        receipt, headers={"Content-Disposition": f'attachment; filename="custody-{key}.json"'}
    )


@app.post(P + "/hunts/{key}/promote")
def promote(key: int, b: dict, db: DB, u: Actor):
    auth.authorize(u, "hunts", True)
    auth.authorize(u, "incidents", True)
    case = ops.promote(db, u, key, b)
    audit(db, u.username, "hunt.promoted", case.id)
    return access.present(db, u, case)


@app.post(P + "/evidence/{key}/verify")
def verify(key: int, db: DB, u: Actor):
    obj = access.require_evidence(db, u, key, write=True)
    result = ops.verify(obj, u.username)
    audit(db, u.username, "verify." + str(result["valid"]), key)
    return access.present(db, u, obj)


@app.post(P + "/evidence/{key}/transfer")
def transfer(key: int, b: dict, db: DB, u: Actor):
    obj = access.require_evidence(db, u, key, write=True)
    owner = ops.require(b, "owner")
    ops.custody(obj, "transfer", u.username, owner=owner, previous=obj.data["owner"])
    obj.data = {**obj.data, "owner": owner}
    audit(db, u.username, "transfer", key)
    return access.present(db, u, obj)


@app.get(P + "/export/{name}")
def export(
    name: str,
    req: Request,
    db: DB,
    u: Actor,
    format: str = "json",
    lang: Literal["en", "ar"] = "en",
    page: int = Query(1, ge=1, le=1_000_001),
    q: str = Query("", max_length=400),
):
    """Read one bounded page. Repeat only against a stable, stopped-write data set."""
    auth.authorize(u, name)
    cap = {"network": 5, "reports": 10}.get(name, 200)
    data = search.search(
        db, name, req.query_params, limit=cap, actor=u, flags=False, export_page=page
    )
    rows = data["items"]
    headers = {"X-Total-Count": str(data["total"]), "X-Page-Size": str(cap), "X-Page": str(page)}
    if name == "indicators" and format == "stix":
        headers["Content-Disposition"] = 'attachment; filename="observables.stix.json"'
        return JSONResponse(intelligence.stix_bundle(rows), headers=headers)
    body, mime = search.render(rows, format, lang=lang)
    headers["Content-Disposition"] = f'attachment; filename="sentinel-{name}.{format}"'
    return Response(body, media_type=mime, headers=headers)


@app.post(P + "/alerts/batch")
def batch(b: dict, db: DB, u: Actor):
    auth.authorize(u, "alerts", True)
    keys = ops.ids(b["ids"])
    for key in keys:
        ops.change(
            db,
            u,
            "alerts",
            search.get(db, "alerts", key, actor=u, write=True),
            {"status": b["status"]},
        )
    audit(db, u.username, "alerts.batch", keys)
    return {"updated": len(keys)}


class CaseAccess(BaseModel, extra="forbid"):
    manager: str | None = Field(max_length=64)
    readers: list[str] = Field(max_length=100)
    editors: list[str] = Field(max_length=100)


@app.patch(P + "/incidents/{key}/access")
def update_case_access(key: int, b: CaseAccess, db: DB, u: Actor):
    """Replace grants atomically. Use exact, enabled workspace usernames."""
    return access.set_access(db, u, key, b)


@app.get(P + "/{name}")
def listing(
    name: str,
    req: Request,
    db: DB,
    u: Actor,
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=200),
    q: str = Query("", max_length=400),
) -> Page:
    auth.authorize(u, name)
    result = search.search(db, name, req.query_params, actor=u)
    if name == "assets":
        result["items"] = [ops.view(db, db.get(Asset, r["id"]), actor=u) for r in result["items"]]
    return Page(**result)


@app.get(P + "/{name}/{key}")
def detail(name: str, key: str, db: DB, u: Actor) -> dict:
    auth.authorize(u, name)
    obj = search.get(db, name, key, actor=u)
    result = ops.detail(db, obj, actor=u)
    if name == "reports":
        result["newer_evidence"] = pipeline.newer_evidence(db, result)
    if name == "indicators":
        value = obj.value
        cols = {
            "ip": ["source_ip", "destination_ip"],
            "hash": ["file_hash"],
            "domain": ["domain"],
            "url": ["url"],
        }[obj.data["type"]]
        result["event_ids"] = list(
            db.scalars(
                select(store.Event.id)
                .where(store.sa.or_(*[store.Event.data[k].as_string() == value for k in cols]))
                .order_by(store.Event.id.desc())
                .limit(100)
            )
        )
    return result


@app.post(P + "/{name}")
def create(name: str, b: dict, db: DB, u: Actor) -> dict:
    auth.authorize(u, name, True)
    row = ops.create(db, u, name, b)
    audit(db, u.username, name + ".create", row.id)
    return ops.view(db, row, actor=u)


@app.patch(P + "/{name}/{key}")
def change(name: str, key: str, b: dict, db: DB, u: Actor) -> dict:
    auth.authorize(u, name, True)
    obj = search.get(db, name, key, actor=u, write=True)
    ops.change(db, u, name, obj, b)
    audit(db, u.username, name + ".update", key)
    return ops.view(db, obj, actor=u)


app.mount("/", StaticFiles(directory=store.ROOT / "frontend" / "dist", html=True, check_dir=False))
