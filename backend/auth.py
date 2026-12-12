import secrets
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException
from sqlalchemy import delete, select

from .db import Ticket, User, audit, digest, now

ADMIN = "Administrator"
RIGHTS = {
    ADMIN: {"*"},
    "SOC Analyst": set(
        [
            "ingest",
            "alerts",
            "incidents",
            "hunts",
            "assets",
            "reports",
            "network",
            "files",
            "reviews",
        ]
    ),
    "Incident Responder": set(["incidents", "alerts", "hunts", "reports", "evidence", "reviews"]),
    "Digital Forensics Analyst": set(["evidence", "files", "network", "reports"]),
    "Threat Intelligence Analyst": set(["indicators", "hunts", "reports"]),
    "Viewer": set(),
}
ph = PasswordHasher()
dummy = ph.hash(secrets.token_urlsafe(32))


def authorize(user, scope, write=False):
    if user.role == ADMIN:
        return
    if scope == "attempts" and user.role != "SOC Analyst":
        raise HTTPException(403, "Import history restricted")
    if scope in ("users", "audit", "imports") or write and scope not in RIGHTS[user.role]:
        raise HTTPException(403, "Insufficient role")
    if scope in ("files", "evidence", "network", "reports") and user.role == "Viewer":
        raise HTTPException(403, "Restricted material")


def password(value):
    if not 12 <= len(value) <= 128:
        raise ValueError("Use 12–128 characters")
    return ph.hash(value)


def matches(u, secret):
    try:
        return ph.verify(u.password_hash if u else dummy, secret) and u and u.enabled
    except VerifyMismatchError:
        return False


def login(db, name, secret):
    user = db.scalar(select(User).where(User.username == name))
    if not matches(user, secret):
        audit(db, "anonymous", "login.failed", "session")
        return None
    key = secrets.token_urlsafe(36)
    db.execute(delete(Ticket).where(Ticket.expires <= now()))
    db.add(
        Ticket(
            key=digest(key.encode()),
            user_id=user.id,
            expires=(datetime.now(UTC) + timedelta(hours=8)).isoformat(),
        )
    )
    audit(db, name, "login", user.id)
    return key, user


def current(db, key):
    u = db.scalar(
        select(User)
        .join(Ticket)
        .where(
            Ticket.key == digest((key or "").encode()),
            Ticket.expires > now(),
            User.enabled.is_(True),
        )
    )
    if not u:
        raise HTTPException(401, "Sign in required")
    return u
