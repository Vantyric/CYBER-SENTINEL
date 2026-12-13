"""Dashboard counts, chronology and filters must agree with records visible to the actor."""

from datetime import UTC, datetime, timedelta

from backend import db


def test_empty_metrics_and_enabled_technique_drilldown(api):
    result = api.get("overview").raise_for_status().json()
    assert (
        result["first_update"]
        == result["first_closure"]
        == {
            "samples": 0,
            "mean_minutes": None,
        }
    )
    assert not result["aged_active"] and not result["indicators"]
    assert result["detections"] == []
    assert result["enabled_rules"] >= result["mapped_rules"] > 0
    assert set(result["techniques"]) == set(result["technique_names"])
    total = 0
    for key in result["techniques"]:
        rules = api.get("rules", params={"enabled": "true", "technique": key}).json()
        total += rules["total"]
        assert all(r["technique"] == key and r["enabled"] for r in rules["items"])
    assert result["mapped_rules"] == total
    assert api.get("rules?enabled=maybe").status_code == 422
    assert api.get("rules?enabled=false").json()["total"] == 0


def test_first_transition_means_age_scope_and_acl(api):
    api.post(
        "users", json=dict(username="reader", password=api.key, role="Viewer")
    ).raise_for_status()
    rows = (db.ROOT / "sample-data/log-ssh.txt").read_bytes()
    api.post("ingest?format=ssh", files={"file": ("lab.log", rows)}).raise_for_status()
    api.post("incidents", json={"title": "Closed", "alert_ids": [1]}).raise_for_status()
    api.patch("alerts/1", json={"note": "Observed"}).raise_for_status()
    api.patch("alerts/1", json={"status": "Resolved"}).raise_for_status()
    api.patch("incidents/1", json={"status": "Closed"}).raise_for_status()
    api.post("incidents", json={"title": "Aged"}).raise_for_status()
    api.post(
        "indicators", json={"type": "ip", "source": "training", "value": "192.0.2.50"}
    ).raise_for_status()
    with db.Session(db.engine) as session, session.begin():
        first = session.get(db.Alert, 1)
        original = [v for v in first.data["history"] if v["kind"] == "update"][0]["time"]
        first.created_at = (datetime.fromisoformat(original) - timedelta(minutes=15)).isoformat()
        case = session.get(db.Incident, 1)
        closure = [v for v in case.data["timeline"] if v["kind"] == "status"][0]["time"]
        case.created_at = (datetime.fromisoformat(closure) - timedelta(hours=2)).isoformat()
        stale = session.get(db.Incident, 2)
        stale.created_at = (datetime.now(UTC) - timedelta(days=2)).isoformat()
    metrics = api.get("overview?hours=6").raise_for_status().json()
    assert metrics["first_update"] == {"samples": 1, "mean_minutes": 15}
    assert metrics["first_closure"] == {"samples": 1, "mean_minutes": 120}
    assert metrics["indicators"] == metrics["aged_active"] == 1
    args = {"status": "active", "until": metrics["queue_before"]}
    assert [r["id"] for r in api.get("incidents", params=args).json()["items"]] == [2]
    assert api.get("overview?hours=1").json()["first_closure"]["samples"] == 0
    window = {"since": metrics["series"][0]["time"], "until": metrics["window_end"]}
    assert len(metrics["detections"]) == 2
    for r in metrics["detections"]:
        result = api.get("alerts", params={**window, "rule_id": r["rule_id"]}).json()
        assert result["total"] == r["hits"] == 1
    api.post("login", json={"username": "reader", "password": api.key}).raise_for_status()
    limited = api.get("overview").raise_for_status().json()
    assert limited["first_update"]["samples"] == limited["first_closure"]["samples"] == 0
    assert limited["aged_active"] == 0 and len(limited["detections"]) == 1
    assert api.get("incidents", params=args).json()["total"] == 0
