"""Standalone Python 3 verifier. Use a separately trusted anchor to detect replacement."""

import argparse
import hashlib
import hmac
import json
from pathlib import Path


def hashed(prev, record):
    s = json.dumps(record, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256((prev + s).encode()).hexdigest()


def verify(receipt, original=None, anchor=None):
    data = dict(receipt)
    checksum = data.pop("checksum_sha256")
    if data.get("schema") != "sentinel-custody-1" or not hmac.compare_digest(
        hashed("", data), checksum
    ):
        raise ValueError("Manifest digest mismatch")
    if anchor and not hmac.compare_digest(anchor.lower(), checksum):
        raise ValueError("Anchor mismatch")
    previous = ""
    chain = data["custody"]
    if not chain or chain[0]["action"] != "receive":
        raise ValueError("Missing receipt")
    owner = chain[0]["actor"]
    for index, entry in enumerate(chain):
        record = dict(entry)
        signature = record.pop("signature")
        previous = hashed(previous, record)
        if not hmac.compare_digest(previous, signature):
            raise ValueError("Entry checksum mismatch")
        if any(data[k] != record[k] for k in ("incident_id", "evidence_id", "sha256")):
            raise ValueError("Cross-case entry")
        if index == 0:
            if record.get("source") != data["source"]:
                raise ValueError("Source mismatch")
        elif record["action"] == "transfer":
            if record["previous"] != owner:
                raise ValueError("Custodian mismatch")
            owner = record["owner"]
        elif record["action"] != "verify" or type(record["valid"]) is not bool:
            raise ValueError("Invalid action")
    if previous != data["chain_head"] or owner != data["owner"]:
        raise ValueError("Chain end mismatch")
    if original:
        size = 0
        hashes = [hashlib.sha256(), hashlib.sha512()]
        with original.open("rb") as f:
            while block := f.read(1024 * 1024):
                size += len(block)
                for h in hashes:
                    h.update(block)
        if size != data["size"] or any(h.hexdigest() != data[h.name] for h in hashes):
            raise ValueError("File mismatch")
    return {
        "chain_valid": True,
        "entries": len(chain),
        "file_checked": bool(original),
        "anchor_checked": bool(anchor),
        "last_recorded_verification": next(
            (e["valid"] for e in reversed(chain) if e["action"] == "verify"), None
        ),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("original", nargs="?", type=Path)
    p.add_argument("--anchor")
    args = p.parse_args()
    try:
        print(json.dumps(verify(json.loads(args.manifest.read_text()), args.original, args.anchor)))
    except (ValueError, KeyError, TypeError, OSError, IndexError, AttributeError) as exc:
        p.error(f"Verification failed ({type(exc).__name__})")


if __name__ == "__main__":
    main()
