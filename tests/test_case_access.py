"""Multi-account isolation of synthetic cases, snapshots and investigation links."""

import json
import threading
import time

import pytest
from sqlalchemy import select

from backend import db, main


def ok(response):
    assert response.is_success, response.text[:200]
    return response.json()


def account(api, username, role="Incident Responder"):
    return ok(api.post("users", json=dict(username=username, password=api.key, role=role)))


def signin(api, username):
    ok(api.post("login", json={"username": username, "password": api.key}))
    return {"Cookie": "session=" + api.cookies["session"]}


def grants(api, manager="operator", *, readers=(), editors=(), key=1, **kwargs):
    return api.patch(
        f"incidents/{key}/access",
        json=dict(manager=manager, readers=readers, editors=editors),
        **kwargs,
    )


def intake(api, key=1):
    return api.post(
        f"evidence?incident_id={key}&source=private",
        files={"file": ("private.txt", b"Synthetic private records")},
    )


def report(scope, key=None):
    return dict(title="Reviewed source", resource=scope, target_id=key)


def linked_case(api):
    rows = (db.ROOT / "sample-data/log-ssh.txt").read_bytes()
    result = ok(api.post("ingest?format=ssh", files={"file": ("lab.log", rows)}))
    assert result["alerts"] == 2
    ok(api.post("assets", json={"host": "lab-gateway"}))
    ok(api.post("hunts", json={"title": "Workspace hunt", "q": "host:lab-gateway"}))
    ok(api.post("hunts/1/promote", json={"title": "Private case", "event_ids": [1]}))
    ok(api.patch("incidents/1", json={"alert_ids": [1], "note": "Private finding"}))
    ok(api.patch("alerts/1", json={"note": "Private assessment"}))
    ok(intake(api))


def test_inaccessible_case_filtered_before_totals_links_writes_and_exports(api):
    account(api, "analyst")
    linked_case(api)
    ok(api.post("reports", json=report("incidents", 1)))
    signin(api, "analyst")
    assert ok(api.get("events"))["total"] == 6  # Raw observations stay workspace-wide.
    assert ok(api.get("events/1"))["alert_ids"] == []
    assert ok(api.get("hunts/1"))["incident_ids"] == []
    assert ok(api.get("export/hunts"))[0]["incident_ids"] == []
    asset = ok(api.get("assets/1"))
    assert asset["open_alerts"] == 1 and asset["incident_ids"] == []
    for path in (
        "events?alert_id=1",
        "events?incident_id=1",
        "alerts?incident_id=1",
        "alerts?q=private",
        "incidents",
        "incidents?q=private",
        "evidence",
        "reports",
    ):
        assert ok(api.get(path)) == {"total": 0, "items": []}
        assert ok(api.get("export/" + path)) == []
    assert ok(api.get("alerts?limit=1"))["total"] == 1
    assert ok(api.get("alerts?limit=1&page=2")) == {"total": 1, "items": []}
    assert ok(api.get("overview"))["active"] == 0
    assert ok(api.get("overview"))["open"] == 1
    assert sum(ok(api.post("reports", json=report("rules")))["data"]["alert_counts"].values()) == 1
    for path in ("incidents", "alerts", "evidence"):
        assert api.get(path + "/1").status_code == 404
        assert api.post("reports", json=report(path, 1)).status_code == 404
    assert api.patch("incidents/1", json={"note": "edit"}).status_code == 404
    assert api.patch("alerts/1", json={"status": "Resolved"}).status_code == 404
    assert api.patch("alerts/2", json={"incident_id": 1}).status_code == 404
    assert api.post("incidents", json={"title": "new", "alert_ids": [1]}).status_code == 404
    assert intake(api).status_code == 404
    assert grants(api, "analyst").status_code == 404
    assert api.get("evidence/1/manifest").status_code == 404
    assert api.get("evidence/1/signature").status_code == 404
    assert api.post("evidence/1/signature", files={"file": ("note", b"{}")}).status_code == 404
    assert api.post("evidence/1/verify").status_code == 404
    assert api.post("evidence/1/transfer", json={"owner": "analyst"}).status_code == 404
    assert api.post("alerts/batch", json={"ids": [2, 1], "status": "Resolved"}).status_code == 404
    assert ok(api.get("alerts/2"))["status"] == "New"
    signin(api, "operator")
    assert ok(api.get("incidents"))["total"] == 1
    assert ok(api.get("evidence"))["total"] == 1
    assert ok(api.get("alerts/2"))["incident_id"] is None
    assert ok(api.get("alerts/1"))["status"] == "New"


def test_membership_is_separate_from_assignment_and_requires_role(api):
    account(api, "manager", "SOC Analyst")
    account(api, "editor")
    account(api, "custodian", "Digital Forensics Analyst")
    account(api, "reader")
    account(api, "observer", "Viewer")
    account(api, "intel", "Threat Intelligence Analyst")
    signin(api, "manager")
    ok(
        api.post(
            "incidents",
            json={"title": "Sensitive", "owner": "editor", "_members": {"3": "manager"}},
        )
    )
    case = ok(api.get("incidents/1"))
    assert case["access"] == {"manager": "manager", "readers": [], "editors": []}
    assert case["can_manage"] and case["can_edit"] and not case["can_edit_evidence"]
    assert intake(api).status_code == 403
    signin(api, "editor")
    assert api.get("incidents/1").status_code == 404
    signin(api, "manager")
    for response in (
        grants(api, "manager", readers=["unknown"]),
        grants(api, "manager", readers=["manager"]),
        grants(api, "manager", readers=["editor"], editors=["editor"]),
        grants(api, "manager", editors=["intel"]),
        grants(api, "custodian"),
        grants(api, None),
        api.patch("incidents/1/access", json={"readers": []}),
    ):
        assert response.status_code == 422
    ok(grants(api, "manager", readers=["reader", "observer"], editors=["editor", "custodian"]))
    signin(api, "custodian")
    info = ok(api.get("incidents/1"))
    assert info["can_edit_evidence"] and not info["can_edit"] and info["access"] is None
    assert api.patch("incidents/1", json={"note": "review"}).status_code == 403
    receipt = ok(intake(api))
    assert ok(api.post("evidence/1/verify"))["valid"]
    signin(api, "editor")
    assert ok(api.get("incidents/1"))["can_edit"]
    ok(api.patch("incidents/1", json={"owner": "editor", "note": "review", "_members": {}}))
    assert grants(api, "editor").status_code == 403
    assert ok(api.get("evidence/1/signature"))["can_attach"]
    signin(api, "reader")
    assert not ok(api.get("incidents/1"))["can_edit"]
    assert not ok(api.get("evidence/1"))["can_edit"]
    assert not ok(api.get("evidence/1/signature"))["can_attach"]
    assert ok(api.get("evidence/1/manifest"))["sha256"] == receipt["sha256"]
    assert api.patch("incidents/1", json={"note": "edit"}).status_code == 404
    assert intake(api).status_code == 404
    assert api.post("evidence/1/verify").status_code == 404
    assert grants(api, "reader").status_code == 403
    signin(api, "observer")
    assert ok(api.get("incidents/1"))["evidence_ids"] == []
    assert ok(api.get("incidents", params={"q": receipt["sha256"]}))["total"] == 0
    assert receipt["sha256"] not in api.get("export/incidents").text
    assert api.get("evidence/1/manifest").status_code == 403
    assert api.post("reports", json=report("incidents", 1)).status_code == 403
    signin(api, "manager")
    ok(grants(api, "editor"))
    assert api.get("incidents/1").status_code == 404
    signin(api, "editor")
    assert ok(api.get("incidents/1"))["can_manage"]
    signin(api, "operator")
    ok(grants(api, None))
    assert any(row["action"] == "incident.access" for row in ok(api.get("audit"))["items"])
    with db.Session(db.engine) as session:
        assert db.check_audit(session)


def test_snapshot_sources_rechecked_after_revocation_in_same_session(api):
    account(api, "analyst")
    linked_case(api)
    ok(grants(api, readers=["analyst"]))
    admin = {"Cookie": "session=" + api.cookies["session"]}
    signin(api, "analyst")
    private = [
        ("incidents", 1),
        ("alerts", 1),
        ("evidence", 1),
        ("rules", "CS-001"),
        ("incidents", None),
        ("alerts", None),
        ("evidence", None),
        ("overview", None),
    ]
    for scope, key in private:
        record = ok(api.post("reports", json=report(scope, key)))
        assert "_members" not in json.dumps(record) and "_sources" not in record
        snapshot = ok(api.get(f"reports/{record['id']}"))
        assert snapshot["data"] == record["data"] and not snapshot["newer_evidence"]
    shared = ok(api.post("reports", json=report("events", 1)))
    for name, internal in (
        ("reports", "_sources"),
        ("incidents", "_members"),
        ("alerts", "_linked_after_report"),
        ("hunts", "incident_ids"),
    ):
        assert ok(api.get(name, params={"q": internal}))["total"] == 0
    assert ok(api.get("incidents?q=Private"))["total"] == 1
    assert ok(api.get("reports?limit=1"))["total"] == len(private) + 1
    assert len(ok(api.get("export/reports"))) == len(private) + 1
    ok(grants(api, headers=admin))
    for key in range(1, len(private) + 1):
        assert api.get(f"reports/{key}").status_code == 404
        assert ok(api.get(f"reports?q=id:{key}"))["total"] == 0
        for fmt in ("json", "csv", "md", "html"):
            result = api.get(f"export/reports?q=id:{key}&format={fmt}")
            assert result.is_success and "Reviewed source" not in result.text
    assert ok(api.get("reports?limit=1"))["total"] == 1
    assert ok(api.get("export/reports")) == [shared]
    assert api.get("evidence/1/manifest").status_code == 404
    assert ok(api.get("reports", headers=admin))["total"] == len(private) + 1


def test_snapshot_created_before_an_alert_becomes_private(api):
    account(api, "analyst")
    raw = (db.ROOT / "sample-data/log-ssh.txt").read_bytes()
    ok(api.post("ingest?format=ssh", files={"file": ("lab", raw)}))
    for scope, key in (("alerts", 1), ("alerts", None), ("overview", None), ("rules", "CS-001")):
        ok(api.post("reports", json=report(scope, key)))
    admin = {"Cookie": "session=" + api.cookies["session"]}
    signin(api, "analyst")
    assert ok(api.get("reports"))["total"] == 4
    ok(api.post("incidents", headers=admin, json={"title": "assignment", "alert_ids": [1]}))
    assert ok(api.get("reports"))["total"] == 0
    ok(grants(api, readers=["analyst"], headers=admin))
    assert ok(api.get("reports"))["total"] == 4


def test_legacy_objects_fail_closed_and_lab_requires_membership(api):
    account(api, "analyst")
    ok(api.post("lab/seed"))
    with db.Session(db.engine) as session, session.begin():
        case = session.get(db.Incident, 1)
        case.data = {k: v for k, v in case.data.items() if k != "_members"}
        first = session.get(db.Report, 1)
        first.data = {k: v for k, v in first.data.items() if k != "_sources"}
    assert ok(api.get("incidents/1"))["access"]["manager"] is None
    assert ok(api.get("reports/1"))["id"] == 1
    admin = {"Cookie": "session=" + api.cookies["session"]}
    signin(api, "analyst")
    assert api.get("incidents/1").status_code == 404
    assert api.get("lab/1").status_code == 404
    assert ok(api.get("lab"))["total"] == 0
    assert ok(api.get("reports"))["total"] == 0
    ok(grants(api, "analyst", headers=admin))
    assert ok(api.get("incidents/1"))["can_manage"]
    assert ok(api.get("lab/1"))["incident_id"] == 1
    assert {row["incident_id"] for row in ok(api.get("lab"))["items"]} == {1}
    assert api.get("reports/1").status_code == 404  # Unknown prior snapshot provenance.
    assert ok(api.post("reports", json=report("incidents", 1)))["id"] > 1


def test_same_bytes_have_separate_case_intakes_and_custody(api):
    account(api, "member")
    for title in ("Collection", "Review"):
        case = ok(api.post("incidents", json={"title": title}))
        ok(intake(api, case["id"]))
    ok(grants(api, editors=["member"], key=2))
    first = ok(api.get("evidence/1/manifest"))
    second = ok(api.get("evidence/2/manifest"))
    assert first["sha256"] == second["sha256"] and first["chain_head"] != second["chain_head"]
    signin(api, "member")
    assert api.get("evidence/1/manifest").status_code == 404
    assert ok(api.get("evidence"))["total"] == 1
    assert ok(api.post("evidence/2/transfer", json={"owner": "member"}))["owner"] == "member"
    signin(api, "operator")
    assert ok(api.get("evidence/1/manifest")) == first


@pytest.mark.parametrize("revoke_role", [True, False])
def test_queued_import_rechecks_role_without_transferring_case_rights(
    api, monkeypatch, revoke_role
):
    actor = account(api, "analyst", "SOC Analyst")

    def sample(kind, minute):
        return dict(
            timestamp=f"2026-12-12T12:{minute:02}:00Z",
            event_type=kind,
            host="training",
            username="user",
            source_ip="192.0.2.51",
            message=f"sample-{minute}",
        )

    initial = json.dumps([sample("login_success", 0), sample("account_change", 15)]).encode()
    late = json.dumps([sample("login_success", 14)]).encode()
    ok(api.post("ingest?format=json", files={"file": ("training.json", initial)}))
    alert = ok(api.get("alerts?rule_id=CS-012"))["items"][0]
    ok(api.post("incidents", json={"title": "Private review", "alert_ids": [alert["id"]]}))
    ok(grants(api, editors=["analyst"]))
    admin = {"Cookie": "session=" + api.cookies["session"]}
    signin(api, "analyst")
    snapshot = ok(api.post("reports", json=report("incidents", 1)))
    manager = main.app.state.jobs
    # Hold the accepted job outside the writer, then revoke in ordinary API transactions.
    queued = []
    ready = threading.Event()
    original = manager.queue.put_nowait

    def pause(key):
        queued.append(key)
        ready.set()

    with monkeypatch.context() as patches:
        patches.setattr(manager.queue, "put_nowait", pause)
        submission = ok(
            api.post(
                "ingest/jobs?format=json",
                files={"file": ("training.json", late)},
            )
        )
        assert ready.wait(3) and queued == [submission["id"]]
    ok(grants(api, headers=admin))
    assert api.get("incidents/1").status_code == 404
    if revoke_role:
        ok(api.patch(f"users/{actor['id']}", headers=admin, json={"role": "Viewer"}))
    manager.loop.call_soon_threadsafe(original, submission["id"])
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        with db.Session(db.engine) as session:
            status = session.scalar(
                select(db.Attempt.data["status"].as_string()).where(
                    db.Attempt.id == submission["id"]
                )
            )
            if status == ("failed" if revoke_role else "completed"):
                break
        time.sleep(0.01)
    else:
        pytest.fail("Import owner permission change not enforced")
    cases = ok(api.get("incidents/1", headers=admin))
    if revoke_role:
        assert api.get("ingest/jobs").status_code == 401
        assert ok(api.get("events", headers=admin))["total"] == 2
        assert set(cases["event_ids"]) == {1, 2}
    else:
        # Correlation is a service action on shared events. It may add case
        # support while the submitting analyst sees only a job receipt.
        assert set(cases["event_ids"]) == {1, 2, 3}
        assert ok(api.get(f"reports/{snapshot['id']}", headers=admin))["newer_evidence"]
        assert api.get(f"reports/{snapshot['id']}").status_code == 404
        assert api.get(f"alerts/{alert['id']}").status_code == 404
        assert alert["id"] not in ok(api.get("events/3"))["alert_ids"]
        for endpoint in ("attempts", "ingest/jobs", f"ingest/jobs/{submission['id']}"):
            data = json.dumps(ok(api.get(endpoint)))
            assert all(
                field not in data for field in ("Private review", "incident_id", "alert_ids")
            )
