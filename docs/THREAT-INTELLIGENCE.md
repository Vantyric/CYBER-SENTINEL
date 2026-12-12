# Local intelligence

Store an IP, domain, URL or hash with source, confidence from 0 to 100, severity, tags, notes, status and optional zone-aware expiry. Use URLs without credentials, query or fragment. This service never dereferences a submitted URL. Only active, unexpired entries are eligible for CS-006. Run a rescan after changes. Rescans cover the latest 25,000 imported rows plus bounded expected-host context. Older matches are retained for investigation. Indicator detail shows up to 100 recent exact field matches, independent of eligibility.

CSV requires type, value and source. JSON accepts an array of records. Imports are atomic, bounded to 1 MiB and 1,000 records. A duplicate canonical value conflicts. Example for a fresh workspace

```csv
type,value,source,confidence,status
domain,exercise.example,Synthetic,60,active
ip,203.0.113.88,Synthetic,40,inactive
```

The [STIX 2.1](https://docs.oasis-open.org/cti/stix/v2.1/os/stix-v2.1-os.html) adapter accepts bundles containing only simple unmarked ipv4-addr, ipv6-addr, domain-name, url and file SHA-256 observable objects. It maps values into inactive local entries with zero initial confidence, retaining the supplied object ID as a reference. It rejects marked objects and unsupported types. It neither validates the complete specification nor handles indicator expressions, TAXII, trust, graph relationships or round-trip STIX export. Review sharing restrictions and provenance before import.
