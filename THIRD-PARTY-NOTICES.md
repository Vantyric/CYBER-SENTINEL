# Third-party notices and data register

The MIT grant covers the project's original source and original synthetic examples. The repository distributes no installed libraries, compiled application, browser binaries, container images or commercial threat feed. Installation retrieves dependencies separately. Review obligations for any redistributed combination, especially GPL and LGPL components. No blanket license clearance is implied.

[Dependency inventory](docs/DEPENDENCIES.csv) and [CycloneDX inventory](docs/sbom.cdx.json) cover the two package locks including development and platform variants. Generate with `uv run python scripts/inventory.py`. This inventory records package declarations, without transitive native library or base image analysis. Review actual distributions before shipping a binary.

| Component | Origin and terms | Use |
|---|---|---|
| evtx 0.17.0 | [MIT](https://pypi.org/project/evtx/0.17.0/) | Separately installed Rust-backed Python reader. Our six-record BinXML fixture is generated locally |
| Scapy | [GPL-2.0-only](https://github.com/secdev/scapy/blob/master/LICENSE) | Installed independently for packet parsing. A combined redistribution needs GPL review |
| Psycopg and binary wheel | [LGPL-3.0](https://www.psycopg.org/psycopg3/docs/) | Optional PostgreSQL connection |
| YARA Python | [Apache-2.0](https://github.com/VirusTotal/yara-python) | Isolated literal matcher |
| Inter and Noto Sans Arabic | [Inter](https://fontsource.org/fonts/inter) and [Noto Sans Arabic](https://fontsource.org/fonts/noto-sans-arabic), SIL OFL 1.1 | Local Fontsource packages |
| Lucide | [ISC and applicable Feather MIT notice](https://lucide.dev/license) | React icons. Shield is original |
| cryptography | [Project](https://cryptography.io/) · Apache-2.0 OR BSD-3-Clause | Ed25519 signing, verification and encrypted PKCS8 key serialization |
| React, Vite, FastAPI and SQLAlchemy | MIT, see package records | UI and application runtime |
| ATT&CK® | [MITRE terms](https://attack.mitre.org/resources/legal-and-branding/) | References to three IDs and names with original mapping explanations. No bundled knowledge base or endorsement |
| Sigma, ECS, STIX | Links in detection, decisions and intelligence documents | Original constrained adapters and examples. No imported vendor rules |
| Fixtures and screenshots | Original, generated with Codex assistance | Documentation ranges, locally generated lab records, application screenshots, safe plain text and synthetic capture bytes |

All sample observations are fictional. External research is summarized in [the comparison](docs/COMPETITIVE-ANALYSIS.md). No private user logs, source attachments, external branding or training credentials form part of the public materials.

### Windows reader limits

[pywin32 312](https://pypi.org/project/pywin32/312/) declares the Python Software Foundation license. It is installed only on Windows for resource-limited worker processes. No third-party binary, model weight or external training corpus is bundled. The [locked dependency register](docs/DEPENDENCIES.csv) and [CycloneDX inventory](docs/sbom.cdx.json) include platform-specific packages even on hosts that do not install them.
