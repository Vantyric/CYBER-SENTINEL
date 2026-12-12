# Import contract

Use only authorized, sanitized snapshots. Run `uv run pytest tests/test_parsers.py` for executable fixtures. The pure decoder in `backend/parsers.py` returns a list of accepted dictionaries and an error list without rejected content. The caller records import SHA-256, format, byte count, accepted and duplicate counts, rejected count, timings and up to 30 error descriptions.

RC3 adds [background import jobs](RELIABLE-IMPORTS.md). The Events dialog submits to `POST /api/v1/ingest/jobs` and follows the returned attempt after `202`; the synchronous `/api/v1/ingest` route remains available. Both use the decoder and format table below. A new job may wait for the single writer before acceptance. Reads and cancellation remain available during processing.

| Selector | Tested input | Limits or normalization |
|---|---|---|
| json | Single object or array | Malformed array syntax rejects the container. Invalid fields reject individual rows. |
| jsonl | One UTF-8 JSON object per line | Can continue past malformed lines and invalid UTF-8 rows. |
| csv | Comma-delimited header and rows | Quoted commas work. Multiline fields are unsupported. Use a unique, nonempty header with up to 256 columns. |
| syslog, linux | Yearless English month/day/time or ISO timestamp, host and message | Accept optional PRI and version 1 prefix. Only basic header extraction is implemented. |
| ssh | Syslog-formatted OpenSSH failed or accepted password, publickey or keyboard-interactive records | Requires username, IP and port. Other Linux system messages belong in linux/syslog. |
| apache, nginx | Common/combined access log shape | Retains client, time, method and status. Drops request target, user agent and referrer. |
| windows | Flat JSON with TimeCreated or SystemTime and EventID | 4624/4625 → success/failure, 4720/4724/4738 → account change, 4719 → security change. Standalone XML is unsupported. |
| evtx | Native Windows event log, also detected under auto | Isolated conversion to selected fields. The same Windows event code mapping applies. |
| firewall | Syslog with SRC, DST and optional SPT, DPT, PROTO | Extracts numeric ports and validated addresses. No vendor policy interpretation. |
| zeek | Tab-separated header beginning with #fields, or JSON | Unix ts, id.orig_h, id.resp_h, ports, orig_bytes, uid and selected metadata. |
| suricata | EVE JSON alerts | Signature, signature_id, addresses and ports. Priorities 1/2/3/4 map to high/medium/low/informational. |
| auto | Best-effort JSON/JSONL, recognized CSV headers, Zeek, web and syslog | Select explicitly if ambiguous. Web defaults to source web. |

## Time and identity

Supply timestamp, @timestamp, ts, time, TimeCreated, SystemTime or datetime. ISO timestamps with offsets convert to UTC. Offset-free timestamps assume UTC. Unix seconds and 13-digit milliseconds are accepted. RFC 3164-style timestamps assume the UTC ingestion year unless that would put the record more than a day ahead, in which case the previous year is used. Add explicit years before importing historical logs. Occurrence and ingestion times are separate ISO strings with microseconds. The schema borrows the idea of common fields across providers. It has no ECS or OCSF compatibility claim.

The local database allocates a row ID. An external event_id, RecordId, EventRecordID or uid is kept separately. The record fingerprint hashes source type, parsed UTC time and the canonical decoded object including its external ID. Repeated identical objects with IDs collapse. For records without IDs, each repeated occurrence inside the same batch has a deterministic ordinal, preserving repeated second-resolution messages on replay. Identical records split across separate files can still collapse. Add stable upstream identifiers where possible. Two distinct web requests with identical retained fields can also collide across files. The original batch SHA-256 remains the file-level reference.

## Limits and privacy

The decoder accepts up to 10 MiB and 20,000 records per batch. A 64 KiB limit applies to each line for line-oriented formats and to canonical record JSON. A maximum of 20,100 physical lines also bounds blank lines and comments for line-oriented input. Reject invalid addresses, out-of-range ports, malformed hash lengths, unrecognized severities and missing timestamps. Batch processing is in memory. Split large files before ingestion.

The background queue requires a nonempty file and permits up to eight pending jobs across the workspace, with a separate bounded saved-file quota. It saves the original uploaded bytes in a private directory before decoding. Those bytes are not encrypted or redacted by the queue. Confirm terminal completion or cancellation before offline backup; the supported snapshot format rejects pending jobs rather than omitting their required inputs. Recovery verifies SHA-256 and replays the entire file; it does not continue from an input offset.

The raw_event field contains a decoded, partially redacted representation. Keys indicating common secrets are masked recursively. Recognized inline assignments are truncated. Common HTTP(S) URLs lose queries, fragments and embedded credentials. This is best effort. Free text, paths, usernames, unusual field names and IPs may still carry sensitive information. Keep local data protected and minimize sensitive input before importing. The representation cannot reconstruct the original file. Preserve an authorized original separately when chain of custody matters.

Stage counters are provisional and differ from final accepted, duplicate and rejected counts. Partial results can commit valid rows despite rejected rows. Cancellation before commit rolls back that execution. An explicit retry of a failed, partial or cancelled attempt requires the same owner and identical bytes; the chosen format may change. An edited file is a new import. See [the job states and retry contract](RELIABLE-IMPORTS.md#state-stages-and-counts) before interpreting a disconnected browser as a failed job.

## Reproduce an EVTX import

Generate a new file outside the checkout with `uv run python -m scripts.synthetic_evtx ../lab.evtx`. In a fresh workspace choose Events → Import logs → evtx and select it. The generated BinXML contains five 4625 records followed by a 4624 record. Run `uv run pytest tests/test_evtx.py` for decoding and corruption cases. No vendor event corpus is distributed.

Two more profiles exercise different normalization paths. Generate each under a new name. The command refuses to overwrite an existing file.

```sh
uv run python -m scripts.synthetic_evtx ../account.evtx --profile account
uv run python -m scripts.synthetic_evtx ../partial.evtx --profile partial
```

* **login** is the default. Its original six-record file is byte-identical to the RC3 sample.
* **account** contains six records on lab-win-02. Look for an Arabic account name, normalized IPv6 address, port 65535, three account changes, a policy event and an unmapped event. With the default rules, compare CS-012 links to CS-004. The same successful sign-in precedes each of the three changes. CS-010 references the policy event. The unmapped code remains a generic log.
* **partial** is a valid container with one invalid address and one out-of-range port. On a fresh import expect two accepted records with external IDs 1 and 4, and two rejections at positions 2 and 3. Re-import to inspect duplicate detection. The mapped address on record 1 normalizes to 192.0.2.7.

The [regression suite](../tests/test_evtx.py) flips one bit in each of four seeded header positions and four seeded record positions per profile. These 24 bounded cases target checksum-covered bytes in single-chunk files. They do not estimate robustness against arbitrary corruption.

The [reader](../backend/evtx_worker.py) uses the evtx Python binding, checksum validation and a 12-second parent timeout. It limits converted output to 16 MiB and 20,000 records. System time, computer, channel, IDs, level and a short allowlist of account, address, port and process fields are candidates for normalization. Missing or unsupported fields may be lost. We tested an inline synthetic template, without exhaustive coverage of provider-specific templates, localization, multi-chunk logs or damaged-file recovery. No provider DLL loading, carved records or reconstruction of deleted activity. Use the full source as the authoritative exhibit.

See the [Microsoft event schema](https://learn.microsoft.com/en-us/windows/win32/wes/eventschema-schema) and [libevtx file layout notes](https://github.com/libyal/libevtx/blob/main/documentation/Windows%20XML%20Event%20Log%20%28EVTX%29.asciidoc).
