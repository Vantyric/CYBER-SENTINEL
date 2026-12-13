"""Narrow, in-memory PCAPNG 1.0 reader for offline enhanced packet records."""

import struct
from collections.abc import Iterator

MAGIC = b"\x0a\x0d\x0d\x0a"
BAD_BLOCK = "Invalid or unsupported PCAPNG block or timestamp"
MAX_INTERFACES = 64
MAX_BLOCKS = 20_000
NANO = 1_000_000_000


def _options(body: memoryview, order: str, start: int, *, interface=False) -> tuple[int, int]:
    """Validate the TLV envelope and retain only resolution and clock offset."""
    units = 1_000_000
    shift = 0
    found = set()
    count = 0
    while start < len(body):
        count += 1
        if count > 128 or len(body) - start < 4:
            raise ValueError(BAD_BLOCK)
        code, size = struct.unpack_from(order + "HH", body, start)
        start += 4
        end = start + ((size + 3) & ~3)
        if end > len(body) or (code == 0 and (size or end != len(body))):
            raise ValueError(BAD_BLOCK)
        if interface and code in (9, 14):
            if code in found or size != (1 if code == 9 else 8):
                raise ValueError(BAD_BLOCK)
            found.add(code)
            if code == 9:
                value = body[start]
                units = (2 if value & 128 else 10) ** (value & 127)
            else:
                (shift,) = struct.unpack_from(order + "q", body, start)
        start = end
    return units, shift


def records(data: bytes) -> Iterator[tuple[int, int, int, bytes]]:
    """Yield timestamp in ns, link type, global interface ordinal and frame.

    The caller bounds file size and packet count. Section boundaries reset
    interface IDs. Distinct interfaces must never share a TCP accumulator.
    """
    view = memoryview(data)
    offset = blocks = interface_count = 0
    order = None
    section_end = None
    interfaces = []
    found_packet = False
    while offset < len(view):
        blocks += 1
        if blocks > MAX_BLOCKS or len(view) - offset < 12:
            raise ValueError(BAD_BLOCK)
        section = view[offset : offset + 4] == MAGIC
        if section:
            if section_end is not None and offset != section_end:
                raise ValueError(BAD_BLOCK)
            order = {b"\x4d\x3c\x2b\x1a": "<", b"\x1a\x2b\x3c\x4d": ">"}.get(
                bytes(view[offset + 8 : offset + 12])
            )
        if not order:
            raise ValueError(BAD_BLOCK)
        kind, size = struct.unpack_from(order + "II", view, offset)
        end = offset + size
        if size < 12 or size % 4 or end > len(view):
            raise ValueError(BAD_BLOCK)
        if struct.unpack_from(order + "I", view, end - 4)[0] != size:
            raise ValueError(BAD_BLOCK)
        body = view[offset + 8 : end - 4]
        offset = end
        if section:
            if len(body) < 16:
                raise ValueError(BAD_BLOCK)
            major, minor, length = struct.unpack_from(order + "HHq", body, 4)
            if (major, minor) != (1, 0) or length < -1 or end + length > len(view):
                raise ValueError(BAD_BLOCK)
            section_end = None if length == -1 else end + length
            interfaces.clear()
            _options(body, order, 16)
        elif section_end is not None and end > section_end:
            raise ValueError(BAD_BLOCK)
        elif kind == 1:
            if len(body) < 8 or interface_count >= MAX_INTERFACES:
                raise ValueError(BAD_BLOCK)
            link, _, snaplen = struct.unpack_from(order + "HHI", body)
            if link not in (1, 101, 228, 229):
                raise ValueError(BAD_BLOCK)
            units, shift = _options(body, order, 8, interface=True)
            interfaces.append((link, snaplen or 262144, units, shift, interface_count))
            interface_count += 1
        elif kind in (2, 3):
            # Do not omit obsolete or timestamp-less packet blocks from totals.
            raise ValueError(BAD_BLOCK)
        elif kind == 6:
            if len(body) < 20:
                raise ValueError(BAD_BLOCK)
            iface, high, low, captured, wire = struct.unpack_from(order + "IIIII", body)
            if iface >= len(interfaces):
                raise ValueError(BAD_BLOCK)
            link, snaplen, units, shift, ordinal = interfaces[iface]
            if not 0 < captured <= min(snaplen, wire, len(body) - 20, 262144):
                raise ValueError(BAD_BLOCK)
            _options(body, order, 20 + ((captured + 3) & ~3))
            nanos = ((high << 32) | low) * NANO // units + shift * NANO
            if not 0 <= nanos < 253402300800 * NANO:  # UTC years 1970–9999
                raise ValueError(BAD_BLOCK)
            if (link == 228 and body[20] >> 4 != 4) or (link == 229 and body[20] >> 4 != 6):
                raise ValueError(BAD_BLOCK)
            found_packet = True
            yield nanos, link, ordinal, bytes(body[20 : 20 + captured])
        # Non-packet blocks are opaque. Never read secrets, names or comments.
    if not found_packet or (section_end is not None and offset != section_end):
        raise ValueError(BAD_BLOCK)
