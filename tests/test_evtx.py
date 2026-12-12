from datetime import UTC, datetime
from hashlib import sha256
from random import Random

import pytest

from backend.engine import RULES, detect
from backend.parsers import parse
from scripts.synthetic_evtx import account_sample, partial_sample, sample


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


def test_original_fixture_bytes_unchanged():
    assert sha256(sample()).hexdigest() == (
        "81ee33569530c795b6ff33d145865460178925605d1bc6d9afb8252528abee44"
    )


def test_account_profile_and_rule_links():
    rows, errors = parse(account_sample(), "auto")
    assert not errors and len(rows) == 6
    assert all(row["host"] == "lab-win-02" for row in rows)
    assert all(row["username"] == "متدرّب" for row in rows[:4])
    assert rows[0]["source_ip"] == "2001:db8::11" and rows[0]["source_port"] == 65535
    assert [r["severity"] for r in rows[:4]] == ["informational", "medium", "high", "critical"]
    assert rows[4]["username"] == "reviewer" and rows[4]["process_name"] == "lab-policy"
    assert rows[5]["event_type"] == "log" and rows[5]["event_code"] == "9999"
    assert "unretained-lab-text" not in str(rows)
    hits = detect(
        [{**r, "id": i} for i, r in enumerate(rows, 1)],
        [],
        RULES,
        datetime(2026, 10, 12, tzinfo=UTC),
        [],
    )
    assert [h["event_ids"] for h in hits if h["rule_id"] == "CS-012"] == [[1, 2], [1, 3], [1, 4]]
    assert [h["event_ids"] for h in hits if h["rule_id"] == "CS-004"] == [[2], [3], [4]]
    assert [h["event_ids"] for h in hits if h["rule_id"] == "CS-010"] == [[5]]


def test_invalid_fields_preserve_valid_neighbors_and_replay_identity():
    rows, errors = parse(partial_sample(), "evtx")
    assert errors == [f"Record {i}: invalid fields or size" for i in (2, 3)]
    assert [row["event_id"] for row in rows] == ["1", "4"]
    assert rows[0]["source_ip"] == "192.0.2.7"
    replay, repeated_errors = parse(partial_sample(), "auto")
    assert repeated_errors == errors
    assert [r["fingerprint"] for r in replay] == [r["fingerprint"] for r in rows]


@pytest.mark.parametrize("generator", [sample, account_sample, partial_sample])
def test_seeded_bit_changes_are_rejected(generator):
    source = generator()
    assert len(source) == 4096 + 65536
    rng = Random(20261212)
    end = int.from_bytes(source[4096 + 48 : 4096 + 52], "little")
    assert 512 < end <= 65536
    for region, reason in [
        (range(8, 120), "Invalid or incomplete EVTX header"),
        (range(4096 + 512, 4096 + end), "Unreadable or empty EVTX"),
    ]:
        # Four single-bit changes per region. Never mutate unchecked padding.
        for index in rng.sample(region, 4):
            data = bytearray(source)
            data[index] ^= 1 << rng.randrange(8)
            with pytest.raises(ValueError, match=reason):
                parse(bytes(data), "evtx")
