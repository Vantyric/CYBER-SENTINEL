"""Keep the published example matrix tied to executable behavior."""

import json
from pathlib import Path

import pytest

from scripts import rule_capabilities


def test_scope_report_matches_record():
    root = Path(__file__).resolve().parents[1] / "benchmarks"
    result = rule_capabilities.report()
    assert result["passed"]
    assert result == json.loads((root / "stable/rules.json").read_text())
    previous = json.loads((root / "follow-up/rules.json").read_text())
    assert previous == {
        "scope": result["scope"],
        "results": result["results"][: len(previous["results"])],
        "passed": result["passed"],
    }
    assert {(r["dialect"], r["feature"]) for r in result["refusals"] if r["reason"]} == {
        (r["dialect"], r["feature"]) for r in result["results"] if r["expected"] == "rejected"
    }
    for name in ("Sigma", "YARA", "STIX 2.1"):
        assert {r["observed"] for r in result["results"] if r["dialect"] == name} == {
            "matched",
            "rejected",
        }


def test_missing_worker_is_not_policy_rejection(monkeypatch):
    def unavailable(_):
        raise ValueError("YARA worker unavailable or resource limit reached")

    monkeypatch.setattr(rule_capabilities.analysis, "yara_rule", unavailable)
    with pytest.raises(ValueError, match="worker unavailable"):
        rule_capabilities.report()


def test_known_refusals_are_explained_in_preview_and_import(api):
    for family, definition, expected in (
        ("yara", 'rule Sample { strings: $a = "Lab" condition: $a }', "Unsupported YARA."),
        (
            "sigma",
            "title: Lab\nlogsource: {}\ndetection:\n  choice: {message: '*Review*'}\n  condition: choice",
            "Expected 1–16 literals",
        ),
    ):
        result = api.post("rules/preview", json={"kind": family, "definition": definition})
        assert result.status_code == 422 and result.json()["detail"].startswith(expected)
    item = {
        "type": "relationship",
        "id": "relationship--7d22062f-4aaa-4e61-baa2-767159d3738d",
        "spec_version": "2.1",
    }
    bundle = json.dumps({"type": "bundle", "objects": [item]}).encode()
    result = api.post("indicators/import", files={"file": ("lab.json", bundle)})
    assert result.status_code == 422
    assert result.json()["detail"] == "Unsupported STIX observable"
    assert api.get("indicators").json()["total"] == 0
