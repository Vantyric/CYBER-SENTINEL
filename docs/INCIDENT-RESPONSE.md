# Investigation workflow

1. Start at an open alert. Read the rule explanation, host and event IDs. Compare observed and imported times. Check data quality and account ownership independently.
2. Acknowledge or investigate. Record the owner and explanatory note. A severity change requires a reason. A false positive records a disposition without removing the observation.
3. Create a case with one or more alerts, or review an event from a saved hunt and record its ID directly. A linked alert has one case. An inconsistent reassignment fails atomically. Evidence IDs and receipt digests appear in the timeline.
4. Track Triage, Investigation, Containment Planning, Remediation Planning, Recovery and Closed as appropriate. The analyst chooses states and records decisions, tasks and lessons. There is no automatic external action or enforced approval sequence.
5. Verify evidence immediately before reporting. Save an incident report with a target ID to include the case references and receipt hashes. Review every export before sharing.

A time sequence alone cannot establish cause. Investigate source lag, clock drift, maintenance and independent corroboration. The [demo](portfolio/DEMO-WALKTHROUGH.md) gives an example with overlapping signals.
