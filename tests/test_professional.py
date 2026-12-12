"""Regression checks across workflow boundaries in the professional edition."""

import json
import secrets
import threading
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy import select

from backend import db, imports, pipeline
from scripts.synthetic_evtx import sample
from scripts.verify_evidence import verify


def send(c, suffix="", data=None):
    return c.post(
        "ingest" + suffix, files={"file": ("test.evtx", sample() if data is None else data)}
    )


def test_progress_retry_and_history(api):
    token = uuid4()
    bad = send(api, f"?token={token}&format=ssh")
    assert bad.status_code == 200 and bad.json()["status"] == "failed"
    key = bad.json()["attempt_id"]
    assert api.get(f"progress/{token}").json()["stage"] == "failed"
    assert send(api, f"?retry_of={key}", b"unrelated").status_code == 409
    token = uuid4()
    good = send(api, f"?retry_of={key}&token={token}&format=evtx")
    assert good.json()["accepted"] == 6 and good.json()["alerts"] == 2
    assert api.get(f"progress/{token}").json()["percent"] == 100
    assert send(api, f"?token={token}").status_code == 409
    assert send(api).json()["duplicates"] == 6
    history = api.get("attempts").json()
    assert history["total"] == 3 and history["items"][1]["retry_of"] == key
    assert api.get("imports").json()["total"] == 1
    assert api.get("events").json()["total"] == 6
    assert str(token) not in json.dumps(history)


def test_failed_parser_and_different_operator(api):
    token = uuid4()
    bad = send(api, f"?token={token}&format=evtx", b"invalid")
    assert bad.status_code == 422
    key = bad.json()["attempt_id"]
    assert api.get("events").json()["total"] == 0
    secret = secrets.token_urlsafe(24)
    member = dict(username="second", password=secret)
    assert api.post("users", json={**member, "role": "SOC Analyst"}).status_code == 200
    assert api.post("login", json=member).status_code == 200
    assert api.get(f"progress/{token}").status_code == 404
    assert send(api, f"?retry_of={key}", b"invalid").status_code == 404
    assert api.get("attempts").status_code == 200
    assert api.get("audit").status_code == 403


def test_mid_import_progress_and_reader_isolation(api, monkeypatch):
    waiting = threading.Event()
    resume = threading.Event()
    real = pipeline.correlate
    token = uuid4()

    def blocked(*a, **kw):
        waiting.set()
        assert resume.wait(10)
        return real(*a, **kw)

    monkeypatch.setattr(pipeline, "correlate", blocked)
    with ThreadPoolExecutor(1) as p:
        result = p.submit(send, api, f"?token={token}")
        try:
            assert waiting.wait(8)
            current = api.get(f"progress/{token}").json()
            assert current["stage"] == "detecting" and current["processed"] == 6
            assert api.get("events").json()["total"] == 0
        finally:
            resume.set()
        assert result.result().json()["accepted"] == 6


def test_rollback_and_crash_recovery(api, monkeypatch):
    def fail(*args, **kw):
        raise ValueError("simulated")

    monkeypatch.setattr(pipeline, "correlate", fail)
    assert send(api).status_code == 422
    for name in ("alerts", "events", "imports"):
        assert api.get(name).json()["total"] == 0
    assert api.get("attempts").json()["items"][0]["status"] == "failed"
    with db.Session(db.engine) as s, s.begin():
        s.add(db.Attempt(token=str(uuid4()), actor_id=1, data={"status": "running"}))
        s.flush()
        imports.recover(s)
        assert db.check_audit(s)
    assert "Interrupted" in api.get("attempts").json()["items"][0]["error"]


def test_hunt_to_case(api):
    send(api)
    hunt = api.post(
        "hunts", json=dict(title="Host", q="event_type:login_failed", host="lab-win-01")
    ).json()
    path = f"hunts/{hunt['id']}/promote"
    assert api.post(path, json={"event_ids": [6]}).status_code == 409
    assert api.get("incidents").json()["total"] == 0
    case = api.post(path, json={"event_ids": [1, 2, 2]}).json()
    assert case["event_ids"] == [1, 2] and case["hunt_id"] == hunt["id"]
    assert api.get("incidents/1").json()["hosts"] == ["lab-win-01"]
    assert api.get("hunts/1").json()["incident_ids"] == [1]
    assert api.patch("hunts/1", json={"since": "2027-01-01T00:00:00Z"}).status_code == 200
    assert api.post(path, json={"event_ids": [1]}).status_code == 409
    assert (
        api.post(
            "hunts",
            json={
                "title": "time",
                "since": "2026-01-02T00:00:00Z",
                "until": "2026-01-01T00:00:00Z",
            },
        ).status_code
        == 422
    )
    assert api.get("events", params={"q": "word " * 13}).status_code == 422


def test_observed_assets_and_tasks(api):
    send(api)
    api.post("assets", json={"host": "lab-win-01"})
    assert api.patch("assets/1", json={"host": "changed"}).status_code == 409
    api.post("incidents", json={"title": "Review", "alert_ids": [1], "tasks": ["verify"]})
    assert api.patch("incidents/1", json={"completed_tasks": ["unknown"]}).status_code == 422
    case = api.patch("incidents/1", json={"completed_tasks": ["verify"]}).json()
    assert case["completed_tasks"] == ["verify"]
    asset = api.get("assets/1").json()
    assert asset["event_count"] == 6 and asset["open_alerts"] == 2 and asset["incident_ids"] == [1]
    event = api.get("events/5").json()
    assert set(event["alert_ids"]) == {1, 2} and event["related_ids"]
    report = api.post(
        "reports", json={"resource": "rules", "title": "Only one rule", "target_id": "CS-001"}
    ).json()
    assert report["data"]["alert_counts"] == {"CS-001": 1}
    assert report["references"] == ["rules/CS-001"]


def test_portable_manifest(api, tmp_path):
    api.post("incidents", json={"title": "Receipt"})
    original = tmp_path / "original"
    original.write_bytes(b"synthetic")
    api.post(
        "evidence?incident_id=1&source=exercise",
        files={"file": ("copy.txt", original.read_bytes())},
    )
    initial = api.get("evidence/1/manifest").json()
    assert verify(initial, original)["entries"] == 1
    api.post("evidence/1/transfer", json={"owner": "Reviewer"})
    api.post("evidence/1/verify", json={})
    latest = api.get("evidence/1/manifest").json()
    assert verify(latest, original, latest["checksum_sha256"])["last_recorded_verification"]
    with pytest.raises(ValueError):
        verify(initial, anchor=latest["checksum_sha256"])
    original.write_bytes(b"changed")
    with pytest.raises(ValueError):
        verify(latest, original)
    latest["custody"][0]["source"] = "changed"
    with pytest.raises(ValueError):
        verify(latest)
    with db.Session(db.engine) as s, s.begin():
        ev = s.get(db.Evidence, 1)
        ev.data = {**ev.data, "owner": "unexpected"}
    assert not api.post("evidence/1/verify", json={}).json()["valid"]


def test_lesson_exhibits(api):
    api.post("lab/seed", json={})
    rows = api.get("lab?limit=30").json()["items"]
    assert len(rows) == 30
    for lesson in rows:
        assert lesson["event_ids"] and lesson["evidence_ids"] and lesson["alert_ids"]
        assert set(lesson["expected"]) == set(lesson["matched"])
        assert len(lesson["questions"]) == len(lesson["answers"]) == 2
        assert lesson["guide"] and lesson["report"]
        for evidence in lesson["evidence_ids"]:
            assert api.get(f"evidence/{evidence}").json()["valid"]
    assert any("CS-012" in row["expected"] for row in rows)


def test_rule_upgrade_preserves_disabled(api):
    with db.Session(db.engine) as s, s.begin():
        old = s.scalar(select(db.Rule).where(db.Rule.key == "CS-001"))
        old.data = {**old.data, "enabled": False}
        s.delete(s.scalar(select(db.Rule).where(db.Rule.key == "CS-011")))
        pipeline.initialize(s)
    assert not api.get("rules/CS-001").json()["enabled"]
    assert api.get("rules/CS-011").status_code == 200


def test_local_report_export_is_escaped(api):
    send(api)
    api.post(
        "reports", json={"title": "<script>unsafe</script>", "resource": "alerts", "target_id": 1}
    ).raise_for_status()
    text = api.get("export/reports?format=html&q=id:1").text
    assert "Review summary" in text and "events/1" in text and "Recorded observations" in text
    assert "<script>" not in text and "&lt;script&gt;" in text and "raw_event" not in text


def test_mapped_ip_hunt_and_ioc(api):
    api.post(
        "indicators", json={"value": "::ffff:192.0.2.18", "source": "Synthetic", "type": "ip"}
    ).raise_for_status()
    send(api)
    assert api.get("indicators/1").json()["value"] == "192.0.2.18"
    assert len(api.get("indicators/1").json()["event_ids"]) == 6
    assert api.get("alerts?rule_id=CS-006").json()["total"] == 6
