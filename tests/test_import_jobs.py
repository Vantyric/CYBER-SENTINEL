"""API contracts for durable, cancellable local jobs using synthetic input only."""

import asyncio
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from backend import auth, db, jobs, main, parsers, pipeline

SAMPLE = (Path(__file__).resolve().parents[1] / "sample-data" / "log-ssh.txt").read_bytes()


@pytest.fixture()
def connect(tmp_path, monkeypatch):
    """Each test owns a database and may close/reopen the real application lifespan."""
    storage = sa.create_engine(f"sqlite:///{tmp_path / 'jobs.sqlite'}")

    @sa.event.listens_for(storage, "connect")
    def configure(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=15000")
        connection.execute("PRAGMA journal_mode=WAL")

    monkeypatch.setattr(db, "engine", storage)
    monkeypatch.setattr(db, "DATA", tmp_path)
    password = secrets.token_urlsafe(24)

    @contextmanager
    def open_client():
        with TestClient(main.app) as client:
            client.base_url = "http://testserver/api/v1/"
            client.key = password
            with db.Session(storage) as session, session.begin():
                if not session.scalar(sa.select(db.User.id).where(db.User.username == "operator")):
                    session.add(
                        db.User(
                            username="operator",
                            role=auth.ADMIN,
                            password_hash=auth.password(password),
                        )
                    )
            response = client.post("login", json={"username": "operator", "password": password})
            assert response.status_code == 200
            yield client

    yield open_client
    storage.dispose()


def submit(client, content=SAMPLE, **params):
    return client.post(
        "ingest/jobs",
        params={"format": "ssh", **params},
        files={"file": ("synthetic.log", content)},
    )


def finish(client, key, statuses=jobs.TERMINAL):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        response = client.get(f"ingest/jobs/{key}")
        assert response.status_code == 200, response.text
        result = response.json()
        if result["status"] in statuses:
            return result
        time.sleep(0.01)
    pytest.fail(f"Import job {key} did not reach {statuses}: {result}")


def assert_no_import_rows(client):
    for resource in ("events", "alerts", "imports"):
        assert client.get(resource).json()["total"] == 0


def assert_cleaned(token):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if not list((db.DATA / "pending-imports").glob(f"{token}.*")):
            return
        time.sleep(0.01)
    pytest.fail("Terminal job did not clean its saved input and progress")


def token_for(client, username, role):
    original = client.cookies.get("session")
    credentials = {"username": username, "password": secrets.token_urlsafe(24)}
    created = client.post("users", json={**credentials, "role": role})
    assert created.status_code == 200
    response = client.post("login", json=credentials)
    assert response.status_code == 200
    cookie = response.cookies["session"]
    client.cookies.set("session", original, domain="testserver.local", path="/")
    return cookie, created.json()["id"]


def test_accepted_job_completes_with_results_and_private_input_cleanup(connect):
    with connect() as client:
        token = uuid4()
        response = submit(client, token=token)
        assert response.status_code == 202
        submitted = response.json()
        assert submitted["attempt_id"] == submitted["id"]
        assert submitted["background"] is True and submitted["sha256"] == db.digest(SAMPLE)
        result = finish(client, submitted["id"])
        assert result["status"] == "completed"
        assert result["accepted"] == 6 and result["alerts"] == 2
        assert result["duplicates"] == 0 and result["rejected"] == 0
        assert result["processed"] == result["total"] == 6 and result["percent"] == 100
        assert result["started_at"] <= result["finished_at"]
        assert client.get("events").json()["total"] == 6
        assert client.get("ingest/jobs").json()["items"][0]["id"] == submitted["id"]
        assert_cleaned(token)
        assert client.post(f"ingest/jobs/{submitted['id']}/cancel").status_code == 409


def test_jobs_are_owner_bound_and_viewer_cannot_read_or_cancel(connect):
    with connect() as client:
        analyst, _ = token_for(client, "analyst", "SOC Analyst")
        viewer, _ = token_for(client, "observer", "Viewer")
        response = submit(client)
        assert response.status_code == 202
        key = response.json()["id"]
        finish(client, key)
        other = {"Cookie": f"session={analyst}"}
        assert client.get("ingest/jobs", headers=other).json() == {"items": [], "total": 0}
        assert client.get(f"ingest/jobs/{key}", headers=other).status_code == 404
        assert client.post(f"ingest/jobs/{key}/cancel", headers=other).status_code == 404
        assert (
            client.post(
                "ingest/jobs",
                params={"format": "ssh", "retry_of": key},
                files={"file": ("x", SAMPLE)},
                headers=other,
            ).status_code
            == 404
        )
        restricted = {"Cookie": f"session={viewer}"}
        assert client.get("ingest/jobs", headers=restricted).status_code == 403
        assert client.get(f"ingest/jobs/{key}", headers=restricted).status_code == 403
        assert client.post(f"ingest/jobs/{key}/cancel", headers=restricted).status_code == 403


@pytest.mark.parametrize("phase", ["parsing", "after_insertion"])
def test_cancel_rolls_back_partial_work_and_allows_same_bytes_retry(connect, monkeypatch, phase):
    entered, release = threading.Event(), threading.Event()
    target, name = (parsers, "parse") if phase == "parsing" else (pipeline, "correlate")
    original = getattr(target, name)

    def paused(*args, **kwargs):
        entered.set()
        assert release.wait(8), "Test did not release the import worker"
        return original(*args, **kwargs)

    with connect() as client:
        with monkeypatch.context() as patch:
            patch.setattr(target, name, paused)
            response = submit(client)
            assert response.status_code == 202
            key = response.json()["id"]
            try:
                assert entered.wait(8)
                current = client.get(f"ingest/jobs/{key}").json()
                assert current["status"] == "running"
                assert_no_import_rows(client)
                cancelled = client.post(f"ingest/jobs/{key}/cancel")
                assert cancelled.status_code == 202
                assert cancelled.json()["status"] == "cancelling"
            finally:
                release.set()
            result = finish(client, key)
            assert result["status"] == "cancelled"
            assert_no_import_rows(client)
        assert submit(client, content=SAMPLE + b"\n", retry_of=key).status_code == 409
        retry = submit(client, retry_of=key)
        assert retry.status_code == 202
        result = finish(client, retry.json()["id"])
        assert result["status"] == "completed" and result["accepted"] == 6
        assert result["retry_of"] == key


def test_cancel_checks_origin_without_waiting_for_worker_writer(connect, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    original = pipeline.correlate

    def paused(*args, **kwargs):
        entered.set()
        assert release.wait(8)
        return original(*args, **kwargs)

    monkeypatch.setattr(pipeline, "correlate", paused)
    with connect() as client:
        response = submit(client)
        assert response.status_code == 202
        key = response.json()["id"]
        try:
            assert entered.wait(8)
            for headers in (
                {"Origin": "https://untrusted.invalid"},
                {"Sec-Fetch-Site": "cross-site"},
            ):
                denied = client.post(f"ingest/jobs/{key}/cancel", headers=headers)
                assert denied.status_code == 403
            assert client.get(f"ingest/jobs/{key}").json()["status"] == "running"
            assert client.post(f"ingest/jobs/{key}/cancel").status_code == 202
        finally:
            release.set()
        assert finish(client, key)["status"] == "cancelled"


def test_failed_job_retries_identical_bytes_with_corrected_format(connect):
    with connect() as client:
        response = submit(client, format="json")
        assert response.status_code == 202
        key = response.json()["id"]
        assert finish(client, key)["status"] == "failed"
        assert_no_import_rows(client)
        assert submit(client, content=b"changed payload", retry_of=key).status_code == 409
        retried = submit(client, retry_of=key)
        assert retried.status_code == 202
        result = finish(client, retried.json()["id"])
        assert result["status"] == "completed" and result["accepted"] == 6
        assert submit(client, retry_of=retried.json()["id"]).status_code == 409


def test_completed_job_survives_reopen_without_replay(connect):
    with connect() as client:
        response = submit(client)
        assert response.status_code == 202
        key = response.json()["id"]
        result = finish(client, key)
        assert result["status"] == "completed"
    with connect() as reopened:
        restored = reopened.get(f"ingest/jobs/{key}").json()
        for field in ("status", "accepted", "alerts", "started_at", "finished_at", "restarts"):
            assert restored[field] == result[field]
        assert reopened.get("events").json()["total"] == 6
        assert reopened.get("attempts").json()["total"] == 1


def test_interrupted_job_rolls_back_and_replays_after_graceful_close(connect, monkeypatch):
    entered, release, exited, closing = (threading.Event() for _ in range(4))
    original_correlate, original_close = pipeline.correlate, jobs.Manager.close

    def paused(*args, **kwargs):
        entered.set()
        try:
            assert release.wait(8)
            return original_correlate(*args, **kwargs)
        finally:
            exited.set()

    async def close_notice(manager):
        task = asyncio.create_task(original_close(manager))
        await asyncio.sleep(0)
        closing.set()
        await task

    context = connect()
    client = context.__enter__()
    closed = threading.Event()

    def close_context():
        try:
            return context.__exit__(None, None, None)
        finally:
            closed.set()

    try:
        with monkeypatch.context() as patch:
            patch.setattr(pipeline, "correlate", paused)
            patch.setattr(jobs.Manager, "close", close_notice)
            response = submit(client)
            assert response.status_code == 202
            key = response.json()["id"]
            manager = main.app.state.jobs
            assert entered.wait(8)
            with ThreadPoolExecutor(1) as executor:
                shutdown = executor.submit(close_context)
                try:
                    assert closing.wait(8)
                    assert not shutdown.done() and not exited.is_set()
                finally:
                    release.set()
                shutdown.result(timeout=8)
    finally:
        release.set()
        if not closed.is_set():
            close_context()
    assert exited.is_set() and manager.task.done()
    with db.Session(db.engine) as session:
        row = session.get(db.Attempt, key)
        assert row.data["status"] == "queued" and row.data["interrupted"]
        assert session.scalar(sa.select(sa.func.count()).select_from(db.Event)) == 0
        assert (db.DATA / "pending-imports" / f"{row.token}.input").read_bytes() == SAMPLE
    with connect() as reopened:
        result = finish(reopened, key)
        assert result["status"] == "completed" and result["accepted"] == 6
        assert result["restarts"] == 1
        assert reopened.get("events").json()["total"] == 6


def test_recovery_rejects_changed_saved_input(connect, monkeypatch):
    token = uuid4()
    with monkeypatch.context() as patch:
        patch.setattr(jobs.Manager, "start", lambda self, pending: None)
        with connect() as client:
            response = submit(client, token=token)
            assert response.status_code == 202
            key = response.json()["id"]
    (db.DATA / "pending-imports" / f"{token}.input").write_bytes(b"altered saved bytes")
    with connect() as reopened:
        result = finish(reopened, key)
        assert result["status"] == "failed" and "changed" in result["error"]
        assert_no_import_rows(reopened)
        assert_cleaned(token)


def test_queued_cancellation_survives_restart(connect, monkeypatch):
    token = uuid4()
    with monkeypatch.context() as patch:
        patch.setattr(jobs.Manager, "start", lambda self, pending: None)
        with connect() as client:
            response = submit(client, token=token)
            assert response.status_code == 202
            key = response.json()["id"]
            assert client.post(f"ingest/jobs/{key}/cancel").status_code == 202
            assert (db.DATA / "pending-imports" / f"{token}.cancel").is_file()
    with connect() as reopened:
        assert finish(reopened, key)["status"] == "cancelled"
        assert_no_import_rows(reopened)
        assert_cleaned(token)


def test_queue_capacity_and_file_contracts_are_enforced(connect, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(jobs.Manager, "start", lambda self, pending: None)
        with connect() as client:
            assert submit(client, content=b"").status_code == 422
            assert submit(client, format="not-supported").status_code == 422
            assert submit(client, content=b"x" * (parsers.MAX_FILE + 1)).status_code == 422
            token = uuid4()
            first = submit(client, token=token)
            assert first.status_code == 202
            assert submit(client, token=token).status_code == 409
            for _ in range(jobs.MAX_PENDING - 1):
                assert submit(client).status_code == 202
            assert submit(client).status_code == 429
            assert client.get("ingest/jobs").json()["total"] == jobs.MAX_PENDING
            root = db.DATA / "pending-imports"
            assert len(list(root.glob("*.input"))) == jobs.MAX_PENDING
            assert root.stat().st_mode & 0o777 == 0o700
            assert all(path.stat().st_mode & 0o777 == 0o600 for path in root.glob("*.input"))


def test_unexpected_error_fails_job_without_stopping_next_job(connect, monkeypatch):
    original = pipeline.correlate
    invocations = 0

    def fail_once(*args, **kwargs):
        nonlocal invocations
        invocations += 1
        if invocations == 1:
            raise RuntimeError("Synthetic unexpected worker failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(pipeline, "correlate", fail_once)
    with connect() as client:
        first = submit(client)
        assert first.status_code == 202
        failed = finish(client, first.json()["id"])
        assert failed["status"] == "failed"
        assert "Synthetic unexpected" not in failed["error"]
        assert_no_import_rows(client)
        second = submit(client)
        assert second.status_code == 202
        result = finish(client, second.json()["id"])
        assert result["status"] == "completed" and result["accepted"] == 6


def test_owner_permissions_are_rechecked_before_recovered_job_runs(connect, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(jobs.Manager, "start", lambda self, pending: None)
        with connect() as client:
            analyst, actor_id = token_for(client, "analyst", "SOC Analyst")
            submitted = client.post(
                "ingest/jobs",
                params={"format": "ssh"},
                files={"file": ("x", SAMPLE)},
                headers={"Cookie": f"session={analyst}"},
            )
            assert submitted.status_code == 202
            key = submitted.json()["id"]
            assert client.patch(f"users/{actor_id}", json={"enabled": False}).status_code == 200
    with connect() as reopened:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            history = reopened.get("attempts").json()["items"]
            result = next(row for row in history if row["id"] == key)
            if result["status"] in jobs.TERMINAL:
                break
            time.sleep(0.01)
        assert result["status"] == "failed"
        assert_no_import_rows(reopened)


def test_failed_cancel_signal_does_not_claim_cancellation(connect, monkeypatch):
    entered, release = threading.Event(), threading.Event()
    original_correlate = pipeline.correlate

    def paused(*args, **kwargs):
        entered.set()
        assert release.wait(8)
        return original_correlate(*args, **kwargs)

    monkeypatch.setattr(pipeline, "correlate", paused)
    with connect() as client:
        original_write = main.app.state.jobs.write

        def unavailable(token, suffix, content):
            if suffix == "cancel":
                raise OSError("Synthetic storage failure")
            return original_write(token, suffix, content)

        monkeypatch.setattr(main.app.state.jobs, "write", unavailable)
        response = submit(client)
        assert response.status_code == 202
        key = response.json()["id"]
        try:
            assert entered.wait(8)
            assert client.post(f"ingest/jobs/{key}/cancel").status_code == 503
            assert client.get(f"ingest/jobs/{key}").json()["status"] == "running"
        finally:
            release.set()
        assert finish(client, key)["status"] == "completed"


def test_job_token_progress_does_not_report_unfinished_or_cancelled_as_completed(
    connect, monkeypatch
):
    token = uuid4()
    with monkeypatch.context() as patch:
        patch.setattr(jobs.Manager, "start", lambda self, pending: None)
        with connect() as client:
            response = submit(client, token=token)
            assert response.status_code == 202
            key = response.json()["id"]
            path = f"progress/{token}"
            pending = client.get(path).json()
            assert pending["stage"] == "queued" and pending["percent"] == 0
            assert client.post(f"ingest/jobs/{key}/cancel").status_code == 202
            assert client.get(path).json()["stage"] == "cancelling"
    with connect() as client:
        final = client.get(path).json()
        assert final["stage"] == "cancelled" and final["attempt_id"] == key


@pytest.mark.parametrize("cancel", [True, False])
def test_startup_commit_failure_retains_recovery_files(connect, monkeypatch, cancel):
    token = uuid4()
    with monkeypatch.context() as patch:
        patch.setattr(jobs.Manager, "start", lambda self, pending: None)
        with connect() as client:
            submitted = submit(client, token=token)
            assert submitted.status_code == 202
            key = submitted.json()["id"]
            if cancel:
                assert client.post(f"ingest/jobs/{key}/cancel").status_code == 202

    root = db.DATA / "pending-imports"
    if not cancel:
        (root / f"{token}.input").write_bytes(b"synthetic corruption")
    before = {p.name: p.read_bytes() for p in root.iterdir()}

    def fail_commit(session):
        raise sa.exc.OperationalError("COMMIT", None, RuntimeError("synthetic outage"))

    with monkeypatch.context() as patch:
        patch.setattr(db.Session, "commit", fail_commit)
        with pytest.raises(sa.exc.OperationalError), connect():
            pytest.fail("A failed recovery transaction should block startup")
    with db.Session(db.engine) as session:
        assert session.get(db.Attempt, key).data["status"] == "queued"
        assert db.check_audit(session)
    assert {p.name: p.read_bytes() for p in root.iterdir()} == before
    with connect() as client:
        final = finish(client, key)
        assert final["status"] == ("cancelled" if cancel else "failed")
        assert_no_import_rows(client)
        assert_cleaned(token)


def test_cleanup_requires_confirmed_terminal_state_or_missing_attempt(connect, monkeypatch):
    token, orphan = uuid4(), uuid4()
    with monkeypatch.context() as patch:
        patch.setattr(jobs.Manager, "start", lambda self, pending: None)
        with connect() as client:
            submitted = submit(client, token=token)
            assert submitted.status_code == 202
            key = submitted.json()["id"]
    root = db.DATA / "pending-imports"
    (root / f"{orphan}.input").write_bytes(SAMPLE)
    with db.Session(db.engine) as session, session.begin():
        row = session.get(db.Attempt, key)
        row.data = {**row.data, "status": "unknown"}
    with connect() as client:
        assert not (root / f"{orphan}.input").exists()
        assert (root / f"{token}.input").read_bytes() == SAMPLE
        assert_no_import_rows(client)


@pytest.mark.parametrize("restarts,expected", [(2, "completed"), (3, "failed")])
def test_recovery_restart_limit(connect, monkeypatch, restarts, expected):
    token = uuid4()
    with monkeypatch.context() as patch:
        patch.setattr(jobs.Manager, "start", lambda self, pending: None)
        with connect() as client:
            submitted = submit(client, token=token)
            assert submitted.status_code == 202
            key = submitted.json()["id"]
    with db.Session(db.engine) as session, session.begin():
        row = session.get(db.Attempt, key)
        row.data = {**row.data, "status": "running", "restarts": restarts}
    with connect() as client:
        result = finish(client, key)
        assert result["status"] == expected
        assert result["restarts"] == jobs.MAX_RESTARTS
        if expected == "failed":
            assert_no_import_rows(client)
        else:
            assert result["accepted"] == 6
        assert_cleaned(token)


@pytest.mark.parametrize("number,stage",[(28,"input"),(13,"input"),(5,"state")])
def test_private_spool_write_error_is_atomic(connect,monkeypatch,number,stage):
    import os
    original=os.replace
    with connect() as client:
        def deny(source,target):
            if str(target).endswith("."+stage):
                raise OSError(number,"synthetic storage fault")
            return original(source,target)
        with monkeypatch.context() as patch:
            patch.setattr(os,"replace",deny)
            assert submit(client).status_code==503
            assert not list((db.DATA/"pending-imports").iterdir())
            assert_no_import_rows(client)
        key=submit(client).raise_for_status().json()["id"]
        assert finish(client,key)["accepted"]==6


def test_checkpoint_failure_rolls_back_and_worker_continues(connect,monkeypatch):
    original=jobs.Manager.checkpoint
    def checkpoint(self,token,state):
        if state["stage"]=="detecting":
            raise OSError(28,"synthetic full disk during import")
        original(self,token,state)
    with connect() as client:
        with monkeypatch.context() as patch:
            patch.setattr(jobs.Manager,"checkpoint",checkpoint)
            key=submit(client).raise_for_status().json()["id"]
            assert finish(client,key)["status"]=="failed"
            assert_no_import_rows(client)
        key=submit(client,retry_of=key).raise_for_status().json()["id"]
        assert finish(client,key)["accepted"]==6
