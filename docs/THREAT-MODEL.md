# Threat model and operational boundaries

Assets include session cookies, password hashes, case notes, third-party log content, uploaded evidence and exported reports. Trust the host operator, the selected database and one authorized team. Do not trust filenames, file contents, record fields, report viewers outside the team or rule definitions.

| Boundary | Failure to consider | Control and remaining exposure |
|---|---|---|
| Browser to service | Cross-site mutation, session reuse | Strict cookie, Origin and fetch metadata checks, loopback host allowlist, eight-hour expiry, revocation. Plain loopback HTTP is local only |
| User to records | Privilege misuse | Server-side permission checks and audit. [Case grants](PERMISSION-MATRIX.md) limit records and saved reports, while raw observations remain shared |
| Bytes to parser | Oversized content and unsafe instructions | Size limits, bounded grammar, offline transforms and YARA subprocess. No hardened sandbox for all native dependencies |
| Search to SQL | Untrusted filter expressions | Bound SQLAlchemy values and closed field names. Substrings can still cause scans |
| Evidence to storage | Path confusion, changed copy or broken history | Random private names, digests and chained entries. Use signed receipts with independent public keys and latest checkpoints to compare a potentially altered history |
| Report to recipient | Spreadsheet formula or private text | Quoted dangerous cells, escaped HTML and selected fields omitted. Manual review still required |
| Release to public | Sensitive files or third-party assets | Ignore rules, manual inventory, lockfiles and redacted history scan. No real capture, credential or evidence file is a release asset |

Keep the service private. Restrict access to the OS user and use encrypted storage. Preserve original evidence separately. Stop the service and preserve the workspace if integrity checks fail. Compare against a separately trusted manifest before restoring. Never execute submitted content.
