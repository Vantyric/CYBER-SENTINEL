"""Generate a deterministic, harmless EVTX file with inline BinXML elements."""

import struct
import zlib
from pathlib import Path


def sample(codes=(4625, 4625, 4625, 4625, 4625, 4624)):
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
        put("BBH", 5, 1, len(text))
        put(str(2 * len(text)) + "s", text.encode("utf-16-le"))

    def element(tag, children, attr=None):
        start = pos
        put("BI", 0x41 if attr else 1, 0)
        name(tag)
        if attr:
            loc = pos
            put("IB", 0, 6)
            name("Name")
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

    for i, code in enumerate(codes, 1):
        offset = pos
        put("IIQQ", 0x2A2A, 0, i, 134361504000000000 + i * 10000000)
        put("BBBB", 15, 1, 1, 0)
        element(
            "Event",
            [
                (
                    "System",
                    [
                        ("EventID", str(code)),
                        ("EventRecordID", str(i)),
                        ("Computer", "lab-win-01"),
                        ("Channel", "Security"),
                        ("Level", "4"),
                    ],
                ),
                (
                    "EventData",
                    [("Data", "trainee", "TargetUserName"), ("Data", "192.0.2.18", "IpAddress")],
                ),
            ],
        )
        put("B", 0)
        pos += (-(pos + 4)) % 8
        length = pos - offset + 4
        put("I", length)
        struct.pack_into("<I", chunk, offset + 4, length)
    struct.pack_into(
        "<8sQQQIIHHH", header, 0, b"ElfFile", 0, 0, len(codes) + 1, 128, 0x30001, 4096, 1, 0
    )
    struct.pack_into("<I", header, 124, zlib.crc32(header[:120]))
    struct.pack_into(
        "<8sQQQQIIII",
        chunk,
        0,
        b"ElfChnk",
        1,
        len(codes),
        1,
        len(codes),
        128,
        offset,
        pos,
        zlib.crc32(chunk[512:pos]),
    )
    struct.pack_into("<I", chunk, 124, zlib.crc32(chunk[:120] + chunk[128:512]))
    return bytes(header + chunk)


if __name__ == "__main__":
    import sys

    with Path(sys.argv[1]).open("xb") as out:
        out.write(sample())
