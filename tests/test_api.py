import json
import secrets
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest
from fastapi import HTTPException
from typer.testing import CliRunner

from backend import analysis, auth, backup, db, operations
from backend.cli import app
from backend.db import Session
from backend.search import render


def ok(response):
    assert response.status_code == 200, response.text[:250]
    return response.json()


def post(c, path, **kw):
    return ok(c.post(path, json=kw))


def load(c, path, data):
    return ok(c.post(path, files={"file": ("../copy.txt", data)}))


def ssh(c):
    return load(c, "ingest?format=ssh", (db.ROOT / "sample-data/log-ssh.txt").read_bytes())


def test_boundary(api):
    c = api
    assert ok(c.get("health"))["database"]
    assert ok(c.get("me"))["role"] == auth.ADMIN
    assert "X-Request-ID" in c.get("health").headers
    assert "password_hash" not in c.get("users").text
    assert c.post("logout", headers={"Origin": "https://other.invalid"}).status_code == 403
    assert c.post("hunts", json={"q": "x" * 65536}).status_code == 413
    assert c.get("events?limit=500").status_code == 422
    assert c.get("not-found").status_code == 404
    assert c.patch("users/1", json={"role": "Viewer"}).status_code == 422
    assert c.post("password", json={"password": c.key, "current": "bad"}).status_code == 403
    secret = secrets.token_urlsafe(24)
    post(c, "password", current=c.key, password=secret)
    assert c.get("users").status_code == 401
    assert c.post("login", json={"username": "operator", "password": c.key}).status_code == 401
    post(c, "login", username="operator", password=secret)
    post(c, "logout")
    assert c.get("events").status_code == 401
    assert c.get("audit").status_code == 401
    assert c.get("export/events").status_code == 401
    assert c.get("http://testserver/docs").status_code == 200
    assert "/api/v1/ingest" in ok(c.get("http://testserver/openapi.json"))["paths"]


@pytest.mark.parametrize(
    "role,allowed,denied",
    [
        ("Viewer", None, "incidents"),
        ("SOC Analyst", "assets", "users"),
        ("Incident Responder", "incidents", "assets"),
        ("Digital Forensics Analyst", "files", "hunts"),
        ("Threat Intelligence Analyst", "indicators", "incidents"),
    ],
)
def test_roles(api, role, allowed, denied):
    c = api
    key = secrets.token_urlsafe(18)
    person = post(c, "users", username="member", password=key, role=role)
    assert person["enabled"] and "password" not in person
    admin = c.cookies["session"]
    post(c, "login", username="member", password=key)
    token = c.cookies["session"]
    assert c.post(denied, json={}).status_code == 403
    assert c.get("audit/1").status_code == 403
    assert c.get("users").status_code == 403
    if allowed == "files":
        assert load(c, "files", b"SENTINEL_TEST")["matches"] == ["LabMarker"]
    elif allowed:
        post(
            c,
            allowed,
            host="lab",
            title="Authorized",
            value="test.example",
            source="exercise",
            type="domain",
        )
    else:
        for resource in ["evidence", "files", "network", "reports"]:
            assert c.get("export/" + resource).status_code == 403
        ok(c.get("events"))
    c.cookies.clear()
    c.cookies.set("session", admin)
    ok(c.patch("users/2", json={"enabled": False}))
    c.cookies.clear()
    c.cookies.set("session", token)
    assert c.get("events").status_code == 401


def test_ingest_case_and_export(api):
    c = api
    assert ssh(c)["alerts"] == 2
    assert ssh(c)["duplicates"] == 6
    assert ok(c.get("events?q=host:lab-gateway&limit=1"))["total"] == 6
    assert ok(c.get("events", params={"q": "unmatched quote '"}))["total"] == 0
    assert ok(c.get("events?alert_id=1"))["total"] == 5
    assert c.patch("alerts/1", json={"severity": "low"}).status_code == 422
    ok(
        c.patch(
            "alerts/1", json={"severity": "medium", "reason": "reviewed", "note": "Confirmed lab"}
        )
    )
    assert c.post("alerts/batch", json={"ids": [1, 24], "status": "Resolved"}).status_code == 404
    assert ok(c.get("alerts/1"))["status"] == "New"
    assert post(c, "alerts/batch", ids=[1, 2], status="Acknowledged")["updated"] == 2
    case = post(c, "incidents", title="Sign-in review", alert_ids=[1, 2])
    assert len(case["event_ids"]) == 6
    assert c.post("incidents", json={"title": "Repeated", "alert_ids": [1]}).status_code == 409
    assert ok(c.get("incidents"))["total"] == 1
    case = ok(
        c.patch(
            "incidents/1",
            json={
                "tasks": ["Check context"],
                "decision": "Confirm source",
                "note": "Review",
                "status": "Triage",
            },
        )
    )
    assert len(case["timeline"]) >= 12
    assert ok(c.get("alerts/2"))["incident_id"] == 1
    post(c, "reports", title="Review", resource="incidents", target_id=1)
    for fmt in ("html", "json", "md", "csv"):
        r = c.get("export/reports?format=" + fmt)
        assert r.status_code == 200 and "Sign-in review" in r.text
    assert "raw_event" not in c.get("export/events").text
    assert "'=1" in render([{"title": "=1"}], "csv")[0]
    assert "<script>" not in render([{"title": "<script>"}], "html")[0]
    assert c.post("lab/seed").status_code == 409


def test_ingest_partial_and_replay(api):
    c = api
    raw = [
        dict(
            timestamp="2026-11-01T00:00:00Z",
            host="alpha",
            source_ip="192.0.2.2",
            message="activity",
        )
    ]
    result = load(c, "ingest?format=jsonl", (json.dumps(raw[0]) + "\ninvalid").encode())
    assert result["accepted"] == result["rejected"] == 1 and result["alerts"] == 0
    assert load(c, "indicators/import", b"type,value,source\nip,192.0.2.2,lab")["accepted"] == 1
    assert post(c, "rescan")["alerts"] == 1
    assert post(c, "rescan")["alerts"] == 0
    ok(c.patch("indicators/1", json={"status": "inactive"}))
    assert c.post("indicators", json=dict(type="ip", value="bad", source="lab")).status_code == 422
    assert (
        c.post(
            "indicators", json=dict(type="url", value="https://test.invalid/?x=123", source="lab")
        ).status_code
        == 422
    )
    post(c, "assets", host="alpha", expected=False)
    assert ok(c.get("assets/1"))["last_event"].startswith("2026-11")
    post(c, "hunts", title="alpha", q="host:alpha")
    assert ok(c.patch("hunts/1", json={"notes": "Review context"}))["notes"]
    assert ok(c.get("events?host=alpha"))["total"] == 1
    assert c.post("ingest?format=unsupported", files={"file": ("x", b"x")}).status_code == 422
    assert post(c, "reviews", source="lab", firewall="disabled")["results"][0]["priority"] == "high"


def test_rules_and_lab(api):
    c = api
    d = dict(
        kind="sigma",
        definition=(db.ROOT / "sample-data/log-sigma.yml").read_text(),
        source="lab",
        license="MIT",
    )
    assert post(c, "rules/preview", **d)["synthetic_matches"] > 0
    rule = post(c, "rules", **d)
    assert ok(c.patch("rules/" + rule["id"], json={"enabled": False}))["enabled"] is False
    assert c.post("rules", json=d).status_code == 409
    assert (
        post(c, "rules/preview", kind="yara", definition=analysis.MARKER)["synthetic_matches"] == 1
    )
    assert post(c, "lab/seed")["accepted"] > 2000
    assert post(c, "lab/seed")["accepted"] == 0
    stats = ok(c.get("overview"))
    assert stats["training"] and sum(stats["sources"].values()) == stats["period"]
    assert stats["open"] == ok(c.get("alerts?status=open&hours=24"))["total"]
    assert sum(i["alerts"] for i in stats["series"]) == sum(stats["severity"].values())
    assert ok(c.get("lab"))["total"] == 30
    assert ok(c.get("network/1"))["packet_count"] == 6
    assert c.post("network", files={"file": ("bad", b"broken")}).status_code == 422
    assert load(c, "network", analysis.demo_pcap())["packet_count"] == 6
    for scope in [
        "overview",
        "events",
        "alerts",
        "rules",
        "evidence",
        "files",
        "network",
        "indicators",
    ]:
        assert post(c, "reports", resource=scope, title=scope)["training"]


def test_chain_and_backup(api, tmp_path):
    c = api
    post(c, "incidents", title="Evidence")
    ev = load(c, "evidence?source=lab&incident_id=1", b"original")
    assert ev["name"] == "copy.txt" and ev["sha256"] == db.digest(b"original")
    assert post(c, "evidence/1/verify")["valid"]
    assert post(c, "evidence/1/transfer", owner="other")["owner"] == "other"
    snap = tmp_path / "snapshot"
    assert backup.snapshot(snap) == backup.restore(snap, tmp_path / "new") == 2
    with closing(sqlite3.connect(tmp_path / "new/sentinel.sqlite")) as conn:
        assert conn.execute("select count(*) from sessions").fetchone()[0] == 0
        assert conn.execute("pragma integrity_check").fetchone()[0] == "ok"
        name = conn.execute("select blob from evidence").fetchone()[0]
    assert (tmp_path / "new" / name).read_bytes() == b"original"
    (snap / name).write_bytes(b"changed")
    with pytest.raises(ValueError):
        backup.restore(snap, tmp_path / "bad")
    (db.DATA / name).write_bytes(b"modified")
    assert not post(c, "evidence/1/verify")["valid"]
    (db.DATA / name).write_bytes(b"original")
    with Session(db.engine) as s, s.begin():
        assert db.check_audit(s)
        ev = s.get(db.Evidence, 1)
        ev.data = {**ev.data, "custody": ev.data["custody"][1:]}
        s.get(db.Audit, 1).data = {}
    with Session(db.engine) as s:
        assert not db.check_audit(s)
    assert not post(c, "evidence/1/verify")["valid"]


def test_concurrent_and_failure(api, monkeypatch):
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(ssh, [api, api]))
    assert sorted(r["accepted"] for r in results) == [0, 6]
    assert ok(api.get("alerts"))["total"] == 2
    post(api, "incidents", title="test")
    before = list(db.DATA.iterdir())

    def fail(*a, **kw):
        raise HTTPException(503, "Simulated failure")

    monkeypatch.setattr(operations, "custody", fail)
    assert (
        api.post(
            "evidence?incident_id=1&source=lab", files={"file": ("sample", b"sample")}
        ).status_code
        == 503
    )
    assert sorted(before) == sorted(db.DATA.iterdir())
    assert ok(api.get("evidence"))["total"] == 0

    def offline(*a, **kw):
        raise db.sa.exc.OperationalError("offline", None, Exception())

    monkeypatch.setattr(Session, "scalar", offline)
    assert api.get("health").status_code == 503


def test_cli_and_limits(api):
    cli = CliRunner()
    for cmd in [
        ["rule", "sample-data/log-sigma.yml"],
        ["hashes", "sample-data/log-ssh.txt"],
        ["report"],
        ["status"],
        ["ingest", "sample-data/log-ssh.txt", "--admin", "operator", "--format", "ssh"],
    ]:
        result = cli.invoke(app, cmd)
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)
    api.app.state.attempts.extend([__import__("time").monotonic()] * 30)
    assert api.post("login", json={}).status_code == 429


def test_descriptive_and_stix(api):
    from backend.intelligence import spikes

    assert spikes([5] * 23 + [11])["review"]
    assert not spikes([5] * 23 + [10])["review"]
    assert ok(api.get("statistics"))["experimental"]
    bundle = {
        "type": "bundle",
        "objects": [
            {
                "id": "ipv4-addr--cc82addd-6f4f-4290-9c9f-564cb866408b",
                "type": "ipv4-addr",
                "spec_version": "2.1",
                "value": "192.0.2.9",
            }
        ],
    }
    load(api, "indicators/import", json.dumps(bundle).encode())
    ssh(api)
    obj = ok(api.get("indicators/1"))
    assert len(obj["event_ids"]) == 6 and obj["status"] == "inactive"
    bundle["objects"][0]["object_marking_refs"] = ["example"]
    assert (
        api.post(
            "indicators/import", files={"file": ("marked", json.dumps(bundle).encode())}
        ).status_code
        == 422
    )


def test_new_cli_workspace(api):
    with db.Session(db.engine) as s, s.begin():
        s.execute(db.sa.delete(db.Ticket))
        s.execute(db.sa.delete(db.User))
    runner = CliRunner()
    first = runner.invoke(app, ["init", "--username", "owner", "--demo"])
    assert first.exit_code == 0
    assert len(json.loads(first.output)["password"]) >= 24
    assert runner.invoke(app, ["init", "--username", "owner"]).exit_code != 0
    assert runner.invoke(app, ["demo", "--admin", "owner"]).exit_code == 0
