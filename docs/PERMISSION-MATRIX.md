# Access matrix

A deployment is a single shared investigation workspace. Members can see ordinary events, alerts, cases, assets, hunts, rules, indicators, reviews and lab scenarios. Access to an object is workspace-wide within a permitted resource. There is no tenant or case isolation.

| Role | Allowed mutations beyond own session and password |
|---|---|
| Administrator | All implemented actions including user management, seed and rule import |
| SOC Analyst | Import logs, rescan, alerts, cases, hunts, assets, reports, PCAP, files and configuration reviews |
| Incident Responder | Cases, alerts, rescans, hunts, evidence, reports and reviews |
| Digital Forensics Analyst | Evidence, files, captures and reports |
| Threat Intelligence Analyst | Indicators, hunts and reports |
| Viewer | None |

Only administrators read user, import and audit resources. A Viewer also cannot read evidence, capture, file or report resources, including exports. Incident timelines can still reference evidence IDs and digests. All other roles share those investigation records. Treat membership as privileged. The OS operator controls the CLI and local data. Role changes revoke existing sessions. The administrator cannot change their own access through the user editor. See [server policy](../backend/auth.py) and [API tests](../tests/test_api.py).

Administrators and SOC Analysts can consult the shared attempts ledger. Live progress and retries require the originating account, even for an administrator. The older imports collection is restricted to administrators. Manifest reads require evidence read access. Case promotion requires write access to both hunts and incidents. An analyst with intelligence permissions alone cannot promote results.
