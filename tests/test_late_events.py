"""Late synthetic observations enrich evidence without rewriting analyst decisions."""

import copy
import json
from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa

from backend import db, operations, pipeline

NOW = datetime(2026, 12, 12, 12, tzinfo=UTC)


@pytest.fixture()
def workspace():
    storage = sa.create_engine("sqlite://")
    with storage.begin() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        db.Base.metadata.create_all(connection)
    with db.Session(storage, expire_on_commit=False) as session:
        pipeline.initialize(session)
        session.commit()
        yield session
    storage.dispose()


def event(label, kind, seconds, **fields):
    return {
        "timestamp": (NOW + timedelta(seconds=seconds)).isoformat(),
        "event_type": kind,
        "host": "late-lab",
        "source_ip": "192.0.2.20",
        "username": "trainee",
        "message": label,
        **fields,
    }


def ingest(session, *records):
    result = pipeline.ingest(session, json.dumps(records).encode(), "json")
    session.commit()
    return result


def signal(session):
    return session.scalar(
        sa.select(db.Alert).where(db.Alert.data["rule_id"].as_string() == "CS-012")
    )


def observed(session, label):
    return session.scalar(sa.select(db.Event).where(db.Event.data["message"].as_string() == label))


def initial_signal(session):
    ingest(
        session,
        event("initial login", "login_success", -900),
        event("account change", "account_change", 0),
    )
    return signal(session)


def test_late_evidence_preserves_review_case_and_report(workspace):
    session = workspace
    alert = initial_signal(session)
    analyst = db.User(username="reviewer", role="Administrator")
    operations.change(
        session,
        analyst,
        "alerts",
        alert,
        {
            "status": "Resolved",
            "owner": "reviewer",
            "severity": "low",
            "reason": "Approved synthetic account exercise",
            "note": "Decision recorded before the delayed observation",
        },
    )
    case = operations.create(
        session, analyst, "incidents", {"title": "Reviewed exercise", "alert_ids": [alert.id]}
    )
    operations.change(
        session,
        analyst,
        "incidents",
        case,
        {"status": "Closed", "owner": "reviewer", "decision": "Authorized exercise"},
    )
    report = operations.create(
        session,
        analyst,
        "reports",
        {"title": "Original review", "resource": "incidents", "target_id": case.id},
    )
    session.commit()
    previous = copy.deepcopy(alert.view())
    case_before = copy.deepcopy(case.data)
    report_before = copy.deepcopy(report.data)
    initial_ids = set(alert.data["event_ids"])

    outcome = ingest(session, event("late nearer login", "login_success", -60))
    late_id = observed(session, "late nearer login").id
    assert outcome["accepted"] == 1 and outcome["alerts"] == 0
    assert set(alert.data["event_ids"]) == initial_ids | {late_id}
    assert set(
        session.scalars(sa.select(db.Link.event_id).where(db.Link.alert_id == alert.id))
    ) == (initial_ids | {late_id})
    for key in (
        "id",
        "created_at",
        "status",
        "owner",
        "severity",
        "notes",
        "minutes",
        "incident_id",
    ):
        assert alert.view()[key] == previous[key]
    assert alert.data["history"][:-1] == previous["history"]
    update = alert.data["history"][-1]
    assert update["actor"] == "service" and update["kind"] == "evidence"
    assert update["added_event_ids"] == [late_id]
    assert set(update["previous_event_ids"]) == initial_ids
    assert update["matched_event_ids"] == [late_id, observed(session, "account change").id]
    assert alert.data["evidence_policy"] == "cumulative"
    assert alert.data["first_observed"] == previous["first_observed"]
    assert alert.data["last_observed"] == previous["last_observed"]

    assert set(case.data["event_ids"]) == initial_ids | {late_id}
    assert set(
        session.scalars(sa.select(db.CaseEvent.event_id).where(db.CaseEvent.incident_id == case.id))
    ) == initial_ids | {late_id}
    for key in ("status", "owner", "severity", "alert_ids"):
        assert case.data[key] == case_before[key]
    assert case.data["timeline"][: len(case_before["timeline"])] == case_before["timeline"]
    assert any(
        item["kind"] == "evidence" and item.get("alert_id") == alert.id
        for item in case.data["timeline"][len(case_before["timeline"]) :]
    )
    assert report.data == report_before
    assert db.check_audit(session)


def test_repeated_replay_does_not_duplicate_evidence_or_history(workspace):
    session = workspace
    alert = initial_signal(session)
    late = event("late nearer login", "login_success", -1)
    ingest(session, late)
    original = copy.deepcopy(alert.data)
    assert len(original["event_ids"]) == 3
    audit_count = session.scalar(sa.select(sa.func.count()).select_from(db.Audit))
    outcome = ingest(session, late)
    assert outcome["accepted"] == 0 and outcome["duplicates"] == 1
    assert pipeline.correlate(session) == 0
    session.commit()
    assert alert.data == original
    assert session.scalar(sa.select(sa.func.count()).select_from(db.Audit)) == audit_count
    assert session.scalar(sa.select(sa.func.count()).select_from(db.Link)) == 4


@pytest.mark.parametrize(
    "seconds,fields",
    [
        (-901, {}),
        (0, {}),
        (1, {}),
        (-60, {"host": "different-lab"}),
        (-60, {"username": "different-user"}),
    ],
)
def test_non_supporting_late_event_does_not_enrich(workspace, seconds, fields):
    session = workspace
    alert = initial_signal(session)
    previous = copy.deepcopy(alert.data)
    ingest(session, event("unrelated late observation", "login_success", seconds, **fields))
    assert alert.data == previous
    assert pipeline.correlate(session) == 0
    session.commit()
    assert alert.data == previous


@pytest.mark.parametrize("seconds", [-900, -899, -1])
def test_valid_late_login_enriches_inclusive_window(workspace, seconds):
    session = workspace
    alert = initial_signal(session)
    ingest(session, event("late valid login", "login_success", seconds))
    late_id = observed(session, "late valid login").id
    assert late_id in alert.data["event_ids"]
    assert len(alert.data["event_ids"]) == 3
    assert alert.data["history"][-1]["matched_event_ids"] == [
        late_id,
        observed(session, "account change").id,
    ]


def test_late_event_can_create_previously_missing_signal(workspace):
    session = workspace
    ingest(session, event("account change", "account_change", 0))
    assert signal(session) is None
    ingest(session, event("late first login", "login_success", -900))
    alert = signal(session)
    assert alert is not None and alert.data["status"] == "New"
    assert alert.data["event_ids"] == [
        observed(session, "late first login").id,
        observed(session, "account change").id,
    ]


def test_case_already_contains_late_evidence_without_duplicate_link(workspace):
    session = workspace
    alert = initial_signal(session)
    analyst = db.User(username="reviewer", role="Administrator")
    rule = session.scalar(sa.select(db.Rule).where(db.Rule.key == "CS-012"))
    rule.data = {**rule.data, "enabled": False}
    ingest(session, event("late nearer login", "login_success", -60))
    late_id = observed(session, "late nearer login").id
    case = operations.create(
        session,
        analyst,
        "incidents",
        {"title": "Already observed", "alert_ids": [alert.id], "event_ids": [late_id]},
    )
    rule.data = {**rule.data, "enabled": True}
    assert pipeline.correlate(session) == 0
    session.commit()
    assert set(alert.data["event_ids"]) == set(case.data["event_ids"])
    assert (
        session.scalar(
            sa.select(sa.func.count())
            .select_from(db.CaseEvent)
            .where(db.CaseEvent.incident_id == case.id)
        )
        == 3
    )


def test_enrichment_rolls_back_with_failed_transaction(workspace, monkeypatch):
    session = workspace
    alert = initial_signal(session)
    analyst = db.User(username="reviewer", role="Administrator")
    case = operations.create(
        session, analyst, "incidents", {"title": "Atomic replay", "alert_ids": [alert.id]}
    )
    session.commit()
    previous = copy.deepcopy(alert.data)
    case_before = copy.deepcopy(case.data)

    def fail_audit(*args, **kwargs):
        raise ValueError("Simulated audit failure")

    monkeypatch.setattr(pipeline, "audit", fail_audit)
    with pytest.raises(ValueError, match="Simulated audit failure"):
        pipeline.ingest(
            session, json.dumps([event("late nearer login", "login_success", -60)]).encode(), "json"
        )
    session.rollback()
    assert alert.data == previous and case.data == case_before
    assert observed(session, "late nearer login") is None
    assert session.scalar(sa.select(sa.func.count()).select_from(db.Link)) == 3
    assert session.scalar(sa.select(sa.func.count()).select_from(db.CaseEvent)) == 2
