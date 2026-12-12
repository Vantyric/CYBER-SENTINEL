# Security policy

This educational release targets a local, controlled workspace. Security fixes are considered on the current development branch. There is no guaranteed response window, enterprise assurance or long-term support promise.

## Reporting

Use the repository's **Security → Report a vulnerability** channel when available. If unavailable, ask the maintainer for a private contact method using a public issue containing only that request. Keep sensitive details private. Include the affected revision, role, expected permission boundary, impact and minimal safe reproduction using synthetic records. Remove passwords, cookies, user identifiers, machine paths, actual captures and evidence.

Do not probe public services, collect third-party data or test another user's system. Stop if a check could affect real users or data. For an exposed secret, revoke it at its issuer immediately and notify the owner privately.

## Running safely

- Bind to loopback. Use a dedicated data directory, a least-privileged operating system account, strong unique credentials and encrypted storage.
- Keep the lab separate from authorized operational data. Protect exports, evidence copies and backups as sensitive. Test restore in a disposable directory.
- Review every source before import. Use only harmless files and trusted rule authors. Resource bounds reduce risk but provide no adversarial isolation guarantee.
- Review the [threat model](docs/THREAT-MODEL.md) and [known limitations](docs/KNOWN-LIMITATIONS.md) before use. Recheck dependency advisories and test updates before applying them.
