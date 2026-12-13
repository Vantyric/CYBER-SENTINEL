# 1.1 defensive controls and scope

Use [OWASP ASVS 5](https://owasp.org/www-project-application-security-verification-standard/) and the [API Security Top 10](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) as design references. Case grants, authorization on related resources, logout-all and worker limits have local regression tests. [NIST CSF 2.0](https://www.nist.gov/cyberframework) and [SP 800-61r3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) inform responsibility, incident review and recovery exercises. These mappings confer no certification. The [ATT&CK version catalog](https://attack.mitre.org/resources/versions/) is separate from the small, educational tags in the lab.

The operator supplies a trust store, any revoked-key policy, independent latest reference and disk protection. User data stays outside the checkout. Inspect exports manually before sharing. Keep snapshots, credentials and signing keys private. [Signatures](SIGNING.md) and [retention](RETENTION.md) cover distinct decisions.

[Inventory](DEPENDENCIES.csv) and [SBOM](sbom.cdx.json) describe 243 component records, including platform and development dependencies. The lock review retained TypeScript 6.0.3 pending a separate compiler migration and evtx 0.17.0 pending cross-platform reader validation. No bundled third-party runtimes or trained weights. [Notices](../THIRD-PARTY-NOTICES.md) identify distribution considerations. Automatic dependency advisories, lint and secret scans describe the tested state only. No external assurance claim.

---

# Internal defensive review

Design references include OWASP guidance on [passwords](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), [sessions](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) and [uploads](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html). The settings checklist is inspired by [CIS Controls](https://www.cisecurity.org/controls/cis-controls-list). It compares supplied strings to local expectations. It cannot check the actual host or certify compliance.

The service uses Argon2id and random opaque sessions with hashed tokens in storage. Password changes revoke all sessions. The login cap is 30 requests per process per minute. A local user can temporarily exhaust the quota. Ordinary mutation bodies are limited to 64 KiB and multipart requests to 11 MiB including overhead. Application-specific file limits are smaller. Loopback startup disables access logging. Avoid shared reverse proxies and public hosting.

The integration suite verifies role restrictions, cross-origin refusal, failed credential changes, replay, rollback, storage failure, receipt integrity, modified bytes, altered custody prefixes, mismatched backups, CSV guards and escaped HTML. See [test evidence](TEST-RESULTS.md) and [issue register](../BUG-REGISTER.csv). The isolated worker tests exercise safe inputs and deadlines. There is no external penetration test or third-party audit.

A Gitleaks history scan flagged four identical source checksums in performance.json. Each value matched the SHA-256 of backend/auth.py at a31f2ae. The four exact commit, path, rule and line fingerprints are recorded in .gitleaksignore. No generic scanner rule was disabled. Dependency scans report only known advisories at the time of the run. Re-run scans after every dependency update.

Residual controls belong to the operator. The operator controls [signing keys](SIGNING.md) and [manual retention](RETENTION.md). There is no hosted key management, automatic deletion, MFA, signed external audit anchor, persistent rate-limit store or per-record tenancy. Database and evidence are unencrypted at the application layer. Keep backups outside the checkout. After a failed transaction the service checks for a committed reference before unlinking a new vault copy. An uncertain outcome preserves the file. A process crash can leave an orphaned file.

## Candidate regression review

The EVTX reader accepts bytes through stdin with time and output limits. The YARA subprocess restricts rule grammar. Both use native code and the worker account's OS privileges. A subprocess alone provides no complete sandbox. The synthetic PCAP tests check that reconstructed payloads and credential-like fields are absent from metadata. Progress requires an actor-bound token. The shared attempts resource exposes filenames only where recorded and should still be treated as sensitive. Test the [role boundaries](PERMISSION-MATRIX.md) after any change to the shared workspace model.

The [recovery drill](../benchmarks/postgres-recovery.json) checks integrity against local SHA-256 values, rejects tampering and omits sessions. The [portable receipt](DIGITAL-FORENSICS.md) supports verification against an independently stored checksum. It carries no digital signature. Keep protected records off the workstation.
