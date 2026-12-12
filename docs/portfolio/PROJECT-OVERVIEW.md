# Cyber Sentinel | Project overview

**Owner and tools.** Vantyric defined the local teaching goal, selected the scope and accepted the license and release criteria. Codex and its parallel coding agents implemented changes, prepared documentation and ran the automated checks. Claim only personal work you performed. Demonstrate a grant and revocation, a verified external checkpoint and one training exercise. Explain [tested limits](../KNOWN-LIMITATIONS.md) and [performance results](../PERFORMANCE-BENCHMARK.md).

**Can a second analyst reconstruct why a sign-in was flagged?** This portfolio project follows a small piece of evidence from a local log file to a case report. It provides a bilingual workbench for SOC trainees, incident responders and interviewers who want to inspect the reasoning behind a finding.

## What to show

Import the [synthetic SSH fixture](../../sample-data/log-ssh.txt). Five failed attempts precede a success. One rule looks for the failure threshold and another examines the following sign-in. They overlap, so adding both to a case should yield six distinct events. A reviewer can inspect the conditions, identify shared evidence and compare the stored digest against the source.

The [recorded API run](../../benchmarks/portfolio-check.txt) shows the result on one temporary SQLite database. Reproduce it with `uv run python -m scripts.portfolio_check`. The [seven-minute demonstration](DEMO-WALKTHROUGH.md) covers the same workflow through the console.

## How the pieces fit

- **Investigation interface.** React, TypeScript and a Vite build provide English and Arabic navigation, dashboards, saved hunts, case details and local report exports.
- **Processing.** FastAPI routes validate sessions and apply role checks. Python parsers normalize selected exports, an in-process detector records reasons and event references, and SQLAlchemy persists the related rows.
- **Analysis.** Scapy decodes offline headers. Restricted YARA runs in a separate process. Evidence verification compares a stored copy against intake data. The training lab creates its own examples.
- **Engineering review.** Alembic migrations, Python tests, Vitest, Playwright scripts and repeatable benchmarks are available for inspection. Consult [test results](../TEST-RESULTS.md) for the platforms actually exercised.

## Honest scope

This is a single-workspace learning project developed with Codex assistance. It does not represent professional SOC employment, an independent audit or proof of proficiency. Detection rules express hypotheses. A stored hash cannot establish acquisition history, and an analyst must still decide what the observations mean. See [the skills matrix](SKILLS-MATRIX.md) for practice tasks and [the design references](../COMPETITIVE-ANALYSIS.md) for comparison with established projects.
