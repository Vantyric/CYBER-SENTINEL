# Engineering challenges and evidence

The entries distinguish observed failures from design tradeoffs. Reproduce them on synthetic inputs in an isolated workspace.

## macOS worker limits

**Observed failure.** The initial YARA smoke check rejected the harmless marker. Running the worker separately isolated a `ValueError` while applying a Darwin data-segment limit. The OS reported an unlimited existing value yet rejected explicit lower limits during development.

**Change.** The [worker](../../backend/yara_worker.py) applies an address-space ceiling on Linux. On macOS it uses input limits, restricted rule syntax, CPU and wall-clock limits. Its parent passes bytes through stdin and receives only matching rule names.

**Evidence.** Run `uv run pytest tests/test_analysis.py -k 'yara or timeout'`. The suite checks matches, disabled rules, rejected syntax, duplicate names and the parent timeout path. A mocked timeout verifies error handling only. It cannot prove complete process isolation.

## Counting evidence once

**Observed condition.** In the [API replay](../../benchmarks/portfolio-check.txt), two findings reference five and four observations. Three of those IDs appear in both lists. Summing alert evidence counts would overstate the unique observations by half.

**Change.** [The case linker](../../backend/operations.py) takes the union of event references before creating relationship rows. [The exercise](../../scripts/portfolio_check.py) compares the resulting set with all six events returned by the host query. Importing the same six lines again produces six duplicates.

**Remaining limit.** An upstream source with no stable event ID can emit truly identical observations. A fingerprint implements a deduplication policy. The underlying real-world identity can remain uncertain.

## Preserving context in a bounded replay

**Tradeoff.** Reading the entire history at every import makes latency depend on unrelated old data. Reading only a new batch misses an earlier sign-in sequence. [The pipeline](../../backend/pipeline.py) includes selected prior authentication records and last observations for expected hosts, then sorts the selected data by event time.

**Evidence.** Inspect feedback from `uv run pytest tests/test_engine.py -k 'boundary or sequence or replay'` and compare the [local workload measurements](../PERFORMANCE-BENCHMARK.md). The benchmark separates an indexed lookup from a broad text scan. It does not measure sustained concurrent load.

**Remaining limit.** A late event can fall outside the selected history. A future implementation could persist per-group state and measure accuracy against long, shuffled sequences.

## Preventing accidental disclosure through derived data

**Review finding.** A role denied direct access to an evidence record could otherwise see information copied into a saved report. The [authorization function](../../backend/auth.py) restricts report access for Viewer. [The export cleaner](../../backend/search.py) recursively omits selected sensitive fields.

**Verification exercise.** In a private test workspace create a report as an administrator. Sign in as a Viewer and check the list, detail and export routes for a denial. Repeat with an authorized role and inspect remaining notes. Redaction does not remove every identifier automatically.
