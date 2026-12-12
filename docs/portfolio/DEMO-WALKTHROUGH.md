# Seven-minute demonstration | Two alerts, one case

Prepare a fresh local training workspace using the [lab guide](../TRAINING-LAB.md). Use a disposable administrator account to demonstrate all permissions. Keep account creation and credential entry off screen. The repository contains the [six-line fixture](../../sample-data/log-ssh.txt). Use it once per new workspace with the original built-in rules enabled. Leave custom rules until after the demonstration.

## 00:00–01:00 · Import

Open **Events → Import logs**, choose `sample-data/log-ssh.txt`, select `ssh` and import. Open the teaching hint, then the attempt history. Show the accepted, rejected and alert counts. In the [recorded run](../../benchmarks/portfolio-check.txt) six rows were accepted, none rejected and two alerts created. Import again to show six duplicates and zero new alerts. If the first attempt already reports duplicates, continue with the existing observations.

## 01:00–02:00 · Explain the observations

Clear the time and status filters. Search Events for `host:lab-gateway` and choose **Oldest first** under Filters. The file spans 09:00:00 through 09:00:49 UTC on 11 December 2026. Local display time can differ. Inspect the normalized username, source IP and import fingerprint. Show the fifth failure and the later success. The hypothesis is that the successful session needs confirmation.

## 02:00–03:10 · Compare rules

In **Alerts** search `host:lab-gateway`. Record the numeric alert IDs alongside their rule IDs. CS-001 links five failures and CS-002 links the last three qualifying failures and a success. Ask the reviewer how many distinct events support the two findings. The answer is six because three are shared. A legitimate user recovering access is one possible explanation.

## 03:10–04:20 · Build the case

Choose **Incidents → Create**. Enter **Synthetic SSH review**, select **Investigation**, add both numeric alert IDs separated by a comma and enter the tasks **Check time, Confirm with owner**. Open the new case. Compare the six event links with the two alert links. In **Update**, record the decision “Review session ownership before escalation.” Mark the clock task complete after checking the timestamps. Use the timeline to distinguish occurrence and ingestion times.

## 04:20–05:35 · Attach and verify

From the incident choose **Add evidence**. Select the same log and set **Source** to **Local training fixture**. Open the new copy in **Digital forensics**, choose **Verify** and compare the result and custody entry against a separate digest.

```sh
shasum -a 256 sample-data/log-ssh.txt
```

Download the custody manifest and run `python3 scripts/verify_evidence.py <downloaded-file> sample-data/log-ssh.txt` with its actual path. Explain how a separately kept checksum can detect replacement. Use the exact bytes you uploaded. A line-ending conversion can change the digest. Explain that the check only compares the current copy with intake. No real endpoint was contacted.

## 05:35–07:00 · Hand off

Return to the case and choose **Report**. Confirm that the resource is **incidents** and the target is the numeric case ID. Open the saved result in **Reports** and show its synthetic-data field, case references, evidence ID and digest. Use **Print / PDF** if a local copy is needed. Avoid sharing unrelated records through a broad export.

Close with this assessment. “The synthetic sequence crossed two review thresholds. Six distinct events support the case. We would ask the account owner to verify the session and review an independent access record before drawing a conclusion.”

### If the browser is unavailable

Run `uv run python -m scripts.portfolio_check` from the checkout. It calls the API in process with a new temporary database and random credentials. It checks duplicate suppression, case membership, evidence verification and the report digest. It leaves the presentation database untouched. This is an API demonstration only.
