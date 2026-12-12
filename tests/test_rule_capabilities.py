"""Keep the published example matrix tied to executable behavior."""

import json
from pathlib import Path

import pytest

from scripts import rule_capabilities


def test_scope_report_matches_record():
    record = Path(__file__).resolve().parents[1] / "benchmarks/follow-up/rules.json"
    result = rule_capabilities.report()
    assert result["passed"]
    assert result == json.loads(record.read_text())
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
