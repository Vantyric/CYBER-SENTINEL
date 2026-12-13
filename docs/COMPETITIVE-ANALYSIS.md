# Design references and realistic boundaries

Updated 13 December 2026. This is a review of public documentation and specifications. No enterprise installation, comparative accuracy measurement or vendor endorsement is implied. Each link leads to a primary project source. The middle column describes a lesson applied to the design. The right column describes where the local lab stops.

| Reference | Design lesson | Scope in this release |
| --- | --- | --- |
| [Wazuh · data analysis](https://documentation.wazuh.com/current/user-manual/ruleset/index.html) | Decode heterogeneous records before matching rules. Exercise both stages on a known log. | Wazuh JSON alert imports with fixtures, no endpoint fleet or streaming decoders. |
| [Security Onion · Alerts](https://docs.securityonion.net/en/2.4/alerts.html) | Enable a pivot from an aggregate alert to its supporting records. | Stored event IDs, bounded investigations and uploaded captures. No sensor orchestration. |
| [Elastic Security · detections](https://www.elastic.co/docs/solutions/security/detect-and-alert) | Separate rule criteria from generated findings and make correlation explainable. | Local rule evaluation without a distributed search cluster. |
| [Splunk Enterprise Security · analyst queue](https://help.splunk.com/en/splunk-enterprise-security-8/administer/8.4/mission-control/manage-analyst-workflows-using-the-analyst-queue-in-splunk-enterprise-security) | Track responsibility and finding state separately. | A team shares one workspace. No enterprise queue routing or SLA engine. |
| [Microsoft Sentinel · incident investigation](https://learn.microsoft.com/en-us/azure/sentinel/incident-investigation) | Put evidence and investigation history in the context of a case. | Manual decisions, no tenant integrations or automated remediation. |
| [IBM QRadar · offense investigation](https://www.ibm.com/docs/en/qsip/7.6.0?topic=offenses-offense-investigation) | Let a reviewer open the events contributing to a finding. | Manual local case and rule links without a managed offense queue. |
| [TheHive · tasks](https://docs.strangebee.com/thehive/user-guides/analyst-corner/tasks/about-tasks/) | Break case work into reviewable tasks and record results. | A lightweight case checklist with local records. No inter-organization case sharing. |
| [Cortex · analyzers](https://github.com/TheHive-Project/Cortex) | Use a bounded input and a structured result per observable. | Offline analysis, no uploaded samples sent to third-party enrichers. |
| [MISP · correlation](https://github.com/MISP/MISP) | Connect indicator attributes to observations while preserving provenance. | Explicit imported indicators, no automatic feed synchronization or community trust model. |
| [OpenCTI · knowledge exploration](https://filigran.io/docs/opencti/use/explore/) | Make a relationship inspectable before drawing a conclusion. | Local indicator matches with no graph inference or attribution. |
| [Velociraptor · artifact collection](https://docs.velociraptor.app/docs/overview/) | Begin evidence review with a question and identify the artifact that could answer it. | An analyst supplies a copy. No endpoint collection, agent or remote query language. |
| [Zeek · conn.log](https://docs.zeek.org/en/current/reference/logs/conn.html) | Preserve endpoint direction and ports in the normalized record. | Directional summaries without full connection state or Zeek execution. |
| [Suricata · EVE](https://docs.suricata.io/en/latest/output/eve/eve-json-output.html) | Differentiate alert records from other telemetry in a mixed event stream. | Imported JSON only. No sensor or packet inspection ruleset. |
| [Wireshark · conversations](https://www.wireshark.org/docs/wsug_html_chunked/ChStatConversations.html) | Show counters, time spans and endpoints alongside protocol details. | Bounded TCP summaries and directional counts. No decryption or comprehensive reconstruction. |
| [Arkime · capture search](https://arkime.com/faq) | Use a small searchable metadata view before reviewing full captures. | The analyzer returns a bounded preview. No capture warehouse or live recording. |
| [Timesketch · forensic timelines](https://timesketch.org/) | Relate observations on a timeline without inferring causation from ordering. | Local case history. No multi-index collaborative sketch environment. |
| [Sigma · rule specification](https://sigmahq.io/sigma-specification/specification/sigma-rules-specification.html) | Declare selections and conditions and reject unsupported constructs. | See [the supported subset](DETECTION-ENGINE.md). No claim of universal conversion or compatibility. |
| [YARA · Python API](https://yara.readthedocs.io/en/stable/yarapython.html) | Validate source, disable includes and bound matching time. | Isolated literal-rule worker for harmless fixtures. No arbitrary imports or regular expressions. |
| [osquery · configuration](https://osquery.readthedocs.io/en/stable/deployment/configuration/) | Treat configuration observations as dated evidence that requires an explicit source. | Imported osquery results and snapshot counts. No host instrumentation or scheduled live queries. |

## Evaluation path

1. Replay a malformed line between two valid records. Inspect the rejected count, normalized timestamps and rule evidence. Follow [parser coverage](SUPPORTED-LOG-FORMATS.md).
2. Use a synthetic case to check whether an analyst can independently reconstruct the alert, hypothesis, task and decision. Time the workflow before claiming an efficiency gain.
3. Recompute file digests and capture counters using the same fixture. Exercise a rejected YARA import as well as a match. See [file analysis](DIGITAL-FORENSICS.md) and [network limits](NETWORK-ANALYSIS.md).
4. Compare measured local workloads against the project's own previous results, with the same event mix and CPU limits. Do not extrapolate to enterprise retention or ingestion volumes.

## Name review

The name is crowded. An existing [Cyber Sentinel product](https://www.cyber-sentinel.net/) describes a similar on-site security operations use case. A separate [Cyber-Sentinel-Atlas repository](https://github.com/cyber-sentinel/Cyber-Sentinel-Atlas) also uses the phrase. An [Indian trademark index](https://www.quickcompany.in/trademarks/6793159-cyber-sentinel) lists a similar device-mark application for software. This preliminary search establishes a risk of confusion. It cannot establish the status, validity or geographic reach of trademark rights.

Keep the owner namespace and independent educational purpose visible. A more distinctive candidate is **Vantyric-SOC-Lab**, subject to owner approval, availability and further clearance. No affiliation with the above products is intended. The references informed design decisions only. No product logos, rule collections or third-party datasets are supplied here.
