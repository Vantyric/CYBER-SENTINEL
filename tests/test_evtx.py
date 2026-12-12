from datetime import UTC, datetime

import pytest

from backend.engine import RULES, detect
from backend.parsers import parse
from scripts.synthetic_evtx import sample


def test_native_file():
    rows, errors = parse(sample(), "evtx")
    assert len(rows) == 6 and not errors
    assert rows[0]["username"] == "trainee" and rows[0]["event_code"] == "4625"
    assert rows[0]["host"] == "lab-win-01" and rows[0]["source_ip"] == "192.0.2.18"
    assert rows[-1]["event_type"] == "login_success"
    assert rows[0]["timestamp"] == "2026-10-11T00:00:01.000000+00:00"
    hits = detect([{**r, "id": i} for i, r in enumerate(rows)], [], RULES, datetime.now(UTC), [])
    assert {"CS-001", "CS-002"} <= {h["rule_id"] for h in hits}
    assert parse(sample())[0][0]["fingerprint"] == rows[0]["fingerprint"]


@pytest.mark.parametrize("pos", [0, 1200 + 4096, 4096 + 124, 4096 + 514])
def test_corrupt_file(pos):
    data = bytearray(sample())
    data[pos] ^= 1
    with pytest.raises(ValueError):
        parse(bytes(data), "evtx")


def test_truncated():
    with pytest.raises(ValueError):
        parse(sample()[:-1], "auto")
