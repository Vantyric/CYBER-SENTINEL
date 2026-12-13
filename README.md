<p align="center"><img src="frontend/public/sentinel.svg" width="72" alt="Cyber Sentinel"></p>
<h1 align="center">CYBER SENTINEL</h1>

[العربية](README.ar.md) · [Get v1.1.0](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.1.0) · [Download ZIP](https://github.com/Vantyric/CYBER-SENTINEL/releases/download/v1.1.0/CYBER-SENTINEL-ULTIMATE-SOURCE.zip) · [Watch the walkthrough](https://github.com/Vantyric/CYBER-SENTINEL/releases/download/v1.1.0/CYBER-SENTINEL-TOUR.webm) · [User guide](docs/USER-GUIDE.md) · [Developer guide](docs/DEVELOPER-GUIDE.md)

**Learn to review an alert, follow the evidence and explain a decision.** Five unsuccessful sign-ins precede a successful one. Six local records lead to two alerts and one case. Can you show a colleague exactly what the report was based on?

Vantyric's independent, Codex-assisted learning project gives students, instructors and analysts a private bilingual lab on their own computer. Start with 2,625 synthetic events, 86 alerts, seven cases and eleven exhibits, or choose an empty workspace. No vendor login, subscription or activation key.

![Overview showing the training workspace](screenshots/guide/en-overview.png)

## Start a lab

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and [Node.js 24 with npm](https://nodejs.org/en/download). The launcher uses Python 3.13 and locked dependencies. Allow internet access for the first installation.
2. [Download and check the ZIP](docs/DEPLOYMENT-GUIDE.md), extract it, then run `bash Start.command` in its folder on macOS or Linux. On Windows x64 use `.\Start.cmd` in PowerShell. Both install and build when required. To use Git on macOS or Linux instead, run

```sh
git clone --branch v1.1.0 https://github.com/Vantyric/CYBER-SENTINEL.git
cd CYBER-SENTINEL
bash Start.command
```

3. Enter a **new private folder** outside the code, or accept the default. Choose `en` or `ar`, `sqlite`, your own administrator name, a unique 15–128 character passphrase twice, then `2` for the course. Type `1` for empty. Keep training and personal work separate.
4. Once ready, open [the local app](http://127.0.0.1:8765) on that computer. Sign in, open Help and try the tour. Wait for imports before signing out and pressing Control+C. Restart with the same folder. For an occupied port use `bash Start.command --port 8790` and the printed link.

[Linux Docker Compose and PostgreSQL](docs/DEPLOYMENT-GUIDE.md#docker-compose-on-linux) · [Update and uninstall](docs/DEPLOYMENT-GUIDE.md#update-and-uninstall) · [Backup and recovery](docs/RESTORE-GUIDE.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)

## Your first case

In Events import [the six-line sample](sample-data/log-ssh.txt) as SSH. Repeat to see six duplicates. Search Alerts for `host:lab-gateway`, open both results and compare links. Make one incident and attach the sample in Evidence. Verify the copy. Generate a report and compare its digest with the copy. Read [the exercise](docs/portfolio/DEMO-WALKTHROUGH.md) or run [the automated check](scripts/portfolio_check.py).

| Start here | What you can do |
|---|---|
| Overview, Assets | Compare counts, first review and closure times, aging cases and host context. |
| Events, Alerts, Rules | Import [local records](docs/SUPPORTED-LOG-FORMATS.md), filter by time, inspect a [rule](docs/DETECTION-ENGINE.md) and [replay](docs/CORRELATION-ENGINE.md) a bounded history. |
| Incidents, Evidence, Reports | Control [case access](docs/PERMISSION-MATRIX.md), check custody and [signatures](docs/SIGNING.md), freeze a report and export local copies. |
| Hunts, Indicators | Save a [search](docs/THREAT-HUNTING.md) and review [indicator provenance](docs/THREAT-INTELLIGENCE.md). |
| Network, Files | Explore [PCAP and PCAPNG](docs/NETWORK-ANALYSIS.md) and inspect [static metadata](docs/STATIC-FILE-ANALYSIS.md) offline. |
| Training, Settings | Try [30 exercises](docs/TRAINING-LAB.md) with [checkpoints](docs/TRAINING-CHECKPOINTS.md), manage accounts, jobs and [retention](docs/RETENTION.md). |

![Evidence and review controls](screenshots/guide/en-evidence.png)

## Inside the project

```mermaid
flowchart LR
 Browser[React · عربي / English] -->|Loopback| API[FastAPI]
 API --> Cases[Events · Cases · Reports]
 API --> Queue[Import jobs]
 Queue --> Parse[Offline readers]
 Parse --> Rules[Rules and correlation]
 Rules --> DB[(SQLite or PostgreSQL)]
 Cases --> DB
 Cases --> Vault[Local evidence directory]
```

Python 3.13, FastAPI, Pydantic, SQLAlchemy and Alembic serve a React, TypeScript and Vite console. Read the [architecture](docs/ARCHITECTURE.md), [data model](docs/DATA-MODEL.md), [37 API operations](docs/API-DOCUMENTATION.md), [locked inventory](docs/DEPENDENCIES.csv) and [experimental offline anomaly ranking](docs/AI-ENGINE.md).

[Testing](docs/TEST-RESULTS.md) includes 512 Python tests, 49 console tests, browser journeys and a paired recovery exercise. On Apple Silicon, individual [million-row synthetic trials](docs/PERFORMANCE-BENCHMARK.md) measured 13,935 rows/s on SQLite and 17,730 on PostgreSQL. Results depend on the workload and hardware. See [CI](https://github.com/Vantyric/CYBER-SENTINEL/actions/workflows/ci.yml) for platform runs.

## Common questions

**Why does the link fail?** Start the local process first. GitHub hosts the source and documentation. Each machine runs its own private service.

**Which environments were exercised?** Apple Silicon locally, Linux including Compose in CI, and selected Windows installation and worker checks in CI. Native Windows desktop interaction, Intel Mac, WSL2, VoiceOver speech and Docker on Mac remain unverified.

**Can I expose this on the internet?** Keep it on loopback, one trusted workspace per process. Some records are shared. Protect the disk, backups and keys separately. [Limitations](docs/KNOWN-LIMITATIONS.md) include bounded parsing, manual retention and no field validation.

**Where do I report a problem?** Use a [synthetic reproduction](https://github.com/Vantyric/CYBER-SENTINEL/issues/new/choose) or the [private reporting route](SECURITY.md) for sensitive concerns. Review [contributing](CONTRIBUTING.md), [conduct](CODE_OF_CONDUCT.md), [roadmap](docs/DEVELOPMENT-ROADMAP.md), [release notes](RELEASE-NOTES.md) and [assessment](docs/QUALITY.md).

[MIT](LICENSE) covers the original code. Preserve the notice when distributing copies. [Third-party terms](THIRD-PARTY-NOTICES.md) apply to dependencies. Work on material you have permission to use.
