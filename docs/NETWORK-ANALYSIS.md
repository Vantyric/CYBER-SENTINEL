# Offline capture analysis

Use only authorized copies. The analyzer reads supplied bytes in memory. It never opens a live capture, replays packets or requests name resolution. The synthetic demonstration uses documentation address ranges and an in-memory Ethernet stream.

## Reproduce the fixture

From the repository root after dependency installation, run

```sh
uv run python -c 'from backend.analysis import demo_pcap, pcap; print(pcap(demo_pcap()))'
uv run pytest tests/test_analysis.py
```

The fixture yields six frames, 408 captured bytes over five seconds, two DNS observations, two HTTP observations, one TLS record and one other TCP segment. There are four directional flows. The capture is synthetic and the records intentionally omit a complete session transcript.

## Reading results

[analysis.py](../backend/analysis.py) dispatches on the file signature and walks classic records or [PCAPNG blocks](../backend/pcapng.py) one at a time. Scapy decodes the IP and transport headers. The analyzer inspects only a small set of recognizable application fields. No raw packet data, URL paths, queries, DNS labels, cookies or authorization headers appear in the resulting packet rows.

| Output | Interpretation |
| --- | --- |
| capture_format | PCAP or PCAPNG on new results. Earlier saved records lack this field. |
| size, captured_bytes | Full file size versus sum of captured frame lengths. PCAP headers contribute only to the former. |
| duration, bytes_per_second | Maximum minus minimum frame time in seconds, even for out-of-order records. Zero span gives a null rate. |
| packets | First 500 records in capture order with UTC timestamps at microsecond precision. A nanosecond input retains that precision for duration calculation. |
| protocols | One best-effort label per frame. DNS, HTTP and TLS labels replace transport labels when recognized. |
| endpoints | Up to 100 IPs ranked by source and destination appearances combined. |
| flows | Up to 2,048 entries ranked by captured bytes, grouped by direction, ports and displayed protocol. A reversed pair is a separate entry. |
| tcp_streams | Up to 512 reconstructed directions, largest observed unique byte counts first. |
| truncated | At least one output list was limited. Totals use all accepted frames. |

## Bounded TCP reassembly

[The TCP accumulator](../backend/tcp.py) works from TCP segments regardless of the application label assigned to individual frames. It groups each direction by addresses and ports. A new SYN with a different starting number or after closure begins a new group for that tuple. An identical opening SYN during an open group is treated as a duplicate. The opposite direction has its own group. The lab fixture contains three directions, with the two HTTP segments forming one contiguous 37-byte observed range.

Sequence offsets follow the modular arithmetic described in [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html#section-3.4). SYN occupies one position. Only captured data bytes contribute to the byte total. Offsets are measured relative to the opening segment in a signed half-space. The analyzer sorts segments by offset, joins contiguous ranges and counts gaps without allocating missing space. The earlier starting offset wins an overlap, with capture order breaking ties. A conflict counts a repeated byte position whose observed value differs from the retained byte. This local convention cannot reconstruct the exact receiving host's overlap policy.

The report exposes metadata only. An in-memory prefix of up to 16 contiguous bytes can supply an allowlisted HTTP method or version, or a TLS record header hint, including a header split across segments. Missing bytes are never interpolated. Conflicts or ambiguous sequence ranges suppress stream inference. No reconstructed content, request targets, credential fields, cookies, raw sequence numbers or payload digests are returned. Evidence copies are handled separately.

| Metric | How to read it |
|---|---|
| segments, unique_bytes | Observed TCP segments including control packets, and data bytes counted once per covered position |
| overlap_bytes, conflicting_bytes | Repeated positions encountered, and the subset that differs |
| gap_count, missing_bytes | Number and total size of observed holes between ranges, including a known initial gap after a SYN |
| out_of_order | Payload segments starting before the largest earlier starting offset. Retransmission can contribute |
| opening_seen, closing_seen | SYN and FIN or RST observed in that direction |
| state | A warning for ambiguous offsets, conflict, gaps or clipped data, or a contiguous observed range or empty control traffic |
| tcp_stream_count, tcp_streams_truncated | Count before the 512-row display cap and whether that cap was applied |

A contiguous observation does not prove complete capture. Missing handshakes, mid-session starts, reordered connection setup, tuple reuse without an observed SYN, lost tails and spans beyond half the sequence space prevent reliable session reconstruction. IPv4 fragments, IPv6 extension chains and encrypted payloads are not reconstructed or decrypted. The implementation does not model ACKs, validate checksums or emulate a complete TCP endpoint.

Run `uv run pytest tests/test_pro_analysis.py -k "tcp or reassembly or overlap or gap or syn"` for local synthetic split headers, retransmissions, conflicts, gaps, wraparound, connection reuse and privacy checks.

## Format and privacy limits

- Classic PCAP 2.4 supports both byte orders and microsecond or nanosecond timestamps. Link types are Ethernet with at most one 802.1Q tag and raw IP. The separate PCAPNG profile is described below.
- Maximum 8 MiB per capture, 10,000 records, 256 KiB per record. Corrupt lengths and incomplete PCAP records reject the capture. Unknown or very short frames still count, usually as Other.
- IPv4 fragments and IPv6 extension chains are not reassembled. Basic DNS question type and direction over UDP port 53, HTTP method or response version and TLS record header hints are heuristic. A TLS record version does not establish the negotiated cryptographic version.
- IPs, ports and time patterns remain sensitive. Keep exports local. A protocol classification, contact or volume spike is a starting point for review. Confirm conclusions independently against the authorized original.

Design references include [Scapy documentation](https://scapy.readthedocs.io/en/latest/usage.html) and [Wireshark conversation statistics](https://www.wireshark.org/docs/wsug_html_chunked/ChStatConversations.html).


## PCAPNG 1.0 profile

Use the same **Network** upload or the local `cyber-sentinel pcap` command with an authorized copy. [The PCAPNG format draft](https://www.ietf.org/archive/id/draft-ietf-opsawg-pcapng-05.html) describes more options than this reader implements. The local profile requires at least one Enhanced Packet Block and checks the block envelope, declared section lengths, interface references, captured lengths and timestamp range. It handles both byte orders, including a byte-order change between sections. Each interface supplies its own decimal or binary clock resolution and signed seconds offset. The default resolution is microseconds. Time is rounded down to nanoseconds before duration calculation, with supported UTC years 1970–9999.

- Link types 1 (Ethernet), 101 (raw IP), 228 (IPv4) and 229 (IPv6) are accepted. The explicit IP version must match the frame.
- All sections together can have up to 64 interfaces, 20,000 blocks and 10,000 packets within the 8 MiB file limit. At most 128 options are examined per supported block. Malformed records, unknown link types, Simple Packet Blocks and obsolete Packet Blocks reject the upload as a whole. Other unparsed block bodies and non-clock option values are ignored.
- The zero-based `interface` ordinal follows interface declarations across the whole file. An interface ID reused in a later section gets a new ordinal. Packet previews, flows and TCP stream summaries include the ordinal. Directional flows and TCP state are independent across interfaces. Endpoint and protocol totals combine interfaces and can count the same observation twice when two sensors saw it. Clock agreement between sensors remains an operator assumption.
- [Synthetic checks](../tests/test_capture_ng.py) include a Scapy writer round trip for both IP versions, mixed sections, per-interface clocks, malformed lengths and API rejection without partial storage. Run `uv run --frozen python -m pytest -q tests/test_capture_ng.py`.

يقبل محلّل الشبكة نسخ PCAPNG المحلية ضمن هذا النطاق. راجع رقم الواجهة مع عنوان الطرف ووقت الرصد. قد يظهر الرصد نفسه على واجهتين، لذلك لا تساوِ بين مجموع الحزم وعدد الاتصالات المستقلة.
