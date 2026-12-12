"""Probe fixed, original local examples. Report observed scope, never schema compliance."""

import json

from backend import analysis, engine, intelligence


def sigma(selection):
    rule = engine.sigma(
        "title: Local review\nlogsource: {}\ndetection:\n"
        f"  choice: {selection}\n  condition: choice\n"
    )
    sample = {"source_ip": "192.0.2.5", "message": "Review Approved"}
    return engine._sigma_match(sample, rule) and not engine._sigma_match({}, rule)


def yara(condition):
    rule = analysis.yara_rule(
        'rule Exercise { strings: $a = "Review" nocase $b = "Approved" condition: '
        + condition
        + " }"
    )
    return (
        analysis.static(b"review Approved", [rule])["matches"] == ["Exercise"]
        and not analysis.static(b"review", [rule])["matches"]
    )


def stix(kind="domain-name", **fields):
    item = {
        "type": kind,
        "id": kind + "--7d22062f-4aaa-4e61-baa2-767159d3738d",
        "spec_version": "2.1",
        "value": "lab.example",
        **fields,
    }
    result = intelligence.stix_observables({"type": "bundle", "objects": [item]})
    objects = intelligence.stix_bundle(result)["objects"]
    return result[0]["status"] == "inactive" and objects[0]["value"] == "lab.example"


def report():
    checks = [
        ("Sigma", "source CIDR", True, lambda: sigma("{SourceIp|cidr: 192.0.2.0/24}")),
        (
            "Sigma",
            "case-sensitive all",
            True,
            lambda: sigma("{message|contains|all|cased: [Review, Approved]}"),
        ),
        ("Sigma", "regular expression", False, lambda: sigma("{message|re: Review}")),
        ("YARA", "two literal threshold", True, lambda: yara("2 of them")),
        ("YARA", "arbitrary boolean expression", False, lambda: yara("$a or $b")),
        ("STIX 2.1", "inactive domain round trip", True, stix),
        (
            "STIX 2.1",
            "marked object",
            False,
            lambda: stix(
                object_marking_refs=["marking-definition--7d22062f-4aaa-4e61-baa2-767159d3738d"]
            ),
        ),
        ("STIX 2.1", "relationship", False, lambda: stix("relationship")),
    ]
    results = []
    for dialect, feature, supported, probe in checks:
        try:
            observed = "matched" if probe() else "unexpected-output"
        except ValueError as exc:
            # An unavailable native worker must never count as an intentional refusal.
            if dialect == "YARA" and not str(exc).startswith("Unsupported YARA."):
                raise
            observed = "rejected"
        expected = "matched" if supported else "rejected"
        results.append(dict(dialect=dialect, feature=feature, expected=expected, observed=observed))
    return {
        "scope": "Fixed local examples only",
        "results": results,
        "passed": all(r["expected"] == r["observed"] for r in results),
    }


if __name__ == "__main__":
    data = report()
    print(json.dumps(data, indent=2))
    raise SystemExit(0 if data["passed"] else 1)
