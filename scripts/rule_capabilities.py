"""Exercise bounded local examples and report the reason for each policy refusal."""

import json

from backend import analysis, engine, intelligence


def sigma(selection, condition="choice"):
    rule = engine.sigma(
        "title: Local review\nlogsource: {}\ndetection:\n"
        f"  choice: {selection}\n  condition: {condition}\n"
    )
    sample = {
        "source_ip": "192.0.2.5",
        "destination_ip": "2001:db8::1",
        "message": "Review Approved",
        "process_name": None,
        "username": "ريم-Δ",
        "destination_port": 443,
        "event_code": "4625",
    }
    return engine._sigma_match(sample, rule) and not engine._sigma_match({}, rule)


def yara(
    condition,
    strings='$a = "Review" nocase $b = "Approved"',
    positive=b"review Approved",
    negative=b"review",
):
    rule = analysis.yara_rule(f"rule Exercise {{ strings: {strings} condition: {condition} }}")
    return (
        analysis.static(positive, [rule])["matches"] == ["Exercise"]
        and not analysis.static(negative, [rule])["matches"]
    )


def stix(kind="domain-name", *, expected=None, **fields):
    item = {
        "type": kind,
        "id": kind + "--7d22062f-4aaa-4e61-baa2-767159d3738d",
        "spec_version": "2.1",
        **fields,
    }
    if kind == "domain-name":
        item.setdefault("value", "lab.example")
    result = intelligence.stix_observables({"type": "bundle", "objects": [item]})
    roundtrip = intelligence.stix_observables(intelligence.stix_bundle(result))
    expected = expected or [("domain", "lab.example")]
    return all(
        all(r["status"] == "inactive" for r in rows)
        and [(r["type"], r["value"]) for r in rows] == expected
        for rows in (result, roundtrip)
    )


def indicator(pattern):
    return stix(
        "indicator", pattern_type="stix", pattern=pattern, valid_from="2020-01-01T00:00:00Z"
    )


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
        ("Sigma", "IPv6 network", True, lambda: sigma("{DestinationIp|cidr: '2001:db8::/32'}")),
        ("Sigma", "Unicode case folding", True, lambda: sigma("{TargetUserName: ريم-δ}")),
        ("Sigma", "numeric comparison", True, lambda: sigma("{DestinationPort|gte: 443}")),
        ("Sigma", "present null field", True, lambda: sigma("{process_name|exists: true}")),
        (
            "Sigma",
            "named prefix and alternative maps",
            True,
            lambda: sigma("[{EventID: 4624}, {EventID: 4625}]", "all of cho*"),
        ),
        (
            "Sigma",
            "unqualified selection group",
            False,
            lambda: sigma("{EventID: 4625}", "1 of them"),
        ),
        ("Sigma", "value wildcards", False, lambda: sigma("{message: '*Review*'}")),
        ("Sigma", "unknown field", False, lambda: sigma("{unknown: Review}")),
        ("Sigma", "network with host bits", False, lambda: sigma("{SourceIp|cidr: 192.0.2.5/24}")),
        ("YARA", "all literals", True, lambda: yara("all of them")),
        (
            "YARA",
            "single full word",
            True,
            lambda: yara("$a", '$a = "Review" fullword nocase', b"review.", b"reviews"),
        ),
        (
            "YARA",
            "wide literal",
            True,
            lambda: yara("$a", '$a = "Review" wide', "Review".encode("utf-16-le"), b"Review"),
        ),
        ("YARA", "threshold above count", False, lambda: yara("3 of them")),
        ("YARA", "regular expression", False, lambda: yara("$a", "$a = /Review/")),
        ("YARA", "short literal", False, lambda: yara("$a", '$a = "Lab"')),
        (
            "STIX 2.1",
            "IPv6 canonicalization",
            True,
            lambda: stix("ipv6-addr", value="2001:0db8::1", expected=[("ip", "2001:db8::1")]),
        ),
        (
            "STIX 2.1",
            "file hash",
            True,
            lambda: stix(
                "file", hashes={"SHA-256": engine.TEST_HASH}, expected=[("hash", engine.TEST_HASH)]
            ),
        ),
        (
            "STIX 2.1",
            "single equality indicator",
            True,
            lambda: indicator("[domain-name:value = 'lab.example']"),
        ),
        (
            "STIX 2.1",
            "compound pattern",
            False,
            lambda: indicator(
                "[domain-name:value = 'lab.example' OR domain-name:value = 'other.example']"
            ),
        ),
        ("STIX 2.1", "revoked object", False, lambda: stix(revoked=True)),
        ("STIX 2.1", "different version", False, lambda: stix(spec_version="2.0")),
        ("STIX 2.1", "wrong IP family", False, lambda: stix("ipv4-addr", value="2001:db8::1")),
    ]
    results, refusals = [], []
    for dialect, feature, supported, probe in checks:
        try:
            observed = "matched" if probe() else "unexpected-output"
        except ValueError as exc:
            # An unavailable native worker must never count as an intentional refusal.
            if dialect == "YARA" and not str(exc).startswith("Unsupported YARA."):
                raise
            observed = "rejected"
            refusals.append(dict(dialect=dialect, feature=feature, reason=str(exc)))
        expected = "matched" if supported else "rejected"
        results.append(dict(dialect=dialect, feature=feature, expected=expected, observed=observed))
    return {
        "scope": "Fixed local examples only",
        "results": results,
        "refusals": refusals,
        "passed": all(r["expected"] == r["observed"] for r in results),
    }


if __name__ == "__main__":
    data = report()
    print(json.dumps(data, indent=2))
    raise SystemExit(0 if data["passed"] else 1)
