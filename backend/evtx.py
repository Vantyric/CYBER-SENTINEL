"""Fail closed on truncated files and failed chunk validation."""

import json
import subprocess
import sys
import zlib
from pathlib import Path

from .worker_limits import environment


def rows(data):
    if (
        not data.startswith(b"ElfFile\x00")
        or not 4096 + 65536 <= len(data) <= 10 * 1024**2
        or (len(data) - 4096) % 65536
        or int.from_bytes(data[40:42], "little") != 4096
        or int.from_bytes(data[42:44], "little") > (len(data) - 4096) // 65536
        or zlib.crc32(data[:120]) != int.from_bytes(data[124:128], "little")
    ):
        raise ValueError("Invalid or incomplete EVTX header")
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(Path(__file__).with_name("evtx_worker.py"))],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=environment(),
            timeout=12,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("EVTX processing timed out") from exc
    if result.returncode or not result.stdout:
        raise ValueError("Unreadable or empty EVTX, check record structure and checksums")
    return [json.loads(line) for line in result.stdout.splitlines()]
