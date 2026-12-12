"""Generate a deterministic, harmless EVTX file with inline BinXML elements."""

import argparse
import struct
import zlib
from pathlib import Path


def sample(codes=(4625, 4625, 4625, 4625, 4625, 4624)):
    fields = {"TargetUserName": "trainee", "IpAddress": "192.0.2.18"}
    return _encode("lab-win-01", [(code, 4, fields) for code in codes])


def account_sample():
    """A successful sign-in, account changes, a policy event and an unmapped code."""
    account = {"TargetUserName": "متدرّب"}
    return _encode(
        "lab-win-02",
        [
            (4624, 4, {**account, "IpAddress": "2001:0db8::11", "IpPort": "65535"}),
            (4720, 3, account),
            (4724, 2, account),
            (4738, 1, account),
            (4719, 3, {"SubjectUserName": "reviewer", "ProcessName": "lab-policy"}),
            (9999, 4, {"UnlistedField": "unretained-lab-text"}),
        ],
    )


def partial_sample():
    """Valid container with two invalid field values between two usable records."""
    return _encode(
        "lab-win-03",
        [
            (4625, 3, {"IpAddress": "::ffff:192.0.2.7"}),
            (4625, 3, {"IpAddress": "192.0.2.999"}),
            (4625, 3, {"IpPort": "65536"}),
            (4624, 4, {"TargetUserName": "student"}),
        ],
    )


def provider_sample():
    """Provider and channel collisions, offset timestamps and a missing event code."""
    audit = "Microsoft-Windows-Security-Auditing"
    name = {"TargetUserName": "ريم-Δ"}
    return _encode(
        "مختبر-04",
        [
            (4624, 4, {**name, "IpAddress": "2001:db8::12"}),
            (4738, 4, name),
            (
                4738,
                4,
                {
                    "SubjectUserName": "رغد",
                    "SourceIp": "192.0.2.37",
                    "SourcePort": "514",
                    "DestinationIp": "2001:db8::2",
                    "DestinationPort": "443",
                    "Image": "مختبر.exe",
                },
            ),
            (4719, 3, name),
            (4625, 2, name),
            (None, 4, name),
        ],
        metadata=[
            (audit, "Security", "2026-10-11T03:00:00.250000+03:00"),
            (audit, "Security", "2026-10-11T00:15:00.250000Z"),
            ("Lab-Inventory", "Application", None),
            (audit, "Application", None),
            ("Lab-Inventory", "Security", None),
            (audit, "Security", None),
        ],
    )


def _encode(host, records, *, metadata=None):
    if not records:
        raise ValueError("Supply at least one synthetic record")
    header = bytearray(4096)
    chunk = bytearray(65536)
    pos = 512

    def put(fmt, *xs):
        nonlocal pos
        struct.pack_into("<" + fmt, chunk, pos, *xs)
        pos += struct.calcsize("<" + fmt)

    def name(text):
        h = 0
        for c in text:
            h = (h * 65599 + ord(c)) % 65536
        slot = 128 + 4 * (h % 64)
        previous = struct.unpack_from("<I", chunk, slot)[0]
        put("I", pos + 4)
        struct.pack_into("<I", chunk, slot, pos)
        put("IHH", previous, h, len(text))
        put(str(2 * len(text) + 2) + "s", text.encode("utf-16-le"))

    def value(text):
        encoded = text.encode("utf-16-le")
        put("BBH", 5, 1, len(encoded) // 2)
        put(str(len(encoded)) + "s", encoded)

    def element(tag, children, attr=None, attribute_name="Name"):
        start = pos
        put("BI", 0x41 if attr else 1, 0)
        name(tag)
        if attr:
            loc = pos
            put("IB", 0, 6)
            name(attribute_name)
            value(attr)
            struct.pack_into("<I", chunk, loc, pos - loc - 4)
        put("B", 2)
        if isinstance(children, str):
            value(children)
        else:
            for row in children:
                element(*row)
        put("B", 4)
        struct.pack_into("<I", chunk, start + 1, pos - start - 5)

    for i, (code, level, fields) in enumerate(records, 1):
        offset = pos
        put("IIQQ", 0x2A2A, 0, i, 134361504000000000 + i * 10000000)
        put("BBBB", 15, 1, 1, 0)
        provider, channel, stamp = metadata[i - 1] if metadata else (None, "Security", None)
        system = []
        if provider:
            system.append(("Provider", [], provider))
        if code is not None:
            system.append(("EventID", str(code)))
        if stamp:
            system.append(("TimeCreated", [], stamp, "SystemTime"))
        system.extend(
            [
                ("EventRecordID", str(i)),
                ("Computer", host),
                ("Channel", channel),
                ("Level", str(level)),
            ]
        )
        element(
            "Event",
            [
                ("System", system),
                (
                    "EventData",
                    [("Data", text, key) for key, text in fields.items()],
                ),
            ],
        )
        put("B", 0)
        pos += (-(pos + 4)) % 8
        length = pos - offset + 4
        put("I", length)
        struct.pack_into("<I", chunk, offset + 4, length)
    struct.pack_into(
        "<8sQQQIIHHH", header, 0, b"ElfFile", 0, 0, len(records) + 1, 128, 0x30001, 4096, 1, 0
    )
    struct.pack_into("<I", header, 124, zlib.crc32(header[:120]))
    struct.pack_into(
        "<8sQQQQIIII",
        chunk,
        0,
        b"ElfChnk",
        1,
        len(records),
        1,
        len(records),
        128,
        offset,
        pos,
        zlib.crc32(chunk[512:pos]),
    )
    struct.pack_into("<I", chunk, 124, zlib.crc32(chunk[:120] + chunk[128:512]))
    return bytes(header + chunk)


if __name__ == "__main__":
    examples = {
        "login": sample,
        "account": account_sample,
        "partial": partial_sample,
        "provider": provider_sample,
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--profile", choices=examples, default="login")
    args = parser.parse_args()
    content = examples[args.profile]()
    with args.destination.open("xb") as out:
        out.write(content)
