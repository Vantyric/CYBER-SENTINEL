"""Offline-compatible Ed25519 checks. No server, key generation, or database imports."""

import hashlib
import json
import re
from pathlib import Path

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.verify_evidence import verify

SCHEMA = "sentinel-ed25519-1"
MAX_PACKET = 4 * 1024**2


def canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("ascii")


def unique(items):
    obj = dict(items)
    if len(items) != len(obj):
        raise ValueError("Duplicate keys")
    return obj


def parse(raw):
    if len(raw) > MAX_PACKET:
        raise ValueError("Packet exceeds 4 MiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def key_id(key):
    if not isinstance(key, Ed25519PublicKey):
        raise ValueError("Expected Ed25519")
    return hashlib.sha256(key.public_bytes_raw()).hexdigest()


def message(receipt, kid):
    return canonical({"schema": SCHEMA, "receipt": receipt, "key_id": kid})


def trusted(paths, kid):
    for path in paths:
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 4096:
                continue
            public = ser.load_pem_public_key(path.read_bytes())
            if key_id(public) == kid:
                return public
        except (ValueError, OSError, UnsupportedAlgorithm):
            continue
    return None


def inspect(packet, original: Path, trust=(), latest=None, *, revoked=()):
    """Check content and chain even for unsigned receipts. Only explicit keys establish trust."""
    try:
        if not isinstance(packet, dict):
            raise ValueError
        unsigned = packet.get("schema") == "sentinel-custody-1"
        if not unsigned and (
            set(packet) != {"schema", "receipt", "key_id", "signature"}
            or packet["schema"] != SCHEMA
        ):
            raise ValueError
        receipt = packet if unsigned else packet["receipt"]
        if not original.is_file() or original.is_symlink():
            raise ValueError
        verify(receipt, original)
        if latest is not None and receipt["checksum_sha256"] != latest:
            return {"status": "failed", "reason": "checkpoint_mismatch"}
        if unsigned:
            return {"status": "unsigned"}
        kid = packet["key_id"]
        sig = packet["signature"]
        if not re.fullmatch("[0-9a-f]{64}", kid) or not re.fullmatch("[0-9a-f]{128}", sig):
            raise ValueError
        if kid in revoked:
            return {"status": "untrusted", "reason": "revoked", "key_id": kid}
        public = trusted(trust, kid)
        if public is None:
            return {"status": "untrusted", "key_id": kid}
        public.verify(bytes.fromhex(sig), message(receipt, kid))
        return {"status": "valid", "key_id": kid, "checkpoint": receipt["checksum_sha256"]}
    except (
        InvalidSignature,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        OSError,
        RecursionError,
        OverflowError,
    ):
        return {"status": "failed", "reason": "invalid_material"}
