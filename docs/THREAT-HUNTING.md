# From a hypothesis to a case

Write a narrow question, an observation that would support it and an alternative explanation. In a fresh training workspace try **Events → Filters**. Search for `host:auth-01 event_type:login_failed` and remove the hours filter. Compare UTC occurrence times with the source's import time. Use Save hunt to retain filters, title, notes and outcome. Check the underlying event list again before promotion.

A recognized field and value must match exactly. Bare words use substring matching and may scan many rows. Recognized fields include host, source, severity, event_type, username, source_ip, destination_ip, event_code, process_name, file_hash, domain and url. Combine up to 12 terms within 400 characters. A hunt stores criteria. A later run can return a different set. Capture an export plus an absolute start and end instant for comparison. Relative windows move. There is no automatic schedule, continuous collection, arbitrary SQL or system command interface.

Open Threat hunting, choose the saved search and select Run hunt. Compare a related alert's event IDs. Use Promote to case and supply only the reviewed event IDs. The server rechecks membership of the result set when creating the incident. If the selection has gone stale, reload and review it again. A research snapshot omits reverse incident references. Free-text notes are shared in this trust domain. Never put restricted case content in a hunt.

[Search implementation](../backend/search.py) · [Promotion](../backend/operations.py) · [Case tests](../tests/test_case_access.py) · [Reports](../tests/test_release_workflows.py)
