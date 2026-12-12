"""Regression coverage for non-overwriting recovery, isolation and sample accounting."""

import json
import sqlite3
import sys
from contextlib import closing

import pytest

from backend import backup, db, pg_backup
from scripts import benchmark_pro


def make_snapshot(api, tmp_path):
    api.post("incidents", json={"title": "Recovery exercise"}).raise_for_status()
    api.post(
        "evidence?source=lab&incident_id=1", files={"file": ("test.txt", b"Synthetic observation")}
    ).raise_for_status()
    folder = tmp_path / "snapshot"
    assert backup.snapshot(folder) == 2
    return folder


def test_inventory_checked_against_evidence_table(api, tmp_path):
    folder = make_snapshot(api, tmp_path)
    path = folder / "manifest.json"
    manifest = json.loads(path.read_text())
    path.write_text(json.dumps({"sentinel.sqlite": manifest["sentinel.sqlite"]}))
    with pytest.raises(ValueError, match="Evidence inventory"):
        backup.restore(folder, tmp_path / "new")
    assert not (tmp_path / "new").exists()


def test_reject_path_or_symlink(api, tmp_path):
    folder = make_snapshot(api, tmp_path)
    blob = next(p for p in folder.iterdir() if len(p.name) == 48)
    original = tmp_path / "original"
    blob.rename(original)
    blob.symlink_to(original)
    with pytest.raises(ValueError, match="unsafe backup"):
        backup.restore(folder, tmp_path / "new")
    with pytest.raises(ValueError, match="blob"):
        backup.evidence_map([("../original", {})])
    assert not (tmp_path / "new").exists()
    assert original.read_bytes() == b"Synthetic observation"


def test_reject_snapshot_with_active_sessions(api, tmp_path):
    folder = make_snapshot(api, tmp_path)
    path = folder / "sentinel.sqlite"
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(
            "INSERT INTO sessions(key,user_id,expires) values(?,1,?)", ("synthetic", "2030")
        )
        conn.commit()
    manifest = folder / "manifest.json"
    manifest.write_text(
        json.dumps({**json.loads(manifest.read_text()), path.name: backup.fingerprint(path)})
    )
    with pytest.raises(ValueError, match="active sessions"):
        backup.restore(folder, tmp_path / "new")
    assert not (tmp_path / "new").exists()


def test_corrupt_original_and_existing_destination(api, tmp_path):
    folder = make_snapshot(api, tmp_path)
    with pytest.raises(FileExistsError):
        backup.restore(folder, folder)
    assert (folder / "manifest.json").is_file()
    blob = next(p for p in folder.iterdir() if len(p.name) == 48)
    (db.DATA / blob.name).write_bytes(b"Damaged test copy")
    with pytest.raises(ValueError, match="integrity mismatch"):
        backup.snapshot(tmp_path / "broken")
    assert not (tmp_path / "broken").exists()


def test_postgres_operations_refuse_sqlite(api, tmp_path):
    with pytest.raises(ValueError, match="PostgreSQL"):
        pg_backup.snapshot(tmp_path / "archive")
    with pytest.raises(ValueError, match="PostgreSQL"):
        pg_backup.restore(tmp_path / "archive", tmp_path / "new")
    assert not list(tmp_path.iterdir())


def test_projection_only_known_tables():
    names = [t.name for t in pg_backup.tables()]
    assert "sessions" not in names
    assert names.index("alerts") < names.index("alert_events")
    assert names.index("incidents") < names.index("evidence")
    assert names.index("users") < names.index("attempts")
    out, inp = pg_backup.projection(db.Evidence.__table__)
    assert 'ORDER BY "id"' in out.as_string()
    assert '"public"."evidence"' in inp.as_string()


def test_measurement_ranks_and_original_samples():
    sample = list(range(100, 0, -1))
    result = benchmark_pro.summary(sample)
    assert [result[f"p{p}_ms"] for p in (50, 95, 99)] == [50, 95, 99]
    assert result["samples_ms"] == sample
    with pytest.raises(ValueError):
        benchmark_pro.summary([])


def test_no_bench_against_bound_database(api):
    assert "backend.db" in sys.modules
    with pytest.raises(RuntimeError, match="clean interpreter"):
        benchmark_pro.single("sqlite", 1000, None, "working-tree")


def test_restore_and_recovery_are_private(api, tmp_path):
    folder = make_snapshot(api, tmp_path)
    out = tmp_path / "new"
    assert backup.restore(folder, out) == 2
    assert out.stat().st_mode & 0o777 == 0o700
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in out.iterdir())
