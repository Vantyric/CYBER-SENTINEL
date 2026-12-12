"""Fault injection at transaction boundaries must not lose saved input or stop the queue."""

import asyncio
import threading
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import OperationalError

from backend import auth, db, jobs, pipeline

CONTENT = (Path(__file__).resolve().parents[1] / "sample-data/log-ssh.txt").read_bytes()


@pytest.fixture()
def isolated_store(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/sentinel.sqlite")

    @event.listens_for(engine, "connect")
    def sqlite_options(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")

    db.Base.metadata.create_all(engine)
    with db.Session(engine) as session, session.begin():
        session.add(
            db.User(username="job-test", role=auth.ADMIN, password_hash="unused-test-hash")
        )
        pipeline.initialize(session)
    yield engine, tmp_path
    engine.dispose()


def outage():
    return OperationalError("COMMIT", None, RuntimeError("synthetic storage failure"))


def job_in(session, key):
    return next(
        (row for row in session.identity_map.values() if isinstance(row, db.Attempt) and row.id == key),
        None,
    )


def enqueue(manager, count=1):
    keys, tokens = [], []
    with db.Session(manager.engine, expire_on_commit=False) as session:
        user = session.get(db.User, 1)
        for _ in range(count):
            result = manager.submit(session, user, CONTENT, "ssh")
            keys.append(result["attempt_id"])
            tokens.append(session.get(db.Attempt, keys[-1]).token)
    return keys, tokens


def stored(engine, key):
    with db.Session(engine) as session:
        assert db.check_audit(session)
        return dict(session.get(db.Attempt, key).data), {
            model.__tablename__: session.scalar(select(func.count()).select_from(model))
            for model in (db.Event, db.Source, db.Alert, db.Link)
        }


def test_failed_final_commit_rolls_back_before_recording_failure(isolated_store, monkeypatch):
    engine, root = isolated_store

    async def scenario():
        manager = jobs.Manager(engine, root, asyncio.Lock())
        (key,), (token,) = enqueue(manager)
        injected = []

        class FaultSession(db.Session):
            def commit(self):
                row = job_in(self, key)
                if row and row.data["status"] == "completed" and not injected:
                    injected.append(True)
                    raise outage()
                return super().commit()

        monkeypatch.setattr(jobs, "Session", FaultSession)
        await asyncio.to_thread(manager.execute, key)
        result, counts = stored(engine, key)
        assert injected and result["status"] == "failed"
        assert all(value == 0 for value in counts.values())
        assert not manager.path(token, "input").exists()
        assert key not in manager.controls

    asyncio.run(scenario())


def test_lost_commit_ack_preserves_the_committed_success(isolated_store, monkeypatch):
    engine, root = isolated_store

    async def scenario():
        manager = jobs.Manager(engine, root, asyncio.Lock())
        (key,), (token,) = enqueue(manager)
        injected = []

        class FaultSession(db.Session):
            def commit(self):
                row = job_in(self, key)
                lose_ack = row and row.data["status"] == "completed" and not injected
                result = super().commit()
                if lose_ack:
                    injected.append(True)
                    raise outage()
                return result

        monkeypatch.setattr(jobs, "Session", FaultSession)
        await asyncio.to_thread(manager.execute, key)
        result, counts = stored(engine, key)
        assert injected and result["status"] == "completed" and result["accepted"] == 6
        assert "error" not in result
        assert counts["events"] == 6 and counts["imports"] == 1
        assert counts["alerts"] == 2 and counts["alert_events"] > 0
        with db.Session(engine) as session:
            actions = list(session.scalars(select(db.Audit.data["action"].as_string())))
        assert actions == ["ingest.queued", "ingest.completed"]
        assert not manager.path(token, "input").exists()

    asyncio.run(scenario())


@pytest.mark.parametrize("failure_point", ["initial_read", "outcome_commit"])
def test_unrecorded_outcome_keeps_input_and_consumer_continues(
    isolated_store, monkeypatch, failure_point
):
    engine, root = isolated_store

    async def scenario():
        manager = jobs.Manager(engine, root, asyncio.Lock())
        (blocked, following), (blocked_token, following_token) = enqueue(manager, count=2)
        next_finished = threading.Event()
        failures = []

        class FaultSession(db.Session):
            def get(self, entity, ident, **kwargs):
                if failure_point == "initial_read" and entity is db.Attempt and ident == blocked:
                    failures.append("read")
                    raise outage()
                return super().get(entity, ident, **kwargs)

            def commit(self):
                first = job_in(self, blocked)
                if (
                    failure_point == "outcome_commit"
                    and first
                    and first.data["status"] in ("completed", "failed")
                ):
                    failures.append("commit")
                    raise outage()
                second = job_in(self, following)
                finished = second and second.data["status"] == "completed"
                result = super().commit()
                if finished:
                    next_finished.set()
                return result

        monkeypatch.setattr(jobs, "Session", FaultSession)
        manager.start([])
        try:
            assert await asyncio.to_thread(next_finished.wait, 5), "The next job was stranded"
            assert not manager.task.done(), "The consumer must remain available"
        finally:
            await manager.close()
        first, counts = stored(engine, blocked)
        second, _ = stored(engine, following)
        assert len(failures) >= 2
        assert first["status"] == ("queued" if failure_point == "initial_read" else "running")
        assert manager.read(blocked_token, "input", len(CONTENT)) == CONTENT
        assert second["status"] == "completed" and second["accepted"] == 6
        assert counts["events"] == 6 and counts["imports"] == 1 and counts["alerts"] == 2
        assert not manager.path(following_token, "input").exists()

    asyncio.run(scenario())


@pytest.mark.parametrize("verification_available", [True, False])
def test_lost_enqueue_commit_ack_does_not_delete_the_durable_job_input(
    isolated_store, verification_available
):
    engine, root = isolated_store

    async def scenario():
        manager = jobs.Manager(engine, root, asyncio.Lock())
        injected = []

        class FaultSession(db.Session):
            def scalar(self, statement, **kwargs):
                if injected and not verification_available:
                    raise outage()
                return super().scalar(statement, **kwargs)

            def commit(self):
                queued = any(
                    isinstance(row, db.Attempt) and row.data["status"] == "queued"
                    for row in self.identity_map.values()
                )
                result = super().commit()
                if queued and not injected:
                    injected.append(True)
                    raise outage()
                return result

        with FaultSession(engine, expire_on_commit=False) as session:
            user = session.get(db.User, 1)
            try:
                manager.submit(session, user, CONTENT, "ssh")
            except OperationalError:
                # Returning an error is acceptable when acknowledgement is uncertain;
                # deleting input for an already committed queued job is not.
                pass
        with db.Session(engine) as session:
            row = session.scalar(select(db.Attempt))
            assert injected and row and row.data["status"] == "queued"
            assert manager.read(row.token, "input", len(CONTENT)) == CONTENT
            assert db.check_audit(session)

    asyncio.run(scenario())
