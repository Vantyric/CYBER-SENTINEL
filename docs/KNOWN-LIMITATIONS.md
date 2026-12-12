# Candidate limitations

* One trusted team, one process and local storage. No reverse proxy hardening, multi-tenant isolation, HA, automated data expiry, persistent quotas or evidence encryption. Back up offline. No automatic data purge or arbitrary delete endpoint.
* Imports are synchronous and bounded. The UI polls estimated stages. No resumable upload, continuous agent or PCAPNG. EVTX has synthetic coverage only. TCP reconstruction is bounded and discards stream contents.
* Correlation examines a new batch plus up to 5,000 identity rows around the batch interval, and recent context for up to 200 expected hosts. Manual replay is limited to the newest 25,000 events plus host context. Very late events can miss prior context. Source silence is checked only when detection runs.
* No full Sigma, YARA or STIX support. No machine-learning verdicts. No automated attribution. The opt-in volume comparison lacks a labeled validation set. No precision, recall or F1 claim.
* Chained local histories lack independently signed anchors. Investigations have flexible state transitions and list-based tasks. Timestamps show observations, without proving cause. Assets are joined by hostname and have no verified connectivity state.
* Reports are structured local snapshots. Print-to-PDF depends on browser support. Review free text for private information. Some technical fields and errors remain in English. The accessibility scan excludes manual screen-reader certification.
* Docker Compose, Windows, WSL2 and Firefox have no successful local validation in this run. Browsers and actions are version-sensitive. The CLI uses OS trust and must only be used by the host operator.
