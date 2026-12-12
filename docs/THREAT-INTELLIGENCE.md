# Local intelligence

Store an IP, domain, URL or hash with source, confidence from 0 to 100, severity, tags, notes, status and optional zone-aware expiry. Use URLs without credentials, query or fragment. This service never dereferences a submitted URL. Only active, unexpired entries are eligible for CS-006. Run a rescan after changes. Rescans cover the latest 25,000 imported rows plus bounded expected-host context. Older matches are retained for investigation. Indicator detail shows up to 100 recent exact field matches, independent of eligibility.

CSV requires type, value and source. JSON accepts an array of records. Imports are atomic, bounded to 1 MiB and 1,000 records. A duplicate canonical value conflicts. Example for a fresh workspace

```csv
type,value,source,confidence,status
domain,exercise.example,Synthetic,60,active
ip,203.0.113.88,Synthetic,40,inactive
```

## Restricted STIX interchange

The adapter follows the [OASIS STIX 2.1 specification](https://docs.oasis-open.org/cti/stix/v2.1/os/stix-v2.1-os.html), particularly sections 2.9, 4.7, 6, 9 and 10. The implementation is original and includes no external intelligence collection. Use only observables you may store and share.

**Import.** Select a JSON bundle with up to 1,000 objects and at most 1,000 resulting values. Objects need the STIX 2.1 version and a matching type-prefixed UUID. The adapter supports individual IPv4 and IPv6 addresses, domain names, HTTP(S) URLs and file hashes. For a file with multiple supported hashes it creates one entry per hash. The accepted hash names are MD5, SHA-1, SHA-256 and SHA-512. Weak digests serve as comparison hints only. Marked objects, defanged fields, extensions, revoked objects, unsupported algorithms or mixed unsupported types reject the import. Invalid or duplicate values roll back the whole batch.

A STIX Indicator object may specify a single equality pattern on a supported observable. The pattern type must be `stix` and any supplied pattern version must be `2.1`. The adapter requires a UTC `valid_from` timestamp no later than import time and an optional later `valid_until` timestamp, each with a terminal Z and at most six fractional digits. It records the start in a note, preserves expiry and accepts integer confidence from 0–100. Compound expressions, temporal qualifiers, escapes, regular expressions, CIDR ranges and free-form pattern evaluation are outside this subset.

```json
{
  "type": "bundle",
  "id": "bundle--df28f7db-aee7-48dd-8b5a-ea989876aa87",
  "objects": [{
    "type": "indicator",
    "id": "indicator--cc82addd-6f4f-4290-9c9f-564cb866408b",
    "spec_version": "2.1",
    "created": "2026-01-01T00:00:00.000Z",
    "modified": "2026-01-01T00:00:00.000Z",
    "pattern_type": "stix",
    "pattern_version": "2.1",
    "pattern": "[domain-name:value = 'exercise.example']",
    "valid_from": "2026-01-01T00:00:00Z",
    "confidence": 60
  }]
}
```

All STIX-derived entries arrive **inactive** and reference the source object ID. Bare observables default to zero confidence. Review provenance, licensing and timing before activation. An expired entry remains ineligible even when active.

**Export.** `GET /api/v1/export/indicators?format=stix` returns a bundle of up to 200 filtered observable objects. Each object includes only its STIX type, version, ID and observable value or file hash. A fresh UUIDv4 identifies the bundle. A UUIDv5 derived from the canonical contributing string properties identifies each observable. Repeated exports preserve these observable IDs. They omit analyst notes, local identifiers, status, trust assertions, scores, expiry and references. Exporting a value still discloses it. Review every entry before sharing.

The adapter does not implement full schema validation, preservation of arbitrary metadata, exchange of relationships or TAXII. An exported observable cannot reconstruct the original Indicator. Exercise round trips and rejection behavior with `uv run pytest tests/test_pro_analysis.py -k "stix or sco"`.

The [local example matrix](../benchmarks/stable/rules.json) records ten STIX outcomes. Four examples verify a domain, IPv6 normalization, a file hash and an equality indicator through inactive import and observable export. Six refusals cover a marked object, a relationship, a compound expression, revocation, another version and an IP family mismatch. Running `uv run --frozen python -m scripts.rule_capabilities` prints the reason for each refusal. The parser rejects unsupported object types before trying to read their values. A successful round trip checks observable type and value only. See [the complete local comparison](DETECTION-ENGINE.md#compatibility-checks) for the Sigma and YARA examples.
