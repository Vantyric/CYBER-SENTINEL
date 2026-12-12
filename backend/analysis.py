"""Offline analysis of authorized copies only. No application payloads are returned."""

import hashlib
import json
import math
import re
import struct
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from scapy.layers.inet import IP, TCP, UDP
from scapy.layers.inet6 import IPv6

MAX_BYTES = 8 * 1024**2
MAX_PACKETS = 10_000
MAX_FLOWS = 2_048
MAX_PREVIEW = 500
MARKER = 'rule LabMarker { strings: $a = "SENTINEL_TEST" condition: $a }'


def _bounded(data: bytes) -> None:
    if not isinstance(data, bytes) or not 1 <= len(data) <= MAX_BYTES:
        raise ValueError("Provide a nonempty file of up to 8 MiB")


def hashes(data: bytes) -> dict:
    """MD5 and SHA-1 exist only to compare old records."""
    return {
        name: hashlib.new(name, data, usedforsecurity=name not in ("md5", "sha1")).hexdigest()
        for name in ("sha256", "sha512", "md5", "sha1")
    }


def _match(sources: list[str], data: bytes) -> list[str]:
    if not sources:
        return []
    if len(sources) > 32 or any(not isinstance(s, str) or len(s) > 1024 for s in sources):
        raise ValueError("Use at most 32 literal YARA rules of up to 1024 characters each")
    worker = str(Path(__file__).resolve().with_name("yara_worker.py"))
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-B", worker],
            input=json.dumps(sources).encode() + b"\n" + data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=5,
            env={"LC_ALL": "C"},
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("YARA worker timed out") from exc
    if proc.returncode == 2:
        raise ValueError(
            "Unsupported YARA. Use one unique rule with a single 4–128 byte ASCII literal, optional nocase and its variable as the condition"
        )
    if proc.returncode:
        raise ValueError("YARA worker unavailable or resource limit reached")
    return json.loads(proc.stdout)


def yara_rule(text: str) -> dict:
    """Validate with the same engine and policy used at scan time."""
    _match([text], b"")
    name = text.split()[1].split("{")[0]
    digest = hashlib.sha256(text.encode()).hexdigest()
    return {
        "id": "yara-" + digest[:16],
        "title": name,
        "version": digest[:12],
        "source": "Local import",
        "license": "Unspecified",
        "definition": text,
        "description": "Literal YARA match for analyst review",
        "severity": "informational",
        "technique": "",
        "kind": "yara",
    }


def _identify(data: bytes) -> tuple[str, dict]:
    """Best-effort header identification. Never load, unpack or follow pointers out of bounds."""
    if data.startswith(b"MZ") and len(data) >= 64:
        offset = int.from_bytes(data[60:64], "little")
        if 64 <= offset <= len(data) - 24 and data[offset : offset + 4] == b"PE\0\0":
            cpu, sections = struct.unpack_from("<HH", data, offset + 4)
            return "PE", {"machine": hex(cpu), "sections": sections}
    if data.startswith(b"\x7fELF") and len(data) >= 20 and data[4] in (1, 2) and data[5] in (1, 2):
        cpu = int.from_bytes(data[18:20], "little" if data[5] == 1 else "big")
        return "ELF", {"bits": data[4] * 32, "machine": hex(cpu)}
    magics = {b"\xce\xfa\xed\xfe": 32, b"\xcf\xfa\xed\xfe": 64}
    if data[:4] in magics and len(data) >= 28:
        cpu, subtype, kind, commands = struct.unpack_from("<IIII", data, 4)
        return "Mach-O", {
            "bits": magics[data[:4]],
            "machine": hex(cpu),
            "subtype": subtype,
            "file_type": kind,
            "commands": commands,
        }
    for magic, kind in (
        (b"%PDF-", "PDF"),
        (b"PK\x03\x04", "ZIP"),
        (b"\x89PNG\r\n\x1a\n", "PNG"),
        (b"\xff\xd8\xff", "JPEG"),
        (b"\x1f\x8b", "gzip"),
    ):
        if data.startswith(magic):
            return kind, {}
    if data[:4] in PCAP_MAGIC:
        return "PCAP", {}
    if data.isascii() and not re.search(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", data):
        return "ASCII text", {}
    return "Unknown binary", {}


def static(data: bytes, rules: list[dict]) -> dict:
    _bounded(data)
    matches = _match([r.get("definition") for r in rules if r.get("enabled", True)], data)
    entropy = -sum(p * math.log2(p) for n in Counter(data).values() if (p := n / len(data)))
    kind, metadata = _identify(data)
    # Avoid displaying arbitrary printable content (credentials, personal data).
    words = re.findall(
        rb"(?<![\w.])(?:SENTINEL_TEST|CYBER_SENTINEL|Copyright|License|\.text|\.data|\.rodata|\.rdata|\.bss|\.rsrc|\.symtab|\.dynstr|\.strtab|\.debug_info|\.shstrtab)(?!\w)",
        data[:262144],
    )
    findings = []
    if entropy >= 7.5 and len(data) >= 1024:
        findings.append("High byte diversity. Compressed data can also produce this result.")
    if matches:
        findings.append("Review matching literal rules. A match alone does not classify the file.")
    return {
        **hashes(data),
        "size": len(data),
        "type": kind,
        "metadata": metadata,
        "entropy": round(abs(entropy), 4),
        "strings": list(dict.fromkeys(w.decode("ascii") for w in words))[:16],
        "matches": matches,
        "findings": findings,
    }


PCAP_MAGIC = {
    b"\xd4\xc3\xb2\xa1": ("<", 1_000_000),
    b"\xa1\xb2\xc3\xd4": (">", 1_000_000),
    b"\x4d\x3c\xb2\xa1": ("<", 1_000_000_000),
    b"\xa1\xb2\x3c\x4d": (">", 1_000_000_000),
}


def _metadata(body: bytes, packet: dict) -> None:
    ports = (packet["source_port"], packet["destination_port"])
    if packet["protocol"] == "UDP" and 53 in ports and len(body) >= 17:
        # No DNS names. Even leftmost labels can include sensitive user data.
        _, flags, count = struct.unpack_from(">HHH", body)
        if count and (end := body.find(b"\0", 12, 268)) >= 12 and end + 5 <= len(body):
            qtype = int.from_bytes(body[end + 1 : end + 3], "big")
            direction = "response" if flags & 0x8000 else "query"
            packet.update(protocol="DNS", dns=f"{direction} type {qtype}")
    if packet["protocol"] == "TCP":
        if method := re.match(rb"(GET|POST|PUT|HEAD|OPTIONS|DELETE|PATCH|HTTP/1\.[01]) ", body):
            packet.update(protocol="HTTP", http=method[1].decode("ascii"))
        elif len(body) >= 5 and 20 <= body[0] <= 23 and body[1] == 3 and body[2] <= 4:
            packet.update(protocol="TLS", tls=f"record 3.{body[2]} type {body[0]}")


def _frame(frame: bytes, link: int) -> dict:
    # Limit Scapy dissection to fixed headers so arbitrary protocols cannot
    # trigger recursive payload parsing. Never resolve names or replay traffic.
    packet = {
        "source": "",
        "destination": "",
        "source_port": None,
        "destination_port": None,
        "protocol": "Other",
    }
    if link == 1:
        if len(frame) < 14:
            return packet
        etype, frame = frame[12:14], frame[14:]
        if etype == b"\x81\x00" and len(frame) >= 4:
            etype, frame = frame[2:4], frame[4:]
        if etype == b"\x08\x06":
            packet.update(protocol="ARP")
            return packet
        if etype not in (b"\x08\x00", b"\x86\xdd"):
            return packet
    if len(frame) >= 20 and frame[0] >> 4 == 4:
        hlen = (frame[0] & 15) * 4
        if not 20 <= hlen <= len(frame):
            return packet
        ipv4 = IP(frame[:20])
        packet.update(source=ipv4.src, destination=ipv4.dst, protocol="IPv4")
        if ipv4.frag or int(ipv4.flags) & 1:
            return packet
        proto, segment = ipv4.proto, frame[hlen : ipv4.len]
    elif len(frame) >= 40 and frame[0] >> 4 == 6:
        ipv6 = IPv6(frame[:40])
        packet.update(source=ipv6.src, destination=ipv6.dst, protocol="IPv6")
        proto, segment = ipv6.nh, frame[40 : 40 + ipv6.plen]
    else:
        return packet
    if proto in (1, 58):
        packet.update(protocol="ICMP" if proto == 1 else "ICMPv6")
    elif proto == 6 and len(segment) >= 20:
        offset = (segment[12] >> 4) * 4
        if 20 <= offset <= len(segment):
            tcp = TCP(segment[:20])
            packet.update(protocol="TCP", source_port=tcp.sport, destination_port=tcp.dport)
            _metadata(segment[offset:], packet)
    elif proto == 17 and len(segment) >= 8:
        udp = UDP(segment[:8])
        packet.update(protocol="UDP", source_port=udp.sport, destination_port=udp.dport)
        _metadata(segment[8 : udp.len], packet)
    return packet


def pcap(data: bytes) -> dict:
    """Read bounded classic PCAP records incrementally. Reject partial records."""
    _bounded(data)
    if len(data) < 24 or data[:4] not in PCAP_MAGIC:
        raise ValueError("Expected a classic PCAP capture")
    order, unit = PCAP_MAGIC[data[:4]]
    major, minor, _, _, snaplen, link = struct.unpack_from(order + "HHIIII", data, 4)
    if (major, minor) != (2, 4) or link not in (1, 101) or not snaplen:
        raise ValueError("Only classic PCAP 2.4 Ethernet and raw IP are supported")
    offset = 24
    packets, flows, endpoints, protocols = [], {}, Counter(), Counter()
    count = captured = 0
    first = last = None
    while offset < len(data):
        if count >= MAX_PACKETS:
            raise ValueError("Capture exceeds 10,000 packets")
        if offset + 16 > len(data):
            raise ValueError("Incomplete PCAP record")
        sec, subsec, size, wire = struct.unpack_from(order + "IIII", data, offset)
        offset += 16
        if subsec >= unit or not 0 < size <= min(snaplen, wire, len(data) - offset, 262144):
            raise ValueError("Invalid PCAP length or time")
        packet = _frame(data[offset : offset + size], link)
        offset += size
        count += 1
        captured += size
        ts = sec * unit + subsec
        first = ts if first is None else min(first, ts)
        last = ts if last is None else max(last, ts)
        protocols[packet["protocol"]] += 1
        if packet["source"]:
            endpoints.update((packet["source"], packet["destination"]))
            fields = {
                k: packet[k]
                for k in ("source", "destination", "source_port", "destination_port", "protocol")
            }
            key = tuple(fields.values())
            flow = flows.setdefault(key, {**fields, "packets": 0, "bytes": 0})
            flow["packets"] += 1
            flow["bytes"] += size
        if count <= MAX_PREVIEW:
            timestamp = datetime.fromtimestamp(sec, UTC).replace(
                microsecond=subsec * 1000000 // unit
            )
            packets.append(
                {**packet, "number": count, "timestamp": timestamp.isoformat(), "size": size}
            )
    duration = (last - first) / unit if count else 0
    return {
        "size": len(data),
        "packet_count": count,
        "duration": duration,
        "captured_bytes": captured,
        "bytes_per_second": round(captured / duration, 3) if duration else None,
        "protocols": dict(protocols),
        "endpoints": dict(endpoints.most_common(100)),
        "flows": sorted(flows.values(), key=lambda f: -f["bytes"])[:MAX_FLOWS],
        "flow_count": len(flows),
        "packets": packets,
        "truncated": count > MAX_PREVIEW or len(flows) > MAX_FLOWS or len(endpoints) > 100,
    }


def demo_pcap() -> bytes:
    """Fixed synthetic Ethernet records, never sent. Addresses are reserved for documentation."""
    header = struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    records = []
    dns = b"\x00\x01\x01\x00\x00\x01" + bytes(6) + b"\x03lab\x07example\x00\x00\x01\x00\x01"
    for i, (port, body) in enumerate(
        [
            (53, dns),
            (80, b"GET / HTTP/1.1\r\n\r\n"),
            (443, b"\x16\x03\x03\x00\x01\x01"),
            (53, dns),
            (80, b"HEAD / HTTP/1.1\r\n\r\n"),
            (8443, b"fixture"),
        ]
    ):
        src = f"192.0.2.{10 + i % 3}"
        ip = IP(src=src, dst=f"198.51.100.{port % 11 + 1}")
        transport = UDP if port == 53 else TCP
        frame = (
            bytes(12) + b"\x08\x00" + bytes(ip / transport(sport=50000 + i % 3, dport=port) / body)
        )
        records.append(struct.pack("<IIII", 1735689600 + i, 0, len(frame), len(frame)) + frame)
    return header + b"".join(records)
