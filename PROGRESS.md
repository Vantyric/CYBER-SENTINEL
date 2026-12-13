# 1.1.0 · local educational workspace

Starting point [1.0.1](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.0.1). Deliver private setup, a guided case, offline formats, bounded replay, tested recovery, accessible documents and public source. [Scope and counts](docs/CLOSURE.md) · [Evidence](docs/TEST-RESULTS.md) · [Release changes](RELEASE-NOTES.md) · [Known limits](docs/KNOWN-LIMITATIONS.md). The following is historical planning context.

---

# Checkpoint 1 · Local foundation
Python 3.13 on ARM64 macOS. Docker unavailable. Next integrate and test the three module contracts.

## Checkpoint 2 · Local integration
Implemented versioned API, seed exercises, event-to-case links and evidence history. A local smoke run accepted 2,619 synthetic records and produced 82 alerts. Next exercise role boundaries, recovery and browser workflows.

## Checkpoint 3 · Tests and recovery
Completed offline CLI, SQLite snapshot and clean restore. Failed the first restore comparison when the destination journal had pending changes. After journal correction the integrity and tamper tests passed. Ran one million synthetic events in sequential batches. Browser review and publication checks follow.

## Checkpoint 4 · Candidate handoff
PostgreSQL 17.12, 150 Python tests, 3 Vitest tests and 6 Chromium/WebKit tests passed. Clean checkout c97498f rebuilt the same runtime and exercised the ten scenarios. The performance benchmark is bound to the earlier module digests recorded in its JSON. This source targets v1.0.0-rc.1. No application hosting is configured.

Use the external delivery receipt to check GitHub ownership, remote commit, tag, CI and bundle verification. These observations occur after committing this document. Initial Ubuntu CI passed all four jobs in run 48977335852. The additional Linux Compose browser check is recorded separately. Resume from the verified tag, run the commands in README, then work through docs/DEVELOPMENT-ROADMAP.md. The first outstanding items are a full Compose run and Firefox startup. Do not present the local security review as independent certification.

## Checkpoint 5 · Professional Edition
Branched from 5733ca06c65145ca1a28424ccbdb22bf40d6ddd6. Added a synthetic EVTX generator and worker, an attempt ledger, analysis extensions, PostgreSQL recovery, guided case exercises and a redesigned console. Retained RC1 artifacts. See the [verification record](docs/TEST-RESULTS.md) and [release assets](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.0.0-rc.2) for commit-specific results.

## Checkpoint 6 · Import and investigation reliability

Started from RC2 commit 501bcd52a5260c99043c42195e6c78d7531f6403 on development/reliable-imports. Implemented saved local import jobs, cancellation with rollback, replay after restart, guarded transaction acknowledgement handling, cumulative late evidence and pending-job backup refusal. Existing synchronous imports remain compatible. Added 42 Python and 17 frontend unit tests; local totals are 287 and 23 with 90% Python statement coverage. [Verification scope](docs/TEST-RESULTS.md) distinguishes the constrained local runtime from GitHub CI. [The behavior guide](docs/RELIABLE-IMPORTS.md) is the starting point for subsequent work.

This remains a local single-writer candidate. Mid-file checkpoints, broader correlation context, independently signed custody, native Mac Docker and manual screen-reader checks remain outside this change. The RC2 internal score of 88 is historical; this iteration has no invented replacement score or new throughput claim.

At handoff the integration had returned HTTP 403. No remote checks ran in that environment. Checkpoint 7 supersedes that publication status.

## Checkpoint 7 · Native validation and release gate

Verified all ten handoff checksums and restored development/reliable-imports at 716b4389e14a1d90cca67f8e74c7dab8f528aaea. All 179 source files matched the supplied ZIP. GitHub main was still 501bcd5 and the authenticated account had push access. Reproduced 287 Python and 23 Vitest passes on Apple Silicon without the Linux workaround.

Fixed premature cleanup, inaccurate token progress, invalid queue metadata and ambiguous browser acknowledgements. A new process exit test interrupts a temporary SQLite job before commit. Native PostgreSQL 17.12 now tests pending backup and restore refusal for each state. [Local preflight](docs/TEST-RESULTS.md) passed. The release gate requires all five PR jobs and a second run on main. The [external delivery receipt](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.0.0-rc.3) binds the resulting merge commit to both runs, the restored source, the release tag and checksums. Do not infer remote status from the local logs.

## Checkpoint 8 · Published RC3 and separate follow-up

[PR #1](https://github.com/Vantyric/CYBER-SENTINEL/pull/1) passed [its five jobs](https://github.com/Vantyric/CYBER-SENTINEL/actions/runs/48984637589) and merged at 2917308b356335d34691a107ace90fecd59e919a. The [main run](https://github.com/Vantyric/CYBER-SENTINEL/actions/runs/48985006095) passed all five jobs. Restored and rebuilt 189 tracked files at tree 6bebda20fa0fd1c371a761399b0fed3bb108ba77. All seven RC3 release assets matched their local digests. The branch development/rc3-follow-up starts from that release. It adds scoped localization, two synthetic profiles, replay boundary tests, a short-page search optimization and an executable capability report. See [priorities](docs/DEVELOPMENT-ROADMAP.md). The RC3 artifacts are unchanged.

## 1.0 local delivery

Started from 3a44299 on development/local-stable. Built in a separate clone. Preserved the prior working environment and published candidate history. [Closure ledger](docs/CLOSURE.md) and [test results](docs/TEST-RESULTS.md) distinguish measured scope from out-of-scope environments. Final Git and delivery checks are recorded in the matching release assets.
