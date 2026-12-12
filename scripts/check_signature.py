"""Verify an original and a packet against independent Ed25519 public keys."""

import argparse
import json
from pathlib import Path

from backend import seal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("original", type=Path)
    parser.add_argument("--trust", type=Path, action="append", default=[])
    parser.add_argument("--latest", help="Independently recorded latest receipt checksum_sha256")
    args = parser.parse_args()
    try:
        with args.packet.open("rb") as source:
            packet = seal.parse(source.read(seal.MAX_PACKET + 1))
        result = seal.inspect(packet, args.original, args.trust, args.latest)
    except (ValueError, OSError, RecursionError):
        result = {"status": "failed", "reason": "invalid_packet"}
    print(json.dumps(result))
    raise SystemExit({"valid": 0, "failed": 1, "unsigned": 2, "untrusted": 3}[result["status"]])


if __name__ == "__main__":
    main()
