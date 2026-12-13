"""Offline captures built from documentation addresses, without a capture device."""

import json
import struct

import pytest
from scapy.layers.inet import IP, TCP, UDP
from scapy.layers.inet6 import IPv6
from scapy.utils import PcapNgWriter

from backend import analysis, pcapng


def block(kind, body, order="<"):
    length = 12 + len(body)
    return struct.pack(order + "II", kind, length) + body + struct.pack(order + "I", length)


def section(order="<", length=-1):
    return block(0x0A0D0D0A, struct.pack(order + "IHHq", 0x1A2B3C4D, 1, 0, length), order)


def interface(order="<", options=b"", link=101, snap=0):
    return block(1, struct.pack(order + "HHI", link, 0, snap) + options, order)


def frame(order="<", tick=1000000, number=0, payload=b"T", options=b""):
    size = len(payload)
    fields = struct.pack(order + "IIIII", number, tick >> 32, tick & 0xFFFFFFFF, size, size)
    return block(6, fields + payload + bytes(-size % 4) + options, order)


def option(code, value, order="<"):
    return struct.pack(order + "HH", code, len(value)) + value + bytes(-len(value) % 4)


@pytest.mark.parametrize(
    "ip",
    [
        IP(src="192.0.2.12", dst="198.51.100.4"),
        IPv6(src="2001:db8::1", dst="2001:db8::2"),
    ],
)
def test_real_writer_synthetic_records(tmp_path, ip):
    path = tmp_path / "fixture.pcapng"
    packet = ip / UDP(sport=5555, dport=9999) / b"DEMO"
    with PcapNgWriter(str(path)) as writer:
        writer.write(packet)
    result = analysis.pcap(path.read_bytes())
    assert result["capture_format"] == "PCAPNG" and result["protocols"] == {"UDP": 1}
    assert result["flows"][0]["source"] == ip.src
    assert "DEMO" not in json.dumps(result)


@pytest.mark.parametrize("order", ["<", ">"])
def test_interfaces_offsets_and_metadata(order):
    first = interface(
        order, option(9, b"\x09", order) + option(14, struct.pack(order + "q", -1), order)
    )
    second = interface(order, option(9, b"\x8a", order) + option(0, b"", order), link=1)
    ip = bytes(
        IPv6(src="2001:db8::1", dst="2001:db8::2")
        / TCP(sport=5555, dport=80)
        / b"GET /OMITTED HTTP/1.1\r\n\r\n"
    )
    records = first + second + block(10, b"OMITTED!", order)
    records += frame(order, 6_000_000_001, 0, ip, option(1, b"OMITTED", order))
    records += frame(order, 4 * 1024 + 512, 1, bytes(12) + b"\x86\xdd" + ip)
    capture = section(order, len(records)) + records
    result = analysis.pcap(capture)
    assert result["duration"] == 0.500000001 and result["packet_count"] == 2
    assert result["packets"][1]["timestamp"] == "1970-01-01T00:00:04.500000+00:00"
    assert [p["interface"] for p in result["packets"]] == [0, 1]
    assert result["protocols"] == {"HTTP": 2}
    for key in ("flows", "tcp_streams"):
        assert {p["interface"] for p in result[key]} == {0, 1}
    assert "OMITTED" not in json.dumps(result)
    assert analysis.static(capture, [])["type"] == "PCAPNG"


def test_sections_reset_local_ids_and_keep_unique_ordinals(api):
    body = b"".join(section(o) + interface(o) + frame(o) for o in ("<", ">"))
    reply = api.post("network", files={"file": ("training.pcapng", body)})
    assert reply.status_code == 200
    result = reply.json()
    assert result["capture_format"] == "PCAPNG"
    assert [item["interface"] for item in result["packets"]] == [0, 1]
    assert result["protocols"] == {"Other": 2}
    assert api.post("network", files={"file": ("short.pcapng", body[:-1])}).status_code == 422
    assert api.get("network").json()["total"] == 1


HEADER = section() + interface()
PACKET = frame()


@pytest.mark.parametrize(
    "body",
    [
        pcapng.MAGIC,
        section()[:8] + bytes(20),
        section(length=10) + interface(),
        section(length=-2),
        section(length=8) + section(),
        section(length=1024),
        section() + PACKET,
        section() + interface(link=999) + PACKET,
        section() + interface(link=228) + PACKET,
        section() + interface(link=229) + PACKET,
        section() + interface(snap=1) + frame(payload=b"too long"),
        section() + interface(options=option(9, b"")) + PACKET,
        section() + interface(options=option(9, b"\x06") * 2) + PACKET,
        section() + interface(options=option(14, struct.pack("<q", -2))) + PACKET,
        section() + interface(options=option(11, b"") * 129) + PACKET,
        section() + interface() * 65 + PACKET,
        HEADER,
        HEADER + frame(number=1),
        HEADER + frame(payload=b""),
        HEADER + frame(options=option(0, b"bad")),
        HEADER + frame(options=option(0, b"") + option(1, b"x")),
        HEADER + frame(options=struct.pack("<HH", 1, 100)),
        HEADER + frame(tick=2**64 - 1),
        HEADER + PACKET[:-1],
        HEADER + PACKET[:-4] + bytes(4),
        HEADER + PACKET + block(2, b""),
        HEADER + PACKET + block(3, b""),
        HEADER + block(6, b""),
        HEADER + block(1, b""),
        HEADER + PACKET + section() + PACKET,
        HEADER + struct.pack("<III", 6, 0, 0),
        HEADER + struct.pack("<III", 6, 13, 13),
    ],
    ids=lambda b: f"capture-{len(b)}",
)
def test_invalid_capture_fails_as_a_unit(body):
    with pytest.raises(ValueError, match="PCAPNG"):
        analysis.pcap(body)


def test_capture_boundaries():
    capture = section() + interface() * 64 + frame(number=63) * 10_000
    result = analysis.pcap(capture)
    assert (
        result["packet_count"] == 10_000 and len(result["packets"]) == 500 and result["truncated"]
    )
    with pytest.raises(ValueError, match="10,000"):
        analysis.pcap(capture + PACKET)
    with pytest.raises(ValueError, match="PCAPNG"):
        analysis.pcap(HEADER + PACKET + block(100, b"") * 19_998)
