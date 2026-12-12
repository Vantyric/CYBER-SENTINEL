"""Sparse directional TCP reconstruction for bounded offline PCAP imports.

Payloads exist only in memory during analysis. No byte strings, hash of a
payload, free-form header values or TCP sequence numbers leave this module.
"""

import re
from collections import defaultdict
from dataclasses import dataclass, field

SPACE = 1 << 32
HALF = SPACE // 2
MAX_STREAMS = 512
MAX_EPOCHS = 10_000
HTTP_PREFIX = re.compile(rb"^(GET|POST|PUT|HEAD|OPTIONS|DELETE|PATCH|HTTP/1\.[01]) ")


def _classify(prefix):
    """Only finite protocol labels, even if the prefix includes private data."""
    if method := HTTP_PREFIX.match(prefix):
        return "HTTP", [method[1].decode("ascii")]
    if len(prefix) >= 5 and 20 <= prefix[0] <= 23 and prefix[1] == 3 and prefix[2] <= 4:
        return "TLS", [f"record 3.{prefix[2]} type {prefix[0]}"]
    return "TCP", []


@dataclass
class _Epoch:
    base: int
    syn: bool
    number: int
    closed: bool = False
    clipped: bool = False
    segments: int = 0
    highest_start: int | None = None
    out_of_order: int = 0
    chunks: list[tuple[int, bytes]] = field(default_factory=list, repr=False)

    def add(self, seq, body, closed, clipped):
        self.closed |= closed
        self.clipped |= clipped
        self.segments += 1
        if not body:
            return
        # Signed displacement around the first observed segment. Missing
        # intervals are counted arithmetically, never allocated or zero-filled.
        start = (seq - self.base + HALF) % SPACE - HALF
        if self.highest_start is not None and start < self.highest_start:
            self.out_of_order += 1
        else:
            self.highest_start = start
        self.chunks.append((start, body))

    def summarize(self, endpoints):
        source, destination, sport, dport = endpoints
        unique = gaps = missing = overlap = conflicts = 0
        ordered = sorted(self.chunks, key=lambda x: x[0])
        origin = 0 if self.syn or not ordered else ordered[0][0]
        run = bytearray()
        prefix = b""
        ambiguous = False
        for start, data in ordered:
            end = origin + len(run)
            if start < origin:
                # Older than the opening SYN or outside the supported window.
                ambiguous = True
                continue
            if start + len(data) - ordered[0][0] >= HALF:
                ambiguous = True
            if start > end:
                if not gaps:
                    prefix = bytes(run[:16])
                gaps += 1
                missing += start - end
                origin = start
                run.clear()
                end = start
            common = min(end - start, len(data))
            if common:
                left = start - origin
                existing = run[left : left + common]
                overlap += common
                conflicts += sum(a != b for a, b in zip(existing, data[:common]))
            # Lowest sequence offset wins an overlap. Capture order breaks ties.
            run.extend(data[common:])
            unique += len(data) - common
        if not gaps:
            prefix = bytes(run[:16])
        protocol, metadata = _classify(prefix) if not (ambiguous or conflicts) else ("TCP", [])
        state = (
            "ambiguous"
            if ambiguous
            else "conflict"
            if conflicts
            else "gaps"
            if gaps
            else "truncated"
            if self.clipped
            else "contiguous"
            if unique
            else "no payload"
        )
        return dict(
            source=source,
            destination=destination,
            source_port=sport,
            destination_port=dport,
            epoch=self.number,
            protocol=protocol,
            metadata=metadata,
            segments=self.segments,
            unique_bytes=unique,
            overlap_bytes=overlap,
            conflicting_bytes=conflicts,
            gap_count=gaps,
            missing_bytes=missing,
            out_of_order=self.out_of_order,
            opening_seen=self.syn,
            closing_seen=self.closed,
            truncated=self.clipped,
            state=state,
        )


class Streams:
    """Group each observed direction separately, with SYN-delimited reuse."""

    def __init__(self):
        self.epochs = defaultdict(list)
        self.count = 0

    def add(self, packet, tcp, data, clipped):
        endpoints = tuple(
            packet[k] for k in ("source", "destination", "source_port", "destination_port")
        )
        syn = bool(int(tcp.flags) & 2)
        closed = bool(int(tcp.flags) & 5)  # FIN or RST
        seq = (tcp.seq + int(syn)) % SPACE
        bucket = self.epochs[endpoints]
        if not bucket or (
            syn and (bucket[-1].closed or not bucket[-1].syn or bucket[-1].base != seq)
        ):
            if self.count >= MAX_EPOCHS:
                raise ValueError("Too many TCP streams")
            bucket.append(_Epoch(seq, syn, len(bucket) + 1))
            self.count += 1
        bucket[-1].add(seq, data, closed, clipped)

    def report(self):
        reports = [s.summarize(k) for k, bucket in self.epochs.items() for s in bucket]
        reports.sort(key=lambda r: -r["unique_bytes"])
        return {
            "tcp_stream_count": self.count,
            "tcp_streams": reports[:MAX_STREAMS],
            "tcp_streams_truncated": self.count > MAX_STREAMS,
        }
