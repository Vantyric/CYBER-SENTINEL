"""Exercises use synthetic local bytes and documentation addresses only."""

import json
import struct
from datetime import UTC, datetime, timedelta

import pytest
from scapy.layers.inet import IP, TCP

from backend import analysis, engine, intelligence, tcp

NOW = datetime(2026, 12, 12, tzinfo=UTC)


def event(i, kind, seconds=0, **kwargs):
    return dict(
        {
            "id": i,
            "timestamp": (NOW + timedelta(seconds=seconds)).isoformat(),
            "event_type": kind,
            "host": "auth-lab",
            "source_ip": "192.0.2.1",
            "username": "trainee",
        },
        **kwargs,
    )


def run(events, rule):
    return engine.detect(events, [], [rule], NOW, [])


def builtin(number):
    return next(x for x in engine.RULES if x["id"] == f"CS-{number:03}")


@pytest.mark.parametrize("seconds,trigger", [(119, True), (120, True), (121, False)])
def test_distinct_users(seconds, trigger):
    rule = builtin(11)
    seq = [
        event(1, "login_failed", -seconds, username="one"),
        event(2, "login_failed", -1, username="two"),
        event(3, "login_failed", 0, username="three"),
    ]
    hits = run(seq[::-1] + seq, rule)
    assert bool(hits) == trigger
    if trigger:
        assert len(hits) == 1 and hits[0]["event_ids"] == [1, 2, 3]
        assert hits[0]["first_observed"] == seq[0]["timestamp"]
        assert hits[0]["rule_version"] == rule["version"]


@pytest.mark.parametrize(
    "delta",
    [
        {"username": "one"},
        {"host": "other"},
        {"source_ip": "192.0.2.2"},
        {"username": ""},
        {"source_ip": None},
    ],
)
def test_distinct_separation(delta):
    rows = [event(i, "login_failed", username=u) for i, u in enumerate(["one", "two", "three"], 1)]
    rows[2].update(delta)
    assert not run(rows, builtin(11))


def test_distinct_updates_cooldown_and_expiry():
    rows = [
        event(i, "login_failed", t, username=name)
        for i, (name, t) in enumerate(
            [("a", -242), ("b", -241), ("a", -240), ("c", -239), ("d", -119), ("e", -118)], 1
        )
    ]
    assert [h["event_ids"] for h in run(rows, builtin(11))] == [[2, 3, 4]]
    rows.append(event(7, "login_failed", -117, username="f"))
    assert [h["event_ids"] for h in run(rows, builtin(11))] == [[2, 3, 4], [5, 6, 7]]


@pytest.mark.parametrize(
    "age,trigger", [(0, False), (1, True), (900, True), (901, False), (-1, False)]
)
def test_success_change_window(age, trigger):
    login = event(1, "login_success", -age)
    change = event(2, "account_change")
    assert bool(run([change, login], builtin(12))) == trigger
    assert not run([change, {**login, "username": "guest"}], builtin(12))
    assert not run([change, {**login, "host": "other"}], builtin(12))


def test_success_change_nearest_strictly_earlier():
    rows = [
        event(1, "login_success", -300),
        event(2, "login_success", -299),
        event(3, "login_success"),
        event(4, "login_success"),
        event(5, "account_change"),
    ]
    assert run(rows, builtin(12))[0]["event_ids"] == [2, 5]
    assert not run(rows, {**builtin(12), "enabled": False})


def sigma(rule, condition="choice"):
    text = (
        f"title: Scope\nlogsource: {{}}\ndetection:\n  choice: {rule}\n  condition: {condition}\n"
    )
    return engine.sigma(text)


def test_sigma_modifiers_and_roundtrip():
    rule = sigma(
        "{message|contains|all|cased: [Review, Approved], SourceIp|cidr: [192.0.2.0/24, '2001:db8::/32']}"
    )
    rule = json.loads(json.dumps(rule))
    evt = event(1, "log", message="Approved for Review")
    assert run([evt], rule)
    assert run([{**evt, "source_ip": "2001:db8::1"}], rule)
    for changed in [
        dict(source_ip="other"),
        dict(source_ip="203.0.113.5"),
        dict(message="Review"),
        dict(message="approved for review"),
    ]:
        assert not run([{**evt, **changed}], rule)


def test_sigma_exists_presence_not_truthiness():
    rule = sigma("{process_name|exists: true}")
    row = event(1, "log")
    assert run([row], sigma("{process_name|exists: false}"))
    assert not run([row], rule)
    for v in [None, "", "lab"]:
        assert run([{**row, "process_name": v}], rule)


def test_sigma_prefixes_and_alternative_mappings():
    text = """title: Lab
logsource: {}
detection:
  select_a:
    - EventID: 4625
    - event_type: login_failed
      source_port|gte: 20
  select_b:
    Computer|startswith: auth
  allow:
    TargetUserName: excluded
  condition: all of select_* and not allow
"""
    rule = engine.sigma(text)
    rows = [
        event(1, "test", event_code="4625"),
        event(2, "login_failed", source_port=20),
        event(3, "login_failed", source_port=19),
        event(4, "login_failed", source_port=20, username="excluded"),
    ]
    assert [h["event_ids"] for h in run(rows, rule)] == [[1], [2]]
    assert len(run(rows, engine.sigma(text.replace("all of", "1 of")))) == 3


@pytest.mark.parametrize(
    "invalid",
    [
        "{message|cased|re: sample}",
        "{source_ip|cidr: 192.0.2.9/24}",
        "{source_ip|cidr: 192.0.2.9}",
        "{host|cidr: 192.0.2.0/24}",
        "{host|all: [x]}",
        "{host|exists: no}",
        "{host|all|all: [a,b]}",
        "{host|contains|startswith: ab}",
        "[{host: yes}, no]",
    ],
)
def test_sigma_fail_closed(invalid):
    with pytest.raises(ValueError):
        sigma(invalid)


@pytest.mark.parametrize("expr", ["1 of them", "all of missing_*", "2 of choice*", "1 of choice**"])
def test_reject_unsupported_quantifiers(expr):
    with pytest.raises(ValueError):
        sigma("{host: server}", expr)


def capture(*frames):
    return struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 101) + b"".join(
        struct.pack("<IIII", 100 + i, 0, len(frame), len(frame)) + frame
        for i, frame in enumerate(frames)
    )


def frame(seq, data=b"", flags="PA", sport=50000):
    return bytes(
        IP(src="192.0.2.1", dst="198.51.100.1")
        / TCP(sport=sport, dport=80, seq=seq, flags=flags)
        / data
    )


def streams(*frames):
    return analysis.pcap(capture(*frames))["tcp_streams"]


def test_sparse_reassembly_and_privacy():
    part = b"T /private HTTP/1.1\r\nCookie: opaque-private\r\n\r\n"
    packets = [frame(102, part), frame(100, b"GE"), frame(101, b"ET /")]
    out = analysis.pcap(capture(*packets))
    assert not any(s in json.dumps(out) for s in ["private", "Cookie", "opaque"])
    assert out["protocols"] == {"TCP": 3}
    flow = out["tcp_streams"][0]
    assert flow["protocol"] == "HTTP" and flow["metadata"] == ["GET"]
    assert flow["unique_bytes"] == len(part) + 2 and flow["overlap_bytes"] == 4
    assert flow["state"] == "contiguous" and flow["out_of_order"] == 2


def test_overlap_conflict_withholds_inference():
    flow = streams(frame(1, b"GET "), frame(1, b"PUT "))[0]
    assert flow["overlap_bytes"] == 4 and flow["conflicting_bytes"] == 2
    assert flow["state"] == "conflict" and not flow["metadata"]


def test_gap_and_sparse_allocation():
    flow = streams(frame(0, b"GE"), frame(1000000000, b"T "))[0]
    assert flow["gap_count"] == 1 and flow["missing_bytes"] == 999999998
    assert flow["protocol"] == "TCP" and flow["unique_bytes"] == 4
    assert streams(frame(2, b"GE"), frame(2 + 2**31, b"T "))[0]["state"] == "ambiguous"


def test_syn_wrap_fin_direction_and_reuse():
    frames = [
        frame(2**32 - 3, flags="S"),
        frame(2**32 - 2, b"GE"),
        frame(0, b"T "),
        frame(2, flags="FA"),
        frame(9, b"abc", flags="S"),
        frame(11, flags="A", sport=49999),
    ]
    first, second, third = streams(*frames)
    assert first["unique_bytes"] == 4 and first["opening_seen"] and first["closing_seen"]
    assert first["protocol"] == "HTTP" and first["state"] == "contiguous"
    assert second["epoch"] == 2 and second["unique_bytes"] == 3
    assert third["epoch"] == 1 and third["state"] == "no payload"


def test_tcp_truncation_and_limits(monkeypatch):
    monkeypatch.setattr(tcp, "MAX_STREAMS", 1)
    out = analysis.pcap(capture(frame(100, b"abcdef")[:-1], frame(100, flags="A", sport=41111)))
    assert out["tcp_stream_count"] == 2 and out["tcp_streams_truncated"]
    assert out["tcp_streams"][0]["truncated"]
    assert out["tcp_streams"][0]["state"] == "truncated"
    monkeypatch.setattr(tcp, "MAX_EPOCHS", 1)
    with pytest.raises(ValueError):
        streams(frame(0), frame(0, sport=49999))


def test_tcp_split_tls_and_missing_initial():
    assert streams(frame(1, b"\x16\x03"), frame(3, b"\x03\0\x01\x01"))[0]["protocol"] == "TLS"
    gap = streams(frame(1, flags="S"), frame(4, b"GET "))[0]
    assert gap["state"] == "gaps" and not gap["metadata"] and gap["missing_bytes"] == 2


def test_static_block_entropy_pe_ranges_and_evtx():
    data = b"\x00" * 4096 + bytes(range(256)) * 16
    meta = analysis.static(data, [])["metadata"]
    assert (
        meta["full_blocks"] == 2
        and meta["high_entropy_blocks"] == 1
        and meta["peak_block_entropy"] == 8
    )
    fixture = bytearray(128)
    fixture[:2] = b"MZ"
    fixture[60] = 64
    fixture[64:68] = b"PE\x00\x00"
    fixture[70] = 1
    fixture[104] = 64
    fixture[108] = 128
    fixture[-1] = 0xA0
    out = analysis.static(bytes(fixture), [])
    assert not out["metadata"]["section_ranges"][0]["in_bounds"]
    assert len(out["findings"]) == 2
    evtx = b"ElfFile\x00" + bytes(34) + b"\x01" + bytes(85)
    assert analysis.static(evtx, [])["metadata"]["chunks_declared"] == 1


def yara(cond):
    return analysis.yara_rule(
        'rule Lesson { strings: $a = "Review" nocase fullword $b = "Scope" wide ascii condition: '
        + cond
        + " }"
    )


@pytest.mark.parametrize(
    "condition,first_only",
    [("1 of them", True), ("any of them", True), ("all of them", False), ("2 of them", False)],
)
def test_yara_thresholds(condition, first_only):
    rule = yara(condition)
    assert bool(analysis.static(b"review.", [rule])["matches"]) == first_only
    assert analysis.static(b"review. " + "Scope".encode("utf-16le"), [rule])["matches"] == [
        "Lesson"
    ]
    assert not analysis.static(b"reviews", [rule])["matches"]


@pytest.mark.parametrize(
    "cond",
    ["3 of them", "0 of them", "$a", "$b or true", "any of them or true", "any of them // later"],
)
def test_yara_invalid(cond):
    with pytest.raises(ValueError):
        yara(cond)


def test_yara_duplicate_variable_or_modifier():
    for value in [
        analysis.MARKER.replace(" condition:", " nocase nocase condition:"),
        analysis.MARKER.replace(" condition:", ' $a = "another" condition:'),
    ]:
        with pytest.raises(ValueError):
            analysis.yara_rule(value)


def stix(**kw):
    obj = {
        "type": "indicator",
        "id": "indicator--cc82addd-6f4f-4290-9c9f-564cb866408b",
        "spec_version": "2.1",
        "pattern_type": "stix",
        "pattern": "[domain-name:value = 'lab.example']",
        "valid_from": "2020-01-01T00:00:00Z",
        "valid_until": "2030-01-01T00:00:00Z",
        "confidence": 80,
        **kw,
    }
    return intelligence.stix_observables({"type": "bundle", "objects": [obj]})


def test_stix_scos_and_patterns():
    values = [
        ("domain", "lab.example"),
        ("ip", "192.0.2.8"),
        ("ip", "2001:db8::88"),
        ("url", "https://lab.example/fixture"),
        *[("hash", "a" * n) for n in [32, 40, 64, 128]],
    ]
    rows = [dict(type=k, value=v, notes="PRIVATE") for k, v in values]
    bundle = intelligence.stix_bundle(rows)
    assert "PRIVATE" not in json.dumps(bundle)
    assert intelligence.stix_bundle(rows)["objects"] == bundle["objects"]
    result = intelligence.stix_observables(bundle)
    assert values == [(r["type"], r["value"]) for r in result]
    assert all(r["status"] == "inactive" and r["confidence"] == 0 for r in result)
    record = stix()[0]
    assert (
        record["confidence"] == 80
        and record["status"] == "inactive"
        and record["expires_at"].startswith("2030")
    )
    indicator = stix(pattern="[file:hashes.'SHA-256' = '" + engine.TEST_HASH + "']")[0]
    assert indicator["value"] == engine.TEST_HASH and indicator["type"] == "hash"


@pytest.mark.parametrize(
    "params",
    [
        {"id": "other"},
        {"valid_from": "2999-01-01T00:00:00Z"},
        {"valid_from": "2020-01-01"},
        {"valid_until": "2020-01-01T00:00:00Z"},
        {"confidence": 110},
        {"revoked": True},
        {"object_marking_refs": []},
        {"pattern_type": "unsupported"},
        {"pattern": "[domain-name:value = 'a.example' OR domain-name:value = 'b.example']"},
        {"pattern": "[ipv4-addr:value = '::1']"},
        {"pattern": "[url:value = 'https://lab.example/?token=private']"},
        {"pattern": "[file:hashes.'SHA-256' = '0123']"},
        {"pattern": "[domain-name:value = 'invalid']"},
    ],
)
def test_stix_rejects_unrepresentable_records(params):
    with pytest.raises(ValueError):
        stix(**params)


def test_cross_batch_case_signal(api):
    for i, kind in [(2, "account_change"), (1, "login_success")]:
        response = api.post(
            "ingest?format=json",
            files={"file": ("test.json", json.dumps([event(i, kind, i)]).encode())},
        )
        assert response.status_code == 200 and response.json()["accepted"] == 1
    result = api.get("alerts?rule_id=CS-012").json()
    assert result["total"] == 1 and result["items"][0]["event_ids"] == [2, 1]


def test_stix_export_and_atomic_failure(api):
    local = {
        "type": "domain",
        "value": "review.example",
        "source": "Private notes",
        "notes": "Private notes",
    }
    assert api.post("indicators", json=local).status_code == 200
    response = api.get("export/indicators?format=stix")
    assert response.status_code == 200 and "attachment" in response.headers["content-disposition"]
    assert "Private notes" not in response.text
    assert intelligence.stix_observables(response.json())[0]["value"] == "review.example"
    bundle = intelligence.stix_bundle([{"type": "domain", "value": "other.example"}, local])
    file = {"file": ("data.json", json.dumps(bundle).encode())}
    assert api.post("indicators/import", files=file).status_code == 409
    assert api.get("indicators").json()["total"] == 1


def test_sco_hash_expansion_and_bounds():
    bundle = intelligence.stix_bundle([dict(type="hash", value="1" * 64)])
    obj = bundle["objects"][0]
    obj["hashes"]["SHA-512"] = "2" * 128
    assert len(intelligence.stix_observables(bundle)) == 2
    with pytest.raises(ValueError):
        intelligence.stix_observables({**bundle, "objects": [obj] * 501})
    with pytest.raises(ValueError):
        intelligence.stix_observables({**bundle, "objects": [obj] * 1001})
    obj["hashes"]["Other"] = "unsupported"
    with pytest.raises(ValueError):
        intelligence.stix_observables(bundle)


def test_sigma_program_capacity():
    text = "title: Demo\nlogsource: {}\ndetection:\n" + "".join(
        f"  sig_{i}: {{host: demo}}\n" for i in range(12)
    )
    with pytest.raises(ValueError, match="Expanded condition"):
        engine.sigma(text + "  condition: " + " or ".join(["1 of sig_*"] * 7))


def test_yara_declaration_limit():
    def make_rule(n):
        declarations = " ".join(f'$n{i} = "TEST{i}"' for i in range(n))
        return "rule Boundary { strings: " + declarations + " condition: any of them }"

    assert analysis.static(b"TEST7", [analysis.yara_rule(make_rule(8))])["matches"] == ["Boundary"]
    with pytest.raises(ValueError):
        analysis.yara_rule(make_rule(9))


def test_tcp_initial_window_and_truncation_flags(monkeypatch):
    result = streams(frame(30, flags="S"), frame(2, b"prior"))[0]
    assert result["state"] == "ambiguous" and result["unique_bytes"] == 0
    monkeypatch.setattr(tcp, "MAX_STREAMS", 0)
    assert analysis.pcap(capture(frame(0, b"plain")))["truncated"]
