"""All inputs are built in memory. No samples from hosts, networks or third parties."""

import json
import struct
import subprocess

import pytest
from scapy.layers.inet import IP, TCP, UDP
from scapy.layers.inet6 import IPv6

from backend import analysis as a


def capture(*frames, magic=0xA1B2C3D4, link=101, order=">", start=100, fraction=10):
    header = struct.pack(order + "IHHIIII", magic, 2, 4, 0, 0, 65535, link)
    return header + b"".join(
        struct.pack(order + "IIII", start - i, fraction, len(frame), len(frame)) + frame
        for i, frame in enumerate(frames)
    )


def test_offline_demo():
    buf = a.demo_pcap()
    out = a.pcap(buf)
    assert buf == a.demo_pcap()
    assert out["packet_count"] == 6
    assert out["flow_count"] == 4
    assert out["size"] == len(buf)
    assert sum(f["bytes"] for f in out["flows"]) == out["captured_bytes"]
    assert out["duration"] == 5
    assert out["bytes_per_second"] == out["captured_bytes"] / 5
    assert out["protocols"] == {"HTTP": 2, "DNS": 2, "TLS": 1, "TCP": 1}
    assert out["endpoints"]["192.0.2.10"] == 2
    assert out["packets"][0]["dns"] == "query type 1"
    assert out["packets"][1]["http"] == "GET"
    assert out["packets"][2]["tls"] == "record 3.3 type 22"
    assert not out["truncated"] and "example" not in json.dumps(out)


@pytest.mark.parametrize("order", ["<", ">"])
def test_nanoseconds_raw_capture_privacy_and_out_of_order(order):
    ip = IPv6(src="2001:db8::2", dst="2001:db8::1")
    h = b"GET /PRIVATE HTTP/1.1\r\nCookie: PRIVATE\r\n\r\n"
    frame = bytes(ip / TCP(sport=50942, dport=80) / h)
    second = bytes(ip / UDP(sport=50942, dport=3999) / b"PRIVATE")
    out = a.pcap(capture(frame, second, order=order, magic=0xA1B23C4D, fraction=222111999))
    assert out["duration"] == 1
    assert out["packets"][0]["timestamp"] == "1970-01-01T00:01:40.222111+00:00"
    assert out["packets"][1]["protocol"] == "UDP"
    assert out["packets"][0]["source"] == "2001:db8::2"
    assert "PRIVATE" not in json.dumps(out)


def test_protocol_fallback_and_vlan():
    ip = IP(src="192.0.2.12", dst="198.51.100.14")
    eth = bytes(12)
    vlan = eth + b"\x81\x00\x00\x00\x08\x00"
    frames = [
        eth + b"\x08\x06",
        eth + b"\xff\xff",
        vlan + bytes(ip / UDP(dport=9000)),
        vlan + bytes(IP(src=ip.src, dst=ip.dst, frag=1) / UDP(dport=9000)),
        vlan + bytes(IP(src=ip.src, dst=ip.dst, proto=1)),
    ]
    result = a.pcap(capture(*frames, link=1))
    assert result["protocols"] == {"ARP": 1, "Other": 1, "UDP": 1, "IPv4": 1, "ICMP": 1}
    assert result["packets"][3]["destination_port"] is None


def test_output_caps():
    record = struct.pack(">IIII", 1, 0, 1, 1) + b"\0"
    out = a.pcap(capture() + record * a.MAX_PACKETS)
    assert out["packet_count"] == a.MAX_PACKETS
    assert out["truncated"] and len(out["packets"]) == a.MAX_PREVIEW
    assert out["bytes_per_second"] is None
    with pytest.raises(ValueError, match="10,000"):
        a.pcap(capture() + record * (a.MAX_PACKETS + 1))


@pytest.mark.parametrize(
    "buf",
    [
        b"",
        b"hello",
        capture() + b"\0",
        capture(b"abcdef")[:-2],
        capture(link=999),
        capture(b""),
        capture(b"a", fraction=1000000),
        bytes(a.MAX_BYTES + 1),
    ],
    ids=[
        "empty",
        "garbage",
        "short-header",
        "short-body",
        "bad-link",
        "empty-record",
        "time",
        "too-large",
    ],
)
def test_bad_capture(buf):
    with pytest.raises(ValueError):
        a.pcap(buf)


def test_hashes_entropy_and_allowlist():
    hashes = a.hashes(b"abc")
    assert hashes["sha256"] == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert len(hashes["sha512"]) == 128
    assert len(hashes["sha1"]) == 40 and len(hashes["md5"]) == 32
    assert a.hashes(b"abd")["sha256"] != hashes["sha256"]
    assert a.static(b"x" * 2048, [])["entropy"] == 0
    out = a.static(bytes(range(256)) * 6, [])
    assert out["entropy"] == 8 and out["findings"]
    out = a.static(b"Copyright PRIVATE .text .text", [])
    assert out["strings"] == ["Copyright", ".text"]
    assert "PRIVATE" not in json.dumps(out)


@pytest.mark.parametrize(
    "buf,kind,key,expected",
    [
        (b"MZ" + bytes(58) + b"\x40\0\0\0PE\0\0\x64\x86\x08" + bytes(17), "PE", "sections", 8),
        (b"\x7fELF\x02\x01" + bytes(14), "ELF", "bits", 64),
        (b"\xcf\xfa\xed\xfe" + bytes(24), "Mach-O", "bits", 64),
    ],
)
def test_header_fields(buf, kind, key, expected):
    out = a.static(buf, [])
    assert out["type"] == kind and out["metadata"][key] == expected
    assert a.static(buf[:8], [])["type"] == "Unknown binary"


def test_yara_match_and_disabled():
    rule = a.yara_rule(a.MARKER)
    assert rule["title"] == "LabMarker"
    assert a.static(b"SENTINEL_TEST", [rule])["matches"] == ["LabMarker"]
    assert a.static(b"sentinel_test", [rule])["matches"] == []
    assert a.static(b"SENTINEL_TEST", [{**rule, "enabled": False}])["matches"] == []
    alt = a.yara_rule(a.MARKER.replace(" condition:", " nocase condition:"))
    assert alt["version"] != rule["version"]
    assert a.static(b"sentinel_test", [alt])["matches"] == ["LabMarker"]
    with pytest.raises(ValueError):
        a.static(b"a", [rule, rule])
    with pytest.raises(ValueError):
        a.static(b"a", [rule] * 33)


@pytest.mark.parametrize(
    "text",
    [
        'include "unused"\n' + a.MARKER,
        "rule Example { condition: true }",
        a.MARKER.replace("SENTINEL_TEST", "123"),
        a.MARKER.replace("SENTINEL_TEST", "a" * 129),
        a.MARKER.replace('"SENTINEL_TEST"', "/abcd/"),
        a.MARKER.replace("SENTINEL_TEST", r"test\x42"),
        a.MARKER.replace("$a }", "$b }"),
        a.MARKER * 2,
        "a" * 1025,
    ],
    ids=[
        "include",
        "constant",
        "short",
        "long",
        "regex",
        "escape",
        "unknown",
        "multiple",
        "oversize",
    ],
)
def test_restricted_yara(text):
    with pytest.raises(ValueError):
        a.yara_rule(text)


def test_worker_timeout(monkeypatch):
    def expired(*args, **kwargs):
        raise subprocess.TimeoutExpired("worker", 5)

    monkeypatch.setattr(a.subprocess, "run", expired)
    with pytest.raises(ValueError, match="timed out"):
        a.yara_rule(a.MARKER)
