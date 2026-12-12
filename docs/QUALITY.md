# Internal candidate assessment

This is a self-review of tested behavior. It is neither an independent certification nor an incident detection accuracy score.

| Area | Score | Reason for deductions |
|---|---:|---|
| Functions | 16/20 | The operational path is exercised. Import progress, retention and source management are limited |
| Design | 12/15 | Two engines, seven widths and tested RTL. Remaining technical English and no verified Firefox or screen reader |
| Security | 10/15 | Negative access and tamper tests passed. Workspace-wide trust, no signed anchor, native parser risks |
| Architecture | 8/10 | Two database paths and migrations. Serialized writes and small JSON aggregates limit scaling |
| Detection | 7/10 | Ten tested rules with explicit evidence. Context caps, restricted grammars and no field calibration |
| Tests | 8/10 | Backend, browser and PostgreSQL results recorded. Docker and Firefox gaps remain |
| Performance | 7/10 | One million measured, single process and narrow event mix. Text scans grow with data |
| Documentation | 9/10 | Study materials and repeatable exercise. Some API payloads require consulting source |
| **Total** | **77/100** | Release candidate only |

See [evidence](TEST-RESULTS.md), [limitations](KNOWN-LIMITATIONS.md), [feature status](../FEATURE-MATRIX.csv) and [checks](../ACCEPTANCE-MATRIX.csv).
