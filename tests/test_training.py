"""Run the documented lab against disposable SQLite, including downloaded samples."""

import json
from pathlib import Path

from sqlalchemy import select

from backend import db
from backend.training import EXHIBITS, LESSONS

SAMPLES = Path(__file__).resolve().parents[1] / "sample-data"


def test_bilingual_course_integrity():
    assert len(LESSONS) == 30 and len(EXHIBITS) == 10
    assert {card["exhibit"] for card in LESSONS} == set(range(1, 11))
    assert len({item["name"] for row in LESSONS for item in row["files"]}) == 9
    for rows in (LESSONS, [card["ar"] for card in LESSONS]):
        for field in ("title", "description", "objective", "success", "expected_results"):
            assert len({row[field] for row in rows}) == 30
        for row in rows:
            assert row["level"] and row["guide"] and row["report"] and row["limitations"]
            assert len(row["steps"]) >= 2 and all(row["steps"])
            assert len(row["questions"]) == len(row["answers"]) == 2
    assert sum("scripts.synthetic_evtx" in " ".join(card["commands"]) for card in LESSONS) == 2


def test_update_old_cards_keeps_existing_exhibits_and_data(api):
    api.post("lab/seed", json={}).raise_for_status()
    baseline = {
        r: api.get(r).json() for r in ("incidents", "reports", "evidence", "events", "alerts")
    }
    with db.Session(db.engine) as s, s.begin():
        for card in s.scalars(select(db.Lab)):
            if card.id > 10:
                s.delete(card)
            else:
                card.data = {
                    k: card.data[k]
                    for k in (
                        "title",
                        "alert_ids",
                        "event_ids",
                        "evidence_ids",
                        "incident_id",
                        "expected",
                        "matched",
                    )
                }
    first = api.get("lab?order=asc").json()
    assert first["total"] == 10
    for _ in range(2):
        assert api.post("lab/seed", json={}).json() == {"accepted": 0, "scenarios": 30}
    cards = api.get("lab?order=asc&limit=30").json()["items"]
    cards.sort(key=lambda x: x["id"])
    first["items"].sort(key=lambda x: x["id"])
    assert [c["lesson"] for c in cards] == list(range(1, 31))
    for before, after in zip(first["items"], cards[:10], strict=True):
        assert all(before[k] == after[k] for k in before)
        assert after["ar"]["objective"]
    for resource, value in baseline.items():
        assert api.get(resource).json() == value
    with db.Session(db.engine) as s, s.begin():
        s.delete(s.get(db.Lab, 30))
    assert api.post("lab/seed", json={}).status_code == 409
    assert api.get("lab").json()["total"] == 29


def test_lab_observations_and_downloads(api):
    api.post("lab/seed", json={}).raise_for_status()
    course = api.get("lab?order=asc&limit=30").json()["items"]
    course.sort(key=lambda r: r["lesson"])
    first, second = (set(r["event_ids"]) for r in course[:2])
    assert len(first) == 5 and len(second) == 4 and len(first | second) == 6
    capture = api.get("network/1").json()
    assert capture["protocols"]["DNS"] == 2
    assert api.get("alerts?rule_id=CS-007").json()["total"] > 0
    preview = api.post(
        "rules/preview",
        json={"kind": "sigma", "definition": (SAMPLES / "log-sigma.yml").read_text()},
    )
    assert preview.json()["synthetic_matches"] == 40
    files = {f["name"]: f["text"].encode() for r in course for f in r["files"]}

    def upload(name, path="ingest?format=jsonl"):
        response = api.post(path, files={"file": (name, files[name])})
        response.raise_for_status()
        return response.json()

    def alerts(host):
        return api.get("alerts?host=training-" + host).json()["items"]

    assert upload("split-a.jsonl")["accepted"] == 3
    assert not alerts("split")
    assert upload("split-b.jsonl")["accepted"] == 2
    assert len(alerts("split")[0]["event_ids"]) == 5
    assert upload("late-a.jsonl")["accepted"] == 2
    original = next(r for r in alerts("late") if r["rule_id"] == "CS-012")
    path = "alerts/" + str(original["id"])
    api.patch(path, json={"note": "Check the timestamps"}).raise_for_status()
    assert upload("late-b.jsonl")["accepted"] == 1
    enriched = api.get(path).json()
    assert enriched["notes"] == ["Check the timestamps"]
    assert len(enriched["event_ids"]) == 3 and len(enriched["matched_event_ids"]) == 2
    assert upload("tie.jsonl")["accepted"] == 2
    assert [r["rule_id"] for r in alerts("tie")] == ["CS-004"]
    assert upload("retry.jsonl")["accepted"] == 1
    assert json.loads(files["training.stix.json"])["type"] == "bundle"
    assert upload("training.stix.json", "indicators/import")["accepted"] == 1
    indicator = api.get("indicators?q=203.0.113.45").json()["items"][0]
    assert indicator["status"] == "inactive" and indicator["confidence"] == 0
    target = course[19]["incident_id"]
    report = {"title": "Before", "resource": "incidents", "target_id": target}
    saved = api.post("reports", json=report).json()
    upload("policy-note.txt", f"evidence?incident_id={target}&source=training")
    before = api.get(f"reports/{saved['id']}").json()
    assert before["newer_evidence"] and before["data"] == saved["data"]
