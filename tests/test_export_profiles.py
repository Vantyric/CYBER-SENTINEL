"""Bounded synthetic results only. No provider required for these tests."""

import json
from pathlib import Path

import pytest

from backend import parsers

FIXTURES = Path(__file__).resolve().parents[1] / "sample-data"
WAZUH = (FIXTURES / "log-wazuh.jsonl").read_bytes()
OSQUERY = (FIXTURES / "log-osquery.jsonl").read_bytes()
ALERT = json.loads(WAZUH.splitlines()[0])
RESULT = json.loads(OSQUERY.splitlines()[0])


@pytest.mark.parametrize("format", ["auto", "json", "jsonl", "wazuh"])
def test_wazuh_profile(format):
    events, errors = parsers.parse(WAZUH, format)
    assert not errors
    one, two = events
    assert one["source_type"] == "wazuh" and one["event_type"] == "alert"
    assert one["host"] == "lab-edge" and one["event_code"] == "100201"
    assert one["event_id"] == "1791777660.123"
    assert one["timestamp"] == "2026-10-12T04:01:00.250000+00:00"
    assert one["severity"] == "high" and two["severity"] == "low"
    assert one["source_ip"] == "192.0.2.11" and one["destination_ip"] == "2001:db8::1"
    assert one["destination_port"] == 443 and one["username"] == "trainee"


@pytest.mark.parametrize("format", ["auto", "json", "jsonl", "osquery"])
def test_osquery_profile(format):
    events, errors = parsers.parse(OSQUERY, format)
    assert not errors
    first, second, last = events
    assert [e["event_type"] for e in events] == [
        "osquery_added",
        "osquery_removed",
        "osquery_snapshot",
    ]
    assert first["source_type"] == "osquery" and first["event_code"] == "lab_accounts"
    assert first["host"] == "lab-edge" and second["username"] == "trainee"
    assert first["timestamp"] == "2026-10-12T04:01:00.000000+00:00"
    assert last["message"] == "lab_inventory · 2 rows" and "Example" not in str(last)


def test_projection_and_omitted_fields_do_not_merge_distinct_records():
    columns = {"process_name": "lab", "sha256": "A" * 64, "cmdline": "OMITTED"}
    row = {**RESULT, "columns": columns}
    alert = {**ALERT, "full_log": "OMITTED", "data": {"extra": "OMITTED"}}
    events, errors = parsers.parse(
        json.dumps([row, alert, {**alert, "full_log": "DIFFERENT"}]).encode()
    )
    assert not errors and "OMITTED" not in str(events) and "DIFFERENT" not in str(events)
    assert events[0]["process_name"] == "lab" and events[0]["file_hash"] == "a" * 64
    assert events[1]["fingerprint"] != events[2]["fingerprint"]


@pytest.mark.parametrize(
    "level,severity", [(0, "informational"), (7, "medium"), (13, "critical"), (16, "critical")]
)
def test_wazuh_bounds(level, severity):
    row = {**ALERT, "rule": {**ALERT["rule"], "level": level}}
    events, errors = parsers.parse(json.dumps(row).encode(), "wazuh")
    assert not errors and events[0]["severity"] == severity


@pytest.mark.parametrize(
    "bad",
    [
        {"agent": None},
        {"agent": {"name": ""}},
        {"data": []},
        {"data": {"srcip": "bad"}},
        {"data": {"dstport": 65536}},
        {"timestamp": None},
        {"rule": {}},
        {"rule": {**ALERT["rule"], "id": "bad"}},
        *({"rule": {**ALERT["rule"], "level": x}} for x in [-1, None, True, 17, 1.5]),
    ],
)
def test_wazuh_reject_bad_rows(bad):
    content = json.dumps([ALERT, {**ALERT, **bad}, ALERT]).encode()
    events, errors = parsers.parse(content, "wazuh")
    assert errors == ["Record 2: invalid fields or size"]
    assert len(events) == 2 and events[0]["fingerprint"] == events[1]["fingerprint"]


@pytest.mark.parametrize(
    "bad",
    [
        {"name": []},
        {"hostIdentifier": " "},
        {"unixTime": "1.2"},
        {"unixTime": 1_000_000_000_000},
        {"action": "unsupported"},
        {"columns": []},
        {"columns": {}},
        {"columns": {"sha256": "a" * 32}},
        {"action": "snapshot", "snapshot": []},
        {"snapshot": []},
    ],
)
def test_osquery_reject_bad_rows(bad):
    content = json.dumps({**RESULT, **bad}).encode() + b"\n" + OSQUERY
    events, errors = parsers.parse(content, "osquery")
    assert errors == ["Line 1: invalid syntax, fields or size"] and len(events) == 3


def test_empty_snapshot_and_non_row_member():
    snapshot = {k: v for k, v in RESULT.items() if k != "columns"}
    snapshot.update(action="snapshot", snapshot=[])
    content = json.dumps([snapshot, {**snapshot, "snapshot": [False]}]).encode()
    events, errors = parsers.parse(content, "auto")
    assert len(errors) == 1 and events[0]["message"].endswith("0 rows")


@pytest.mark.parametrize("fmt,payload,count", [("wazuh", WAZUH, 2), ("osquery", OSQUERY, 3)])
def test_duplicate_counts_after_autodetection(api, fmt, payload, count):
    content = payload + b"{}\n"

    def upload(mode):
        response = api.post(f"ingest?format={mode}", files={"file": ("sample.jsonl", content)})
        assert response.status_code == 200
        return response.json()

    original = upload(fmt)
    assert original["accepted"] == count and original["rejected"] == 1
    replay = upload("auto")
    assert replay["accepted"] == 0 and replay["duplicates"] == count and replay["rejected"] == 1
    assert api.get("events").json()["total"] == count


def test_pre_profile_wazuh_json_keeps_its_identity():
    import hashlib

    original = json.dumps(ALERT, separators=(",", ":"), sort_keys=True)
    legacy = hashlib.sha256(f"json\n2026-10-12T04:01:00.250000+00:00\n{original}".encode())
    rows, errors = parsers.parse(original.encode(), "wazuh")
    assert not errors and rows[0]["fingerprint"] == legacy.hexdigest()


def test_generic_json_with_other_agent_and_rule_fields_stays_generic():
    ordinary = {"agent": "worker", "rule": {"id": "demo"}, "timestamp": 12345}
    rows, errors = parsers.parse(json.dumps(ordinary).encode())
    assert not errors and rows[0]["source_type"] == "json"


def test_osquery_batched_diffs_are_not_per_row_events():
    payload = {**RESULT, "diffResults": {"added": [], "removed": []}}
    rows, errors = parsers.parse(json.dumps(payload).encode(), "osquery")
    assert errors and not rows
