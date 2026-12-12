"""Generated language, provider and failure cases. No operator exports are needed."""

import io
import json
import struct
import subprocess
import zlib
from datetime import UTC, datetime
from random import Random
from types import SimpleNamespace

import pytest
import sqlalchemy as sa

from backend import db, engine, evtx, evtx_worker, parsers, pipeline
from scripts.synthetic_evtx import provider_sample, sample


def test_native_provider_names_times_collisions_and_missing_field():
    records, errors = parsers.parse(provider_sample(), "evtx")
    assert errors == ["Record 6: invalid fields or size"]
    assert [r["event_type"] for r in records] == [
        "login_success",
        "account_change",
        "log",
        "log",
        "log",
    ]
    assert records[0]["host"] == "مختبر-04" and records[0]["username"] == "ريم-Δ"
    assert records[0]["timestamp"] == "2026-10-11T00:00:00.250000+00:00"
    assert records[1]["timestamp"] == "2026-10-11T00:15:00.250000+00:00"
    third = records[2]
    assert third["raw_event"]["Provider"] == "Lab-Inventory"
    assert third["process_name"] == "مختبر.exe" and third["username"] == "رغد"
    assert third["source_port"] == 514 and third["destination_port"] == 443
    assert third["source_ip"] == "192.0.2.37" and third["destination_ip"] == "2001:db8::2"
    assert third["timestamp"] == "2026-10-11T00:00:03.000000+00:00"
    signals = engine.detect(
        [{**r, "id": i} for i, r in enumerate(records, 1)],
        [],
        engine.RULES,
        datetime(2026, 10, 12, tzinfo=UTC),
        [],
    )
    assert {hit["rule_id"]: hit["event_ids"] for hit in signals} == {
        "CS-012": [1, 2],
        "CS-004": [2],
    }


def test_native_same_file_reimport_keeps_pre_provider_identities(monkeypatch):
    content = provider_sample()
    legacy = evtx.rows(content)
    for row in legacy:
        if row:
            row.pop("Provider", None)
    storage = sa.create_engine("sqlite://")
    db.Base.metadata.create_all(storage)
    with db.Session(storage) as session:
        with monkeypatch.context() as patch:
            patch.setattr(evtx, "rows", lambda _: legacy)
            first = pipeline.ingest(session, content, "evtx")
            assert first["accepted"] == 5
            source = session.scalar(sa.select(db.Source))
            source.data = {k: v for k, v in source.data.items() if k != "parser_version"}
            session.commit()
        tracked = list(session.scalars(sa.select(db.Event.fingerprint).order_by(db.Event.id)))
        replay = pipeline.ingest(session, content, "auto")
        assert replay["duplicates"] == 5 and replay["accepted"] == 0 and replay["rejected"] == 1
        assert (
            list(session.scalars(sa.select(db.Event.fingerprint).order_by(db.Event.id))) == tracked
        )
        assert session.scalar(sa.select(sa.func.count()).select_from(db.Source)) == 1
    storage.dispose()


def test_declared_chunk_missing_even_when_size_aligns():
    content = bytearray(sample())
    struct.pack_into("<H", content, 42, 2)
    struct.pack_into("<I", content, 124, zlib.crc32(content[:120]))
    with pytest.raises(ValueError, match="incomplete EVTX"):
        parsers.parse(bytes(content), "evtx")


def test_worker_timeout_discards_partial_output(monkeypatch):
    def timeout(*args, **kwargs):
        assert kwargs["timeout"] == 12
        raise subprocess.TimeoutExpired("worker", 12, output=b"null\n")

    monkeypatch.setattr(evtx.subprocess, "run", timeout)
    with pytest.raises(ValueError, match="timed out"):
        parsers.parse(provider_sample(), "evtx")


def test_worker_input_output_and_row_limits(monkeypatch):
    assert evtx_worker.MAX_INPUT == parsers.MAX_FILE
    assert evtx_worker.MAX_OUTPUT == 16 * 1024**2
    assert evtx_worker.MAX_ROWS == parsers.MAX_ROWS
    # Exercise boundaries with small limits and invalid empty test records.
    monkeypatch.setattr(evtx_worker, "MAX_ROWS", 2)
    assert list(evtx_worker.encode([{}, {}])) == ["null", "null"]
    with pytest.raises(ValueError):
        list(evtx_worker.encode([{}, {}, {}]))
    monkeypatch.setattr(evtx_worker, "MAX_OUTPUT", 5)
    assert list(evtx_worker.encode([{}])) == ["null"]
    with pytest.raises(ValueError):
        list(evtx_worker.encode([{}, {}]))
    monkeypatch.setattr(evtx_worker, "MAX_INPUT", 1)
    monkeypatch.setattr(evtx_worker, "limits", lambda: None)
    monkeypatch.setattr(
        evtx_worker, "sys", SimpleNamespace(stdin=SimpleNamespace(buffer=io.BytesIO(b"xx")))
    )
    with pytest.raises(ValueError):
        evtx_worker.run()


@pytest.mark.parametrize(
    "platform,hard,bound", [("darwin", -1, None), ("linux", -1, 512), ("linux", 256, 256)]
)
def test_worker_resource_policy_without_changing_test_process(monkeypatch, platform, hard, bound):
    calls = {}
    mib = 1024**2
    fake = SimpleNamespace(
        RLIMIT_AS="memory",
        RLIMIT_CPU="cpu",
        RLIMIT_CORE="core",
        RLIM_INFINITY=-1,
        getrlimit=lambda key: (-1, hard * mib if hard > 0 else hard),
        setrlimit=lambda key, values: calls.update({key: values}),
    )
    monkeypatch.setattr(evtx_worker, "resource", fake)
    monkeypatch.setattr(evtx_worker, "sys", SimpleNamespace(platform=platform))
    evtx_worker.limits()
    assert calls["core"] == (0, 0) and calls["cpu"] == (8, 8)
    if bound is None:
        assert "memory" not in calls
    else:
        assert calls["memory"] == (bound * mib, bound * mib)


@pytest.mark.parametrize(
    "fmt,valid,invalid",
    [
        (
            "windows",
            '{"EventID":4624,"TimeCreated":"2026-10-11T03:00:00+03:00","ProviderName":"Lab-Other","TargetUserName":"ريم"}',
            '{"EventID":4625}',
        ),
        (
            "jsonl",
            '{"ts":1791676800,"host":"خادم-東京","source_ip":"2001:db8::1"}',
            '{"ts":1,"source_ip":"2001:db8::g"}',
        ),
        (
            "suricata",
            '{"timestamp":"2026-10-11T00:00:00Z","alert":{"severity":1,"signature":"اختبار"}}',
            '{"ts":2,"alert":42}',
        ),
        (
            "ssh",
            "2026-10-11T00:00:00Z lab sshd: Accepted publickey for مريم from 2001:db8::2 port 5520",
            "missing syslog fields",
        ),
        (
            "firewall",
            "2026-10-11T00:00:00Z lab fw: SRC=2001:db8::1 DST=192.0.2.8 SPT=0 DPT=443",
            "2026-10-11T00:00:00Z lab fw: SRC=192.0.2.256 DST=192.0.2.8",
        ),
        (
            "nginx",
            '2001:db8::18 - - [11/Oct/2026:03:00:00 +0300] "GET /lab HTTP/1.1" 200 20',
            '192.0.2.6 - - [11/Oct/2026:03:00:00 +0300] "GET',
        ),
    ],
)
def test_mixed_text_normalization(fmt, valid, invalid):
    records, errors = parsers.parse(f"{invalid}\n{valid}\n{invalid}".encode(), fmt)
    assert len(records) == 1 and len(errors) == 2
    assert records[0]["timestamp"] == "2026-10-11T00:00:00.000000+00:00"
    if fmt == "windows":
        assert records[0]["event_type"] == "log" and records[0]["username"] == "ريم"


def test_csv_zeek_and_bounded_seeded_line_edits():
    for fmt, delimiter, header in (
        ("csv", ",", "ts,host,source_ip"),
        ("zeek", "\t", "#fields\tts\thost\tid.orig_h"),
    ):
        valid = delimiter.join(["1791676800", "محطّة-東京", "2001:db8::37"])
        records, errors = parsers.parse(f"{header}\n{valid}\nmissing\n{valid}".encode(), fmt)
        assert len(records) == 2 and len(errors) == 1
        assert [r["host"] for r in records] == ["محطّة-東京"] * 2
    source = json.dumps(
        {"ts": 123, "host": "محطّة-東京", "message": "Local training"}, ensure_ascii=False
    ).encode()
    rng = Random(20261212)
    changes = []
    for _ in range(64):
        pos = rng.randrange(len(source))
        changes.append(source[:pos] + rng.choice([b"", b"\xff", b",", b" "]) + source[pos + 1 :])
    data = b"\n".join([source, *changes, source])
    first, errors = parsers.parse(data, "jsonl")
    again, repeated = parsers.parse(data, "jsonl")
    assert errors and len(first) + len(errors) == 66
    assert first[0]["message"] == first[-1]["message"] == "Local training"
    assert errors == repeated and all("Local training" not in e for e in errors)
    assert [r["fingerprint"] for r in first] == [r["fingerprint"] for r in again]
