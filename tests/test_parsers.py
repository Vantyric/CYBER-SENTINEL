import json
from datetime import UTC, datetime

import pytest

from backend.parsers import MAX_FILE, MAX_ROWS, _time, parse

ACCESS = '192.0.2.1 - - [10/Oct/2026:13:55:36 +0300] "GET /private?x=yes HTTP/1.1" 503 123'
SSH = "Oct  1 12:00:01 lab sshd[2]: Accepted publickey for trainee from 192.0.2.2 port 10022 ssh2"
RFC = "<11>1 2026-12-11T12:00:00Z lab kernel 5 - - event"
EVE = '{"timestamp":"2026-12-11T12:00:00.000+0300","event_type":"alert","src_ip":"192.0.2.1","alert":{"signature":"Training","severity":1}}'
ZEEK = "#separator \\x09\n#fields\tts\tid.orig_h\tid.resp_p\torig_bytes\n#types\ttime\taddr\tport\tcount\n1700000000.1234\t192.0.2.1\t443\t72"
WINDOWS = (
    '{"TimeCreated":"2026-12-11T12:00:00","EventID":4625,"Computer":"lab","TargetUserName":"red"}'
)
FW = "Dec  1 12:00:00 edge kernel: ALLOW SRC=192.0.2.1 DST=192.0.2.2 SPT=1234 DPT=443 PROTO=TCP"
JSON = '{"timestamp":"2026-12-11T15:00:00+03:00","message":"data","tags":["a"]}'
CSV = 'timestamp,host,message\n2026-12-11T12:00:00Z,web,"a,b"'


@pytest.mark.parametrize(
    ("fmt", "text", "key", "result"),
    [
        ("auto", ACCESS, "source_type", "web"),
        ("nginx", ACCESS, "message", "GET 503"),
        ("apache", ACCESS, "event_code", "503"),
        ("linux", SSH, "source_type", "ssh"),
        ("ssh", SSH, "source_port", 10022),
        ("syslog", RFC, "severity", "high"),
        ("linux", "Jan  1 01:00:00 lab kernel: Disk attached", "process_name", "kernel"),
        ("auto", EVE, "source_type", "suricata"),
        ("suricata", EVE, "severity", "high"),
        ("zeek", ZEEK, "bytes_out", 72),
        ("auto", ZEEK, "destination_port", 443),
        ("zeek", '{"ts":1700000000,"id.orig_h":"192.0.2.2"}', "source_ip", "192.0.2.2"),
        ("windows", WINDOWS, "event_type", "login_failed"),
        ("auto", WINDOWS, "username", "red"),
        ("firewall", FW, "destination_port", 443),
        ("syslog", FW, "source_type", "firewall"),
        ("json", JSON, "timestamp", "2026-12-11T12:00:00.000000+00:00"),
        ("jsonl", JSON, "message", "data"),
        ("csv", CSV, "message", "a,b"),
        ("auto", CSV, "host", "web"),
    ],
)
def test_formats(fmt, text, key, result):
    records, errors = parse(text.encode(), fmt)
    assert not errors and len(records) == 1
    row = records[0]
    assert row[key] == result
    assert "private" not in str(row)
    assert row["ingestion_timestamp"].endswith("+00:00") and len(row["fingerprint"]) == 64


def test_yearless():
    assert _time("Dec 31 23:59:59", datetime(2026, 1, 1, tzinfo=UTC)).year == 2025


def test_duplicate_policy():
    data = f"{SSH}\n{SSH}\n{SSH}".encode()
    first, _ = parse(data, "ssh")
    second, _ = parse(data, "ssh")
    assert len({e["fingerprint"] for e in first}) == 3
    assert [e["fingerprint"] for e in first] == [e["fingerprint"] for e in second]
    records, _ = parse(b'[{"ts":123,"event_id":"one"},{"event_id":"one","ts":123}]', "json")
    assert records[0]["fingerprint"] == records[1]["fingerprint"]


def test_partial_batches():
    ok, errors = parse(b"\xff\n" + JSON.encode() + b'\n{"ts":2,"ts":3}\n{"ts":5}\n', "jsonl")
    assert len(ok) == len(errors) == 2
    ok, errors = parse(b'[null,{"ts":123},{}]', "json")
    assert len(ok) == 1 and len(errors) == 2
    ok, errors = parse((CSV + "\ninvalid\n2026-12-11T12:00:00Z,lab,new").encode(), "csv")
    assert len(ok) == 2 and len(errors) == 1


def test_secrets():
    raw = {
        "timestamp": 123,
        "message": "login pwd=sensitive",
        "nested": {"token": "sensitive"},
        "url": "https://lab.invalid/foo?x=sensitive",
    }
    rows, errors = parse(json.dumps(raw).encode())
    assert not errors and "sensitive" not in str(rows)
    assert rows[0]["url"] == "https://lab.invalid/foo"


@pytest.mark.parametrize(
    "bad",
    [
        b"",
        b"[",
        b'{"ts":1,"source_ip":"bad"}',
        b'{"ts":2,"source_port":65536}',
        b'{"ts":1,"tags":42}',
        b'{"ts":1,"message":"\\u0000"}',
        b'{"ts":1,"file_hash":"short"}',
        b'{"ts":1,"severity":"extreme"}',
        b'{"ts":2,"x":NaN}',
        b'{"ts":1,"message":"' + b"x" * 65536 + b'"}',
        b"[" * 1100 + b"]" * 1100,
    ],
)
def test_reject_bad_data(bad):
    rows, errors = parse(bad)
    assert not rows and errors


def test_file_limits():
    with pytest.raises(ValueError):
        parse(b"x" * (MAX_FILE + 1))
    with pytest.raises(ValueError):
        parse(b"x\n" * (MAX_ROWS + 1))
    with pytest.raises(ValueError):
        parse(b"[]", "native_evtx")


@pytest.mark.parametrize(
    ("fmt", "row"),
    [
        ("windows", b'{"ts":1}'),
        ("suricata", b'{"ts":1,"alert":2}'),
        ("json", b'{"ts":1,"message":[]}'),
        ("ssh", RFC.encode()),
        ("firewall", RFC.encode()),
        ("nginx", RFC.encode()),
        ("csv", b"ts,ts\n1,2"),
        ("auto", b'{"ts":1,"url":"https://[oops"}'),
        ("json", b'{"ts":1,"data":' + b"[" * 12 + b"]" * 12 + b"}"),
        ("auto", b'{"ts":"02:00:00"}'),
        ("auto", b"X" * 66000),
    ],
)
def test_invalid_fields(fmt, row):
    assert parse(row, fmt)[1]


def test_url_userinfo_removed():
    rows, errors = parse(
        b'{"ts":1200000000000,"url":"https://u:private@demo.invalid","tags":"one,two"}'
    )
    assert not errors and "private" not in str(rows) and rows[0]["tags"] == ["one", "two"]


def test_auto_after_unrecognized_line():
    rows, errors = parse(b'not valid\n{"timestamp":2}')
    assert len(rows) == len(errors) == 1
