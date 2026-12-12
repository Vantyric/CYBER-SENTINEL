<p align="center"><img src="frontend/public/sentinel.svg" width="56" alt="Cyber Sentinel shield"></p>
<h1 align="center">CYBER SENTINEL</h1>
<p align="center">Local security operations, digital forensics and threat intelligence lab</p>
<p align="center"><a href="README.ar.md">العربية</a> · <a href="docs/portfolio/DEMO-WALKTHROUGH.md">Seven-minute demo</a> · <a href="docs/ARCHITECTURE.md">Architecture</a> · <a href="docs/TEST-RESULTS.md">Test evidence</a> · <a href="docs/KNOWN-LIMITATIONS.md">Limits</a></p>

Five failed sign-ins precede a successful one. Which records triggered each alert? Can a second analyst verify the evidence and reconstruct the review? This independent educational project follows that investigation from six local log lines to one case report. It was developed with Codex assistance.

**After RC3** · The main branch adds [two guided exercises](docs/AFTER-RC3.md), localized import errors, a [rule compatibility probe](benchmarks/follow-up/rules.json) and measured [short-page search changes](docs/PERFORMANCE-BENCHMARK.md). For the exact published build, use the [RC3 tag](https://github.com/Vantyric/CYBER-SENTINEL/tree/v1.0.0-rc.3).

![English dashboard with synthetic data](screenshots/overview.png)

## Reliability candidate · v1.0.0-rc.3

Imports now run as bounded local jobs. After the server accepts a file, close the monitor and return through **Settings → Import history → Follow import**. Cancellation rolls back the job's uncommitted records. An interrupted job can replay its verified saved input after restart. Upload progress and processing stages are displayed separately. See [the job lifecycle, storage limits and API](docs/RELIABLE-IMPORTS.md).

Late observations can enrich an existing alert and its linked case without replacing analyst decisions or saved reports. New regression checks cover cancellation, restart, uncertain transaction outcomes and evidence enrichment. The service still uses one database writer. Finish or cancel pending imports before an offline backup.

[Release downloads](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.0.0-rc.3) · [Upgrade and restore](docs/RESTORE-GUIDE.md) · [Arabic practice guide](docs/RC3-AR.md)

<p><img src="screenshots/import-offline.png" width="49%" alt="Offline import monitor with provisional counts"> <img src="screenshots/import-cancelled.png" width="49%" alt="Cancellation confirmed by the service"></p>

## Professional Edition · RC2 baseline

[Release and measurements](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.0.0-rc.2) · [Three visual reviews](benchmarks/ui-review.md) · [Practice exercises](docs/portfolio/LEARNING-GUIDE.md)

Import a [synthetic EVTX log](docs/SUPPORTED-LOG-FORMATS.md), track processing and retry failed imports. Review a saved hunt, turn selected observations into a case, then export a [portable custody receipt](docs/DIGITAL-FORENSICS.md). A fresh demo contains 2,625 observations, 86 alerts, seven cases and eleven evidence copies. Upgrading preserves existing lab cards. Use a fresh training directory to see the new exhibits.

## Quick start

Use Python 3.13, [uv](https://docs.astral.sh/uv/), Node.js 24 and npm. The first installation needs registry access. Subsequent analysis runs locally. The tested native path uses SQLite on Apple Silicon.

```sh
git clone https://github.com/Vantyric/CYBER-SENTINEL.git
cd CYBER-SENTINEL
uv sync --frozen
(cd frontend && npm ci && npm run build)
uv run cyber-sentinel init --username analyst --demo
uv run cyber-sentinel serve
```

Save the randomly generated credential privately when displayed. Sign in at [127.0.0.1:8765](http://127.0.0.1:8765). Change the password in Settings and sign in again. Initialization refuses an existing account database. For an empty workspace omit `--demo`. To start a separate training workspace set `SENTINEL_DATA` to a new private directory before both commands. Never mix real records with a lab. Use one local worker.

### Try an investigation

1. Import [log-ssh.txt](sample-data/log-ssh.txt) as SSH from Events. The first import produces two alerts with overlapping evidence. Replay the file and inspect the duplicate count.
2. Search for `host:lab-gateway` without a time filter. Compare the two sets of event IDs. Create an incident with both alert IDs and record a decision.
3. Attach the same authorized sample in Digital forensics. Verify the copy and compare the SHA-256. Create an incident report and check its references.

See the [browser walkthrough](docs/portfolio/DEMO-WALKTHROUGH.md), [code guide](docs/portfolio/CODE-WALKTHROUGH.md) or run `uv run python -m scripts.portfolio_check` to exercise the API in isolation.

## Inside the workspace

| Area | What to inspect |
|---|---|
| Operations | Database-backed activity buckets, open alerts, source distribution, incident states and registered assets |
| Detection | [Twelve built-in rules](docs/DETECTION-ENGINE.md), a restricted Sigma dialect, event-time windows, supporting event IDs and educational ATT&CK mappings |
| Investigation | Saved field searches, analyst decisions, timeline filters, case tasks, evidence digests and chained custody entries |
| Network and files | [Classic PCAP](docs/NETWORK-ANALYSIS.md) flow metadata and TCP interval reconstruction, file headers, entropy and a bounded multi-string YARA subprocess |
| Intelligence | Local indicator matching, CSV/JSON imports and [limited STIX 2.1 observables](docs/THREAT-INTELLIGENCE.md) |
| Learning | [Ten synthetic scenarios](docs/TRAINING-LAB.md), English and Arabic layouts, dark and light themes, on-demand descriptive statistics |
| Administration | Six server-enforced roles, local accounts, import history, audit verification, configuration reviews and offline SQLite and PostgreSQL backups |

<p><img src="screenshots/network-detail.png" width="49%" alt="Synthetic flows and packet timeline"> <img src="screenshots/arabic-light.png" width="49%" alt="Right-to-left Arabic dashboard"></p>

## Design

```mermaid
flowchart LR
  A[React and TypeScript] --> B[FastAPI and role checks]
  B --> H[Import attempts and progress]
  H --> C[Normalization and correlation]
  C --> I[Isolated EVTX reader]
  C --> D[(SQLite or PostgreSQL)]
  B --> E[Casework and reports]
  E --> D
  E --> F[Private evidence copies]
  B --> G[Offline Scapy and YARA]
```

A modular Python service serves the Vite production build. SQLAlchemy and Alembic manage relational links and JSON metadata. Read the [schema](docs/DATA-MODEL.md), [local API contract](docs/API-DOCUMENTATION.md), [supported inputs](docs/SUPPORTED-LOG-FORMATS.md) and [restore guide](docs/RESTORE-GUIDE.md).

### Optional Compose path

Docker Compose is supplied but was not run on the development Mac. PostgreSQL 17.12 was tested independently. On a new checkout with Docker installed, create a private .env file once.

```sh
(umask 077 && set -C && printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)" > .env)
docker compose up --build -d
docker compose exec app cyber-sentinel init --username analyst --demo
```

## Verification

```sh
uv run ruff check backend tests migrations scripts
uv run pytest -q --cov=backend
(cd frontend && npm run lint && npm test && npm run build)
uv run cyber-sentinel --help
```

The [RC3 checks](docs/TEST-RESULTS.md) on native macOS arm64 include 299 Python tests with 90% statement coverage, 29 Vitest tests and 10 Playwright scenarios across Chromium and WebKit. Two browser scenarios mock the job API. A separate Chromium drill exercised an actual job with a timed pause and browser disconnection. Both SQLite and PostgreSQL 17.12 passed recovery checks. See the [release](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.0.0-rc.3) for the final commit, CI and recovery artifacts.

## Boundaries and next work

Release candidate **v1.0.0-rc.3** targets an authorized local training workspace. There is no live interception, remote scanning, hosted service or automatic containment. Never upload private logs or credentials to this repository. Keep originals separately. A match needs analyst review. See the [threat model](docs/THREAT-MODEL.md), [security policy](SECURITY.md), [roadmap](docs/DEVELOPMENT-ROADMAP.md) and [contribution guide](CONTRIBUTING.md).

Original source is under [MIT](LICENSE). Dependencies retain [their own licenses](THIRD-PARTY-NOTICES.md). This Vantyric portfolio project is independent of similarly named products. Read the [reference review](docs/COMPETITIVE-ANALYSIS.md).
