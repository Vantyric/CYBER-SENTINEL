"""Verify an original and a packet against independent Ed25519 public keys."""

import argparse
import json
import re
from pathlib import Path

from backend import seal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("original", type=Path)
    parser.add_argument("--trust", type=Path, action="append", default=[])
    parser.add_argument("--latest", help="Independently recorded latest receipt checksum_sha256")
    parser.add_argument(
        "--revoke",
        action="append",
        default=[],
        help="Reject a key by its SHA-256 fingerprint, even if trusted",
    )
    parser.add_argument(
        "--require-latest",
        action="store_true",
        help="Require an independent current custody digest",
    )
    args = parser.parse_args()
    if args.require_latest and not args.latest:
        parser.error("Supply --latest from an independent record")
    if any(not re.fullmatch("[a-f0-9]{64}", value) for value in args.revoke):
        parser.error("Expected lowercase SHA-256 key fingerprint")
    try:
        with args.packet.open("rb") as source:
            packet = seal.parse(source.read(seal.MAX_PACKET + 1))
        result = seal.inspect(packet, args.original, args.trust, args.latest, revoked=args.revoke)
    except (ValueError, OSError, RecursionError):
        result = {"status": "failed", "reason": "invalid_packet"}
    print(json.dumps(result))
    raise SystemExit({"valid": 0, "failed": 1, "unsigned": 2, "untrusted": 3}[result["status"]])


if __name__ == "__main__":
    main()
