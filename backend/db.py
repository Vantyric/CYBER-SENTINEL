"""Storage is shared by the HTTP service, migrations and offline operator CLI."""

import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy import Column as C
from sqlalchemy import ForeignKey as FK
from sqlalchemy import Integer as I
from sqlalchemy import String as S
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Session

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("SENTINEL_DATA", "data")).resolve()
DATA.mkdir(exist_ok=True, parents=True, mode=0o700)
URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA}/sentinel.sqlite")
engine = sa.create_engine(URL, pool_pre_ping=True, hide_parameters=True)
if engine.name == "sqlite":

    @sa.event.listens_for(engine, "connect")
    def configure(c, _):
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA busy_timeout=15000")
        c.execute("PRAGMA journal_mode=WAL")


def now():
    return datetime.now(UTC).isoformat(timespec="microseconds")


def digest(b):
    return hashlib.sha256(b).hexdigest()


J = sa.JSON().with_variant(JSONB, "postgresql")


class Base(DeclarativeBase):
    pass


class Row:
    id = C(I, primary_key=True)
    created_at = C(S, default=now, nullable=False, index=True)
    data = C(J, default=dict, nullable=False)

    def view(self):
        return {**self.data, "id": self.id, "created_at": self.created_at}


class User(Row, Base):
    __tablename__ = "users"
    username = C(S, unique=True, nullable=False)
    password_hash = C(S, nullable=False)
    role = C(S, nullable=False)
    enabled = C(sa.Boolean, default=True)

    def view(self):
        return {
            **super().view(),
            "username": self.username,
            "role": self.role,
            "enabled": self.enabled,
        }


class Ticket(Base):
    __tablename__ = "sessions"
    key = C(S, primary_key=True)
    user_id = C(FK("users.id"), nullable=False)
    expires = C(S, nullable=False, index=True)


class Audit(Row, Base):
    __tablename__ = "audit"
    signature = C(S, unique=True, nullable=False)


class Asset(Row, Base):
    __tablename__ = "assets"
    host = C(S, unique=True, nullable=False)


class Source(Row, Base):
    __tablename__ = "imports"
    fingerprint = C(S, unique=True, nullable=False)


class Attempt(Row, Base):
    __tablename__ = "attempts"
    token = C(S, nullable=False, unique=True)
    actor_id = C(FK("users.id"), nullable=False)


class Event(Row, Base):
    __tablename__ = "events"
    fingerprint = C(S, unique=True, nullable=False)
    timestamp = C(S, index=True, nullable=False)
    host = C(S, index=True)
    source = C(S, index=True)
    event_type = C(S, index=True)
    severity = C(S, index=True)
    batch = C(FK("imports.id"), nullable=False, index=True)
    __table_args__ = (sa.Index("event_history", "host", "timestamp"),)


class Rule(Row, Base):
    __tablename__ = "rules"
    key = C(S, unique=True, nullable=False)

    def view(self):
        return {**super().view(), "id": self.key}


class Incident(Row, Base):
    __tablename__ = "incidents"


class Alert(Row, Base):
    __tablename__ = "alerts"
    fingerprint = C(S, unique=True, nullable=False)
    incident_id = C(FK("incidents.id"), index=True)

    def view(self):
        return {**super().view(), "incident_id": self.incident_id}


class Link(Base):
    __tablename__ = "alert_events"
    alert_id = C(FK("alerts.id"), primary_key=True)
    event_id = C(FK("events.id"), primary_key=True, index=True)


class CaseEvent(Base):
    __tablename__ = "incident_events"
    incident_id = C(FK("incidents.id"), primary_key=True)
    event_id = C(FK("events.id"), primary_key=True)


class Evidence(Row, Base):
    __tablename__ = "evidence"
    incident_id = C(FK("incidents.id"), nullable=False)
    blob = C(S, unique=True, nullable=False)


class Indicator(Row, Base):
    __tablename__ = "indicators"
    value = C(S, unique=True, nullable=False)


class Hunt(Row, Base):
    __tablename__ = "hunts"


class Report(Row, Base):
    __tablename__ = "reports"


class Capture(Row, Base):
    __tablename__ = "network"


class File(Row, Base):
    __tablename__ = "files"


class Lab(Row, Base):
    __tablename__ = "lab"


class Finding(Row, Base):
    __tablename__ = "reviews"


TABLES = {
    c.__tablename__: c
    for c in (
        User,
        Audit,
        Asset,
        Source,
        Attempt,
        Event,
        Rule,
        Incident,
        Alert,
        Evidence,
        Indicator,
        Hunt,
        Report,
        Capture,
        File,
        Lab,
        Finding,
    )
}


def signed(prev, data):
    return digest(
        (prev + json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(",", ":"))).encode()
    )


def audit(db, actor, action, target):
    prev = db.scalar(sa.select(Audit.signature).order_by(Audit.id.desc()).limit(1)) or ""
    data = dict(actor=actor, action=action, target=str(target), time=now())
    db.add(Audit(data=data, signature=signed(prev, data)))
    db.flush()


def check_audit(db):
    prev = ""
    for row in db.scalars(sa.select(Audit).order_by(Audit.id)):
        if signed(prev, row.data) != row.signature:
            return False
        prev = row.signature
    return True


def migrate():
    from alembic import command
    from alembic.config import Config

    cfg = Config()
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    command.upgrade(cfg, "head")


def session():
    with Session(engine, expire_on_commit=False) as db:
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            for blob in db.info.get("pending", []):
                # A lost COMMIT reply does not prove the row was rolled back.
                # Preserve the vault copy on lookup failure or a committed reference.
                with Session(engine) as check:
                    if (
                        check.scalar(sa.select(Evidence.id).where(Evidence.blob == blob.name))
                        is None
                    ):
                        blob.unlink(missing_ok=True)
            raise
