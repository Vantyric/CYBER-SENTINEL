"""Run disposable, process-isolated SQLite and PostgreSQL measurements.

The caller supplies a clean source commit via --commit. Use separate files outside the checkout
for the generated result records. No application DATABASE_URL or evidence folder is used.
"""

import argparse
import hashlib
import json
import math
import os
import platform
import re
import resource
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from threading import Barrier
from time import perf_counter, process_time

from scripts.benchmark import BATCH, MIB, payload
from scripts.postgres_recovery import databases, pg_server, require

SIZES = (1000, 10000, 100000, 1000000)
ROUNDS = 100
MIX_BATCH = 25


def summary(samples):
    if not samples:
        raise ValueError("Missing measurements")
    ordered = sorted(samples)
    return {
        "count": len(samples),
        **{f"p{p}_ms": ordered[math.ceil(len(samples) * p / 100) - 1] for p in (50, 95, 99)},
        "samples_ms": samples,
    }


def source_fingerprint():
    paths = sorted([*Path("backend").glob("*.py"), *Path("scripts").glob("*.py"), Path("uv.lock")])
    digest = hashlib.sha256()
    for p in paths:
        digest.update(str(p).encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    return digest.hexdigest()


def measure(call):
    start = perf_counter()
    value = call()
    return value, round(1000 * (perf_counter() - start), 4)


def process_mib():
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(rss / (MIB if sys.platform == "darwin" else 1024), 2)


def server_sample(engine):
    """Sample cumulative CPU and summed RSS of dedicated database client backends."""
    if engine.name != "postgresql":
        return None
    from sqlalchemy import text

    with engine.connect() as conn:
        pids = conn.scalars(
            text(
                "SELECT pid FROM pg_stat_activity WHERE datname=current_database() AND backend_type='client backend'"
            )
        ).all()
    if not pids or not shutil.which("ps"):
        return None
    output = subprocess.run(
        ["ps", "-p", ",".join(map(str, pids)), "-o", "rss=,time="], capture_output=True, text=True
    )
    if output.returncode:
        return None
    rss = cpu = 0
    for line in output.stdout.splitlines():
        size, elapsed = line.split()
        rss += int(size)
        cpu += sum(float(x) * 60**i for i, x in enumerate(reversed(elapsed.split(":"))))
    return {
        "backends": len(pids),
        "rss_sum_mib": round(rss / 1024, 2),
        "cpu_seconds_since_connection": round(cpu, 2),
    }


def mixed(c, size):
    from backend import db, search

    base = "/api/v1/"
    jobs = ["read", "search", "write", "import"]
    barrier = Barrier(len(jobs), timeout=120)

    def request(kind, i):
        if kind == "read":
            row = c.get(base + "events/" + str(i + 1)).raise_for_status().json()
            require(row["id"] == i + 1, "Event read mismatch")
        elif kind == "search":
            rows = (
                c.get(base + "events", params={"host": f"lab-{i % 100:03}"})
                .raise_for_status()
                .json()
            )
            require(rows["total"] == size // 100, "Search mismatch")
        elif kind == "write":
            row = (
                c.post(
                    base + "hunts",
                    json={
                        "title": f"Review {i}",
                        "q": "event_type:account_change",
                        "notes": "Synthetic exercise",
                    },
                )
                .raise_for_status()
                .json()
            )
            require(row["title"] == f"Review {i}", "Saved search mismatch")
        else:
            data = b"\n".join(
                json.dumps(
                    {
                        "timestamp": 1799000000 + i * MIX_BATCH + j,
                        "host": "mixed",
                        "event_type": "service",
                        "message": f"Activity {i}-{j}",
                    }
                ).encode()
                for j in range(MIX_BATCH)
            )
            result = (
                c.post(base + "ingest?format=jsonl", files={"file": ("events.jsonl", data)})
                .raise_for_status()
                .json()
            )
            require(result["accepted"] == MIX_BATCH and not result["rejected"], "Import mismatch")

    def worker(kind):
        results = []
        try:
            for i in range(ROUNDS):
                barrier.wait()
                _, elapsed = measure(lambda: request(kind, i))
                results.append(elapsed)
        except BaseException:
            barrier.abort()
            raise
        return summary(results)

    before = process_time()
    t = perf_counter()
    with ThreadPoolExecutor(len(jobs)) as pool:
        futures = {k: pool.submit(worker, k) for k in jobs}
        results = {k: f.result() for k, f in futures.items()}
    wall = perf_counter() - t
    cpu = process_time() - before
    with db.Session(db.engine) as s:
        require(search.count(s, db.Hunt) == ROUNDS, "Lost hunt")
        require(search.count(s, db.Event) == size + MIX_BATCH * ROUNDS, "Lost event")
        require(db.check_audit(s), "Invalid audit chain")
    return {
        "workers": len(jobs),
        "rounds": ROUNDS,
        "batch_rows": MIX_BATCH,
        "wall_seconds": round(wall, 4),
        "client_cpu_seconds": round(cpu, 4),
        "requests_per_second": round(len(jobs) * ROUNDS / wall, 2),
        "requests": results,
        "audit_verified": True,
        "process_peak_mib": process_mib(),
    }


def experiment(size):
    from fastapi.testclient import TestClient
    from sqlalchemy import text

    from backend import auth, db, pipeline, search
    from backend.main import app

    db.migrate()
    batches = []
    with db.Session(db.engine) as s, s.begin():
        pipeline.initialize(s)
        secret = secrets.token_urlsafe(24)
        s.add(db.User(username="analyst", role="SOC Analyst", password_hash=auth.password(secret)))
    with db.Session(db.engine) as s:
        for begin in range(0, size, BATCH):
            end = min(begin + BATCH, size)
            raw = payload(begin, end)
            cpu = process_time()
            t = perf_counter()
            result = pipeline.ingest(s, raw, "jsonl", training=True)
            s.commit()
            elapsed = perf_counter() - t
            cpu = process_time() - cpu
            require(
                result["accepted"] == end - begin
                and not result["rejected"]
                and not result["duplicates"],
                "Unexpected batch count",
            )
            batches.append(
                {k: result[k] for k in ("accepted", "alerts", "parse_ms", "insert_ms", "detect_ms")}
                | {
                    "input_bytes": len(raw),
                    "elapsed_ms": round(1000 * elapsed, 3),
                    "cpu_ms": round(1000 * cpu, 3),
                }
            )
            if not end % 100000:
                print(f"{db.engine.name} {end:,} / {size:,}", file=sys.stderr, flush=True)
        require(
            search.count(s, db.Event) == size and search.count(s, db.Alert) == size // 1000,
            "Unexpected base counts",
        )
        s.commit()
        if db.engine.name == "sqlite":
            s.execute(text("PRAGMA wal_checkpoint(TRUNCATE)"))
            disk = (db.DATA / "sentinel.sqlite").stat().st_size
            server = sqlite3.sqlite_version
        else:
            disk = s.scalar(text("SELECT pg_database_size(current_database())"))
            server = s.scalar(text("SHOW server_version"))
    totals = {key: round(sum(r[key] for r in batches), 3) for key in batches[0]}
    report = {
        "engine": db.engine.name,
        "server_version": server,
        "size": size,
        "database_mib": round(disk / MIB, 2),
        "rows_per_second": round(size * 1000 / totals["elapsed_ms"], 2),
        "client_core_percent": round(100 * totals["cpu_ms"] / totals["elapsed_ms"], 2),
        "ingest_peak_mib": process_mib(),
        "totals": totals,
        "batches": batches,
        "pg_after_ingest": server_sample(db.engine),
    }
    with TestClient(app, base_url="https://testserver") as c:
        c.post("/api/v1/login", json={"username": "analyst", "password": secret}).raise_for_status()

        def lookup(i):
            page = (
                c.get("/api/v1/events", params={"host": f"lab-{i % 100:03}"})
                .raise_for_status()
                .json()
            )
            require(
                page["total"] == size // 100 and len(page["items"]) == min(size // 100, 25),
                "Invalid result",
            )

        report["first_api_search_ms"] = measure(lambda: lookup(0))[1]
        report["warm_search"] = summary([measure(lambda: lookup(i))[1] for i in range(ROUNDS)])
        page, scan = measure(
            lambda: c.get("/api/v1/events", params={"q": "Training"}).raise_for_status().json()
        )
        require(page["total"] == size, "Scan mismatch")
        report["text_scan_ms"] = scan
        report["mixed"] = mixed(c, size)
        report["pg_after_mixed"] = server_sample(db.engine)
    return report


def single(engine, size, bin_dir, commit):
    require("backend.db" not in sys.modules, "Start a clean interpreter")
    with ExitStack() as stack:
        root = Path(
            stack.enter_context(tempfile.TemporaryDirectory(prefix="sentinel-perf-"))
        ).resolve()
        require(shutil.disk_usage(root).free > size * 8192 + 512 * MIB, "Insufficient free space")
        os.environ.pop("DATABASE_URL", None)
        os.environ["SENTINEL_DATA"] = str(root / "workspace")
        if engine == "postgresql":
            if bin_dir is None:
                raise ValueError("PostgreSQL needs --postgres-bin")
            server = stack.enter_context(pg_server(bin_dir, root))
            url = stack.enter_context(databases(server, 1))[0]
            os.environ["DATABASE_URL"] = url
        from backend import db

        stack.callback(db.engine.dispose)
        require(db.engine.name == engine and db.DATA == root / "workspace", "Isolation guard")
        require(
            (engine == "sqlite" and Path(db.engine.url.database).parent == db.DATA)
            or (engine == "postgresql" and db.URL == url),
            "Unexpected database",
        )
        header = {
            "commit": commit,
            "source_sha256": source_fingerprint(),
            "started_utc": datetime.now(UTC).isoformat(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "python": platform.python_version(),
            "sqlalchemy": version("sqlalchemy"),
        }
        result = experiment(size)
        require(
            commit == "working-tree" or source_fingerprint() == header["source_sha256"],
            "Sources changed during trial",
        )
        return header | result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, choices=SIZES, default=list(SIZES[:3]))
    parser.add_argument("--engine", choices=["sqlite", "postgresql", "both"], default="both")
    parser.add_argument("--postgres-bin", type=Path)
    parser.add_argument(
        "--commit", default="working-tree", help="Supply the tested clean SHA for release evidence"
    )
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.commit != "working-tree" and not re.fullmatch("[a-f0-9]{40}", args.commit):
        parser.error("Expected full commit hash")
    if args.worker:
        print(json.dumps(single(args.engine, args.sizes[0], args.postgres_bin, args.commit)))
        return
    engines = ["sqlite", "postgresql"] if args.engine == "both" else [args.engine]
    if "postgresql" in engines and args.postgres_bin is None:
        parser.error("Provide --postgres-bin or use --engine sqlite")
    # Emit one complete JSON record per line so earlier trials survive an interruption.
    for engine in engines:
        for size in args.sizes:
            cmd = [
                sys.executable,
                "-m",
                "scripts.benchmark_pro",
                "--worker",
                "--engine",
                engine,
                "--sizes",
                str(size),
                "--commit",
                args.commit,
            ]
            if engine == "postgresql":
                cmd += ["--postgres-bin", str(args.postgres_bin)]
            result = json.loads(subprocess.check_output(cmd))
            print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
