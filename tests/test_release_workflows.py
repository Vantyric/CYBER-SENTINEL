import io
import json
import sys
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from backend import db, evtx_worker, operations
from backend.cli import app


def test_review_report_and_export_pages(api):
    api.post("reviews", json={"source": "lab", "firewall": "enabled"}).raise_for_status()
    for i in range(11):
        api.post(
            "reports", json={"title": f"<{i}>", "resource": "reviews", "target_id": 1}
        ).raise_for_status()
    one, two = [api.get(f"export/reports?page={page}").raise_for_status() for page in (1, 2)]
    assert one.headers["X-Total-Count"] == "11" and one.headers["X-Page-Size"] == "10"
    assert len(one.json()) == 10 and len(two.json()) == 1 and two.headers["X-Page"] == "2"
    assert len({r["id"] for r in one.json() + two.json()}) == 11
    html = api.get("export/reports?format=html&lang=ar&page=2").text
    assert 'dir="rtl"' in html and "ملخص المراجعة" in html and "&lt;0&gt;" in html
    assert api.get("export/reports?page=0").status_code == 422
    assert api.get("export/reports?lang=no").status_code == 422
    assert api.get("export/reports?page=3").json() == []


def test_hunt_reports_do_not_preserve_reverse_links(api):
    api.post("hunts", json={"title": "lab", "q": "host:lab"}).raise_for_status()
    with db.Session(db.engine) as session, session.begin():
        row = session.get(db.Hunt, 1)
        row.data = {**row.data, "incident_ids": [12345]}
    for scope in ({}, {"target_id": 1}):
        data = api.post(
            "reports", json={"title": "Snapshot", "resource": "hunts", **scope}
        ).raise_for_status()
        assert "incident_ids" not in data.text and "host:lab" in data.text


@pytest.mark.parametrize(
    "name,body",
    [
        ("assets", {"expected": "yes"}),
        ("assets", {"sources": ["s" * 513]}),
        ("assets", {"host": " "}),
        ("alerts", {"severity": "unexpected"}),
        ("users", {"role": "other"}),
        ("hunts", {"q": "x" * 401}),
        ("alerts", {"status": "invalid"}),
        ("incidents", {"title": False}),
        ("indicators", {"confidence": 101}),
        ("hunts", {"hours": 87601}),
    ],
)
def test_domain_input_rejections(name, body):
    with pytest.raises(ValueError):
        operations.fields(name, body)


@pytest.mark.parametrize(
    "kind,value",
    [
        ("domain", "example."),
        ("hash", "wrong"),
        ("url", "file:///tmp"),
        ("url", "https://example.org/?note=private"),
        ("unsupported", "test"),
    ],
)
def test_indicator_rejection(kind, value):
    with pytest.raises(ValueError):
        operations.indicator(dict(type=kind, value=value, source="Test"))


def test_cli_snapshot_upgrade_no_overwrite(api, tmp_path, monkeypatch):
    run = CliRunner()
    archive = tmp_path / "archive"
    restored = tmp_path / "copy"
    for args in (["backup", str(archive)], ["restore", str(archive), str(restored)]):
        result = run.invoke(app, args)
        assert result.exit_code == 0 and json.loads(result.stdout)["files"] >= 1
    assert run.invoke(app, ["restore", str(archive), str(restored)]).exit_code != 0
    assert run.invoke(app, ["upgrade"]).exit_code == 0
    assert (
        run.invoke(app, ["pg-restore", str(archive), str(restored), "--database", "lab"]).exit_code
        != 0
    )
    assert (
        run.invoke(app, ["ingest", str(archive / "manifest.json"), "--admin", "missing"]).exit_code
        != 0
    )
    for args in (["status"], ["report"]):
        assert run.invoke(app, args).exit_code == 0


def test_evtx_projection_and_worker_limits(monkeypatch, capsys):
    event = {
        "System": {
            "Provider": {"#attributes": {"Name": "Synthetic"}},
            "EventID": 4624,
            "Computer": "test",
        },
        "EventData": {"TargetUserName": {"#text": "learner"}},
    }
    row = {
        "data": json.dumps({"Event": event}),
        "event_record_id": 42,
        "timestamp": "2026-01-01T10:00:00Z",
    }
    assert evtx_worker.convert(row)["TargetUserName"] == "learner"
    assert list(evtx_worker.encode([{}])) == ["null"]
    monkeypatch.setattr(evtx_worker, "limits", lambda: None)
    monkeypatch.setattr(
        evtx_worker, "PyEvtxParser", lambda *a, **k: SimpleNamespace(records_json=lambda: [row])
    )
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(b"sample")))
    evtx_worker.run()
    assert json.loads(capsys.readouterr().out)["Provider"] == "Synthetic"
    monkeypatch.setattr(evtx_worker, "MAX_OUTPUT", 1)
    with pytest.raises(ValueError):
        list(evtx_worker.encode([row]))


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX worker")
def test_yara_worker_literal_policy_and_limits(monkeypatch):
    from backend import yara_worker as worker
    from backend.analysis import MARKER

    # Never change the test process limits. The real bounded subprocess is covered separately.
    limits = []
    monkeypatch.setattr(worker.resource, "setrlimit", lambda k, v: limits.append(k))

    def scan(rules, data=b""):
        monkeypatch.setattr(
            sys,
            "stdin",
            SimpleNamespace(buffer=io.BytesIO(json.dumps(rules).encode() + b"\n" + data)),
        )
        return worker.scan()

    assert scan([MARKER], b"SENTINEL_TEST") == ["LabMarker"]
    assert scan([MARKER], b"placeholder") == []
    assert worker.resource.RLIMIT_CPU in limits
    for bad in [
        [],
        [MARKER] * 33,
        ["not a rule"],
        [MARKER.replace("$a }", "$b }")],
        [MARKER.replace("$a }", "2 of them }")],
        [MARKER.replace("condition:", '$a = "again" condition:')],
    ]:
        with pytest.raises(ValueError):
            scan(bad)
    with pytest.raises(ValueError):
        scan([MARKER], b"0" * (8 * 1024**2 + 1))


def test_logout_all_does_not_require_a_password_change(api):
    old = api.cookies.get("session")

    def sign_in():
        api.post("login", json={"username": "operator", "password": api.key}).raise_for_status()

    sign_in()
    assert old != api.cookies.get("session")
    api.post("logout-all", json={}).raise_for_status()
    assert api.get("me").status_code == 401
    api.cookies.set("session", old)
    assert api.get("me").status_code == 401
    api.cookies.clear()
    sign_in()
    assert api.get("me").status_code == 200
