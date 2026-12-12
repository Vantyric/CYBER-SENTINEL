"""After-access freshness, cumulative support and deterministic replay context."""

import copy
import json
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa

from backend import db, engine, pipeline

CLOCK = datetime(2026, 1, 1, 12, tzinfo=UTC)


def record(label, seconds, kind="login_failed", **fields):
    return {
        "timestamp": (CLOCK + timedelta(seconds=seconds)).isoformat(),
        "event_type": kind,
        "message": label,
        "host": "training-01",
        "username": "student",
        "source_ip": "192.0.2.6",
        **fields,
    }


def submit(api, *events):
    payload = json.dumps(events).encode()
    result = api.post("ingest?format=json", files={"file": ("demo.json", payload)})
    assert result.status_code == 200
    return result.json()


def snapshot(api, scope, target=None):
    response = api.post(
        "reports", json={"title": "Local review", "resource": scope, "target_id": target}
    )
    assert response.status_code == 200
    report = response.json()
    assert api.get(f"reports/{report['id']}").json()["newer_evidence"] is False
    return report


def test_success_evidence_detail_and_unchanged_snapshots(api):
    result = submit(
        api,
        record("earliest", -600),
        record("early", -120),
        record("previous", -20),
        record("success", 0, "login_success"),
    )
    assert result["alerts"] == 1 and result["replay"]["selected"] == 0
    alert = api.get("alerts?rule_id=CS-002").json()["items"][0]
    assert alert["event_ids"] == [1, 2, 3, 4]
    case = api.post("incidents", json={"title": "Review", "alert_ids": [alert["id"]]}).json()
    saved = [
        snapshot(api, "alerts", alert["id"]),
        snapshot(api, "incidents", case["id"]),
        snapshot(api, "alerts"),
        snapshot(api, "incidents"),
    ]
    # A later analyst decision and an equal-time failure do not add support.
    change = api.patch(
        f"alerts/{alert['id']}", json={"owner": "operator", "status": "Resolved", "note": "checked"}
    ).json()
    assert submit(api, record("tie", 0))["alerts"] == 0
    assert all(api.get(f"reports/{r['id']}").json()["newer_evidence"] is False for r in saved)
    nearer = record("nearer", -1)
    late = submit(api, nearer)
    assert late["alerts"] == 0 and late["replay"]["selected"] == 5
    assert api.get(f"attempts/{late['attempt_id']}").json()["replay"] == late["replay"]
    updated = api.get(f"alerts/{alert['id']}").json()
    assert updated["matched_event_ids"] == [2, 3, 6, 4]
    assert updated["matched_first_observed"] == (CLOCK - timedelta(seconds=120)).isoformat(
        timespec="microseconds"
    )
    assert updated["matched_last_observed"] == updated["last_observed"]
    assert updated["event_ids"] == [1, 2, 3, 4, 6]
    assert updated["history"][-1]["matched_reason"] == updated["reason"]
    assert updated["history"][-1]["replay"] == updated["replay"] == late["replay"]
    for key in ("owner", "notes", "status", "rule_version", "severity", "first_observed"):
        assert updated[key] == change[key]
    assert submit(api, nearer)["duplicates"] == 1
    rescan = api.post("rescan").json()
    assert rescan == {
        "alerts": 0,
        "replay": {
            "mode": "rescan",
            "limit": 25_000,
            "selected": 6,
            "truncated": False,
            "expected_hosts_truncated": False,
        },
    }
    assert api.get(f"alerts/{alert['id']}").json() == updated
    assert api.get("alerts").json()["total"] == 1
    for report in saved:
        detail = api.get(f"reports/{report['id']}").json()
        assert detail["newer_evidence"] is True
        assert detail["data"] == report["data"]
        assert detail["references"] == report["references"]
    fresh = snapshot(api, "incidents", case["id"])
    assert fresh["data"]["event_ids"] == [1, 2, 3, 4, 6]


def test_reports_distinguish_evidence_addition_and_chain_change(api):
    case = api.post("incidents", json={"title": "Synthetic exhibit"}).json()
    pending = snapshot(api, "incidents", case["id"])
    evidence = api.post(
        f"evidence?incident_id={case['id']}&source=synthetic",
        files={"file": ("lab.txt", b"training")},
    ).json()
    assert api.get(f"reports/{pending['id']}").json()["newer_evidence"] is True
    saved = [
        snapshot(api, "incidents", case["id"]),
        snapshot(api, "evidence", evidence["id"]),
        snapshot(api, "evidence"),
    ]
    # A legacy RC1 case snapshot cannot compare a head that was never saved.
    legacy = copy.deepcopy(saved[0])
    legacy["data"]["evidence"][0].pop("chain_head")
    with db.Session(db.engine) as session:
        assert not pipeline.newer_evidence(session, legacy)
    assert api.post(f"evidence/{evidence['id']}/verify").json()["valid"]
    for report in saved:
        detail = api.get(f"reports/{report['id']}").json()
        assert detail["newer_evidence"] and detail["data"] == report["data"]


def test_expected_host_limit_cannot_infer_silence_from_partial_history(api):
    with db.Session(db.engine) as session, session.begin():
        for i in range(201):
            host = f"training-{i:03}"
            session.add(db.Asset(host=host, data={"expected": True, "host": host}))
    first = record("first", -1, "activity", host="training-000")
    second = record("second", -1, "activity", host="training-000")
    overflow = record("outside", -1, "activity", host="training-200")
    for row in (first, second, overflow):
        row["timestamp"] = "2000-01-01T00:00:00Z"
    result = submit(api, first, second, overflow)
    assert result["replay"]["expected_hosts_truncated"]
    assert result["replay"]["selected"] == 0 and result["alerts"] == 1
    [signal] = api.get("alerts?rule_id=CS-005").json()["items"]
    assert signal["host"] == "training-000" and signal["event_ids"] == [2]
    assert signal["replay"] == result["replay"]
    assert api.post("rescan").json()["alerts"] == 0


def test_replay_padding_handles_extreme_years_without_selecting_an_entire_year(api):
    for year in ("0001", "9999"):
        first, middle, last = [
            {**record(f"{year}-{month}", -1), "timestamp": f"{year}-{month}T00:00:00Z"}
            for month in ("01-01", "06-01", "12-31")
        ]
        assert submit(api, first, last)["accepted"] == 2
        assert submit(api, middle)["replay"]["selected"] == 0
    with db.Session(db.engine) as session:
        assert session.scalar(sa.select(sa.func.count()).select_from(db.Event)) == 6


def test_mapped_ip_indicator_uses_import_canonicalization():
    event = {**record("mapped", -1, "activity"), "id": 1}
    indicator = {"type": "ip", "value": "::ffff:192.0.2.6", "status": "active", "id": 7}
    [signal] = engine.detect([event], [indicator], engine.RULES, CLOCK, [])
    assert signal["rule_id"] == "CS-006" and "source_ip (IOC 7)" in signal["reason"]
