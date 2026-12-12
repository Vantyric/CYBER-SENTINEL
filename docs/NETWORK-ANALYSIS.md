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

[analysis.py](../backend/analysis.py) checks the classic PCAP header and walks record lengths one at a time. Scapy decodes the IP and transport headers. The analyzer inspects only a small set of recognizable application fields. No raw packet data, URL paths, queries, DNS labels, cookies or authorization headers appear in the resulting packet rows.

| Output | Interpretation |
| --- | --- |
| size, captured_bytes | Full file size versus sum of captured frame lengths. PCAP headers contribute only to the former. |
| duration, bytes_per_second | Maximum minus minimum frame time in seconds, even for out-of-order records. Zero span gives a null rate. |
| packets | First 500 records in capture order with UTC timestamps at microsecond precision. A nanosecond input retains that precision for duration calculation. |
| protocols | One best-effort label per frame. DNS, HTTP and TLS labels replace transport labels when recognized. |
| endpoints | Up to 100 IPs ranked by source and destination appearances combined. |
| flows | Up to 2,048 entries ranked by captured bytes, grouped by direction, ports and displayed protocol. A reversed pair is a separate entry. |
| truncated | At least one of the three output lists was limited. Totals use all accepted frames. |

## Format and privacy limits

- Classic PCAP 2.4 only, both byte orders and microsecond or nanosecond timestamps. The supported link types are Ethernet with at most one 802.1Q tag and raw IP. PCAPNG is unsupported.
- Maximum 8 MiB per capture, 10,000 records, 256 KiB per record. Corrupt lengths and incomplete PCAP records reject the capture. Unknown or very short frames still count, usually as Other.
- IPv4 fragments and IPv6 extension chains are not reassembled. Basic DNS question type and direction over UDP port 53, HTTP method or response version and TLS record header hints are heuristic. A TLS record version does not establish the negotiated cryptographic version.
- IPs, ports and time patterns remain sensitive. Keep exports local. A protocol classification, contact or volume spike is a starting point for review. Confirm conclusions independently against the authorized original.

Design references include [Scapy documentation](https://scapy.readthedocs.io/en/latest/usage.html) and [Wireshark conversation statistics](https://www.wireshark.org/docs/wsug_html_chunked/ChStatConversations.html).
