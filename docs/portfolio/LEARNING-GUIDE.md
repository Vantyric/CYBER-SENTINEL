# Practical study plan

Work in a disposable clone and a dedicated synthetic database. Read the [project overview](PROJECT-OVERVIEW.md), install the locked dependencies and run the [interview demonstration](DEMO-WALKTHROUGH.md). Keep a local journal of predictions, changes, failed checks and measured outcomes. Never commit real incident data or account files.

## Session 1 · Reconstruct the sample case

Run `uv run python -m scripts.portfolio_check`. Sketch the six events on paper. Mark the three shared IDs in the overlap of the two findings. Trace the identities from the imported file through [the pipeline](../../backend/pipeline.py) to the incident report. Explain why a repeated file produces zero new rows.

**Check your understanding.** Close the code and name the occurrence, ingestion and alert creation clocks. Explain why an old log can create a current alert.

## Session 2 · Extend a parser

In [the parser tests](../../tests/test_parsers.py), add a JSON Lines example containing a synthetic vendor alias such as `lab_device`. Require it to populate the host only when the existing host field is absent. Include a second row with both fields and a third malformed line.

Run `uv run pytest tests/test_parsers.py` and inspect the expected failure. Make the smallest change to the host field selection in [parsers._record](../../backend/parsers.py). Rerun the test suite. Then design a separate format for a fictional training export. Give it an explicit format name, fixture, field mapping, size limit and UI selector. Document unsupported shapes.

**Acceptance.** The first row uses the alias, the second keeps the canonical host and the third increments the rejected count. Existing formats and redaction tests still pass.

## Session 3 · Author and test a detection

Read [the sample Sigma rule](../../sample-data/log-sigma.yml). Duplicate it locally with a new title and restrict the username to `trainee`. Validate with `uv run cyber-sentinel rule path/to/your-rule.yml`. Replace the path with your local filename. Use the preview in Detection rules before saving. The generator uses `lab-user`, so a trainee-only preview can correctly show zero.

Write a Python test using [test_fixture_to_alert_and_replay](../../tests/test_engine.py) as a guide. Compare the six-line SSH sample with an otherwise identical batch under a different synthetic account. Change one failure into a success and predict which rules still apply.

**Acceptance.** Explain five custom matches on the untouched fixture, zero custom matches for the other account and the separate behavior of each built-in rule. Repeat with reversed input order.

## Session 4 · Investigate and challenge a conclusion

Follow the [network exercise](../NETWORK-ANALYSIS.md). Compare the flow counts with the packet rows. Next open receipt.txt in the [forensics exercise](../DIGITAL-FORENSICS.md). Verify and document custody, then inspect the isolated tamper test in [the API suite](../../tests/test_api.py). Never modify an original evidence file.

**Acceptance.** Write a three-sentence handoff containing one verified observation, one plausible alternative explanation and one next action. Name a claim that the capture alone cannot support.

## Session 5 · Check access and presentation

Create a Viewer in the lab. Compare its visible controls with the server checks in [auth.py](../../backend/auth.py). Add a test for an unsupported state transition or a denied export. Change a label in English and Arabic, then run the frontend checks. Verify both directions at mobile width and repeat the main interaction with a keyboard.

```sh
uv run pytest tests/test_api.py
cd frontend
npm run lint
npm test
npm run build
```

**Acceptance.** Show a reproducible denied operation and an allowed counterpart. Explain why hiding a control alone cannot protect the data.

## Session 6 · Measure and present

Read [the benchmark protocol](../PERFORMANCE-BENCHMARK.md). Run the 1,000-row version with `uv run python -m scripts.benchmark --http --sizes 1000`. Compare the indexed host query, broad text scan and in-process HTTP timings. Change one workload factor at a time.

**Acceptance.** Give the [seven-minute demo](DEMO-WALKTHROUGH.md) without reading the reference answers. Describe one change you personally tested, its limitations and one unanswered question. Only then adapt [the CV wording](CV-DESCRIPTION.md) to reflect your own work.

## Modification lab

1. On a practice branch change only the synthetic generator to emit four failed Windows sign-ins and a success. Predict which of CS-001 and CS-002 will still fire. Add an assertion to a copy of the EVTX test and run `uv run pytest tests/test_evtx.py`. Explain the evidence IDs and the role of the threshold.
2. In a private temporary lab import the SSH fixture under the wrong format, retry it as SSH, then compare the attempt digest, counts and links. In a test change a byte and assert the retry gets 409. Consult [the regression suite](../../tests/test_professional.py).
3. Export an exercise receipt and preserve its checksum separately. Modify a copy of the receipt's owner and run the standalone verifier against that copy. Explain why an independent checksum matters if someone can rewrite both a record and its hash.
4. Extend a teaching hint in both languages in [learn.tsx](../../frontend/src/learn.tsx). Test narrow RTL and wide LTR navigation, then run the frontend lint, unit and build commands. Keep a before and after screenshot without credentials.
