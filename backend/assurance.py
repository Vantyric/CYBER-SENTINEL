"""Case-checked signed receipt intake and scoped administrator retention routes."""

import os
import re
from pathlib import Path
from typing import Literal

from fastapi import HTTPException, Query, UploadFile
from pydantic import BaseModel, ConfigDict, Field, PositiveInt

from . import access, auth, backup, db, operations, retention, seal

Scope = Literal["files", "network"]


class Hold(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: str = Field(pattern="^[0-9a-f]{64}$")
    enabled: bool


class Removal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    preview: str = Field(pattern="^[0-9a-f]{48}$")
    ids: list[PositiveInt] = Field(min_length=1, max_length=retention.MAX_REVIEW)
    confirm: Literal["REMOVE"]


def examine(obj, packet=None):
    receipt = operations.manifest(obj)
    if packet is None:
        proof = obj.data.get("ed25519")
        if proof is None:
            return {"status": "unsigned"}
        packet = {**proof, "receipt": receipt}
    if not backup.BLOB.fullmatch(obj.blob):
        return {"status": "failed", "reason": "invalid_material"}
    trust = os.getenv("SENTINEL_TRUST_DIR")
    paths = Path(trust).glob("*.pem") if trust and not Path(trust).is_symlink() else ()
    raw = os.getenv("SENTINEL_REVOKED_KEYS", "")
    revoked = [key.strip() for key in raw.split(",")] if raw else []
    if any(not re.fullmatch("[a-f0-9]{64}", key) for key in revoked):
        return {"status": "failed", "reason": "invalid_revocation_list"}
    return seal.inspect(
        packet, db.DATA / obj.blob, paths, receipt["checksum_sha256"], revoked=revoked
    )


def register(app, prefix, Database, Actor):
    cache = {}

    @app.get(prefix + "/evidence/{key}/signature")
    def signature(key: int, session: Database, user: Actor):
        auth.authorize(user, "evidence")
        obj = access.require_evidence(session, user, key)
        result = examine(obj)
        try:
            auth.authorize(user, "evidence", True)
            access.require_evidence(session, user, key, write=True)
        except HTTPException:
            return {**result, "can_attach": False}
        return {**result, "can_attach": True}

    @app.post(prefix + "/evidence/{key}/signature")
    def attach(key: int, file: UploadFile, session: Database, user: Actor):
        auth.authorize(user, "evidence", True)
        obj = access.require_evidence(session, user, key, write=True)
        try:
            packet = seal.parse(file.file.read(seal.MAX_PACKET + 1))
            if not isinstance(packet, dict):
                raise ValueError("Expected a packet")
        except (ValueError, RecursionError):
            return {"status": "failed", "reason": "invalid_packet"}
        result = examine(obj, packet)
        if result["status"] == "valid":
            obj.data = {**obj.data, "ed25519": {k: v for k, v in packet.items() if k != "receipt"}}
            db.audit(
                session,
                user.username,
                "evidence.signature",
                f"{key} {result['key_id']} {result['checkpoint']}",
            )
        return result

    @app.post(prefix + "/retention/preview")
    def preview(
        session: Database,
        user: Actor,
        scope: Scope = "files",
        offset: int = Query(0, ge=0, le=2**31 - 1),
    ):
        return retention.preview(session, user, cache, scope, offset)

    @app.post(prefix + "/retention/{scope}/{key}/hold")
    def hold(scope: Scope, key: int, b: Hold, session: Database, user: Actor):
        return retention.hold(session, user, scope, key, b.revision, b.enabled)

    @app.post(prefix + "/retention/execute")
    def execute(b: Removal, session: Database, user: Actor):
        return retention.execute(session, user, cache, b.preview, b.ids)
