"""Repeatable, synthetic local ingestion and indexed search benchmark.

Run via python -m scripts.benchmark. No connection to configured application data.
"""

import argparse
import hashlib
import json
import math
import os
import platform
import resource
import shutil
import sys
import tempfile
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import perf_counter, process_time

BATCH = 10_000
RUNS = 100
MIB = 1024**2


def payload(start, end):
    return b"\n".join(
        json.dumps(
            {
                "event_id": f"sample-{i}",
                "timestamp": 1797000000 + i,
                "host": f"lab-{i % 100:03}",
                "source_type": "linux",
                "event_type": "account_change" if i % 1000 == 0 else "service",
                "message": f"Training record {i}",
                "tags": ["synthetic"],
            },
            separators=(",", ":"),
        ).encode()
        for i in range(start, end)
    )


def measure(operation):
    operation(0)
    latencies = []
    for i in range(RUNS):
        start = perf_counter()
        operation(i)
        latencies.append(round((perf_counter() - start) * 1000, 4))
    ordered = sorted(latencies)
    return {
        **{f"p{p}_ms": ordered[math.ceil(len(ordered) * p / 100) - 1] for p in (50, 95, 99)},
        "samples_ms": latencies,
    }


def http_lookup(size):
    import secrets

    from fastapi.testclient import TestClient

    from backend.auth import password
    from backend.db import Session, User, engine
    from backend.main import app

    secret = secrets.token_urlsafe(24)
    with Session(engine) as db:
        db.add(User(username="benchmark", password_hash=password(secret), role="Viewer"))
        db.commit()
    origin = "http://127.0.0.1"
    with TestClient(app, base_url=origin, headers={"Origin": origin}) as client:
        client.post(
            "/api/v1/login", json={"username": "benchmark", "password": secret}
        ).raise_for_status()

        def authenticated(i):
            page = (
                client.get("/api/v1/events", params={"host": f"lab-{i % 100:03}"})
                .raise_for_status()
                .json()
            )
            if page["total"] != size // 100 or len(page["items"]) != min(25, size // 100):
                raise RuntimeError("Wrong authenticated search result")

        return measure(authenticated)


def run(size, directory, http):
    from sqlalchemy import text

    from backend.db import Alert, Event, Session, engine
    from backend.pipeline import ingest
    from backend.search import count, search

    batches = []
    with Session(engine) as db:
        for start in range(0, size, BATCH):
            end = min(start + BATCH, size)
            raw = payload(start, end)
            before = process_time()
            t = perf_counter()
            result = ingest(db, raw, "jsonl", training=True)
            db.commit()
            wall_ms = (perf_counter() - t) * 1000
            cpu_ms = (process_time() - before) * 1000
            if result["accepted"] != end - start or result["duplicates"] or result["rejected"]:
                raise RuntimeError("Unexpected batch counts")
            batches.append(
                {
                    **result,
                    "input_bytes": len(raw),
                    "wall_ms": round(wall_ms, 2),
                    "cpu_ms": round(cpu_ms, 2),
                }
            )
            if end % 100000 == 0:
                print(f"  {end:,} events imported", file=sys.stderr, flush=True)
        if count(db, Event) != size or count(db, Alert) != size // 1000:
            raise RuntimeError("Unexpected persisted totals")

        def host_lookup(i):
            page = search(db, "events", {"host": f"lab-{i % 100:03}"})
            if page["total"] != size // 100 or len(page["items"]) != min(25, size // 100):
                raise RuntimeError("Wrong indexed search result")

        indexed = measure(host_lookup)
        start = perf_counter()
        found = search(db, "events", {"q": "Training"})
        scan_ms = round(1000 * (perf_counter() - start), 2)
        if found["total"] != size:
            raise RuntimeError("Unexpected scan result")
        db.commit()
        db.execute(text("PRAGMA wal_checkpoint(TRUNCATE)"))
    totals = {
        k: round(sum(row[k] for row in batches), 2)
        for k in (
            "parse_ms",
            "detect_ms",
            "insert_ms",
            "wall_ms",
            "cpu_ms",
            "alerts",
            "input_bytes",
        )
    }
    report = {
        "size": size,
        "batches": batches,
        "totals": totals,
        "ingest_eps": round(size * 1000 / totals["wall_ms"], 1),
        "cpu_core_percent": round(100 * totals["cpu_ms"] / totals["wall_ms"], 1),
        "parse_eps": round(size * 1000 / totals["parse_ms"], 1),
        "detect_eps": round(size * 1000 / totals["detect_ms"], 1),
        "alerts_per_detection_second": round(totals["alerts"] * 1000 / totals["detect_ms"], 1),
        "database_mib": round((directory / "sentinel.sqlite").stat().st_size / MIB, 2),
        "host_search": indexed,
        "text_scan_ms": scan_ms,
    }
    if http:
        report["http_search"] = http_lookup(size)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report["process_peak_mib"] = round(rss / (MIB if sys.platform == "darwin" else 1024), 1)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sizes",
        type=int,
        nargs="+",
        choices=[1000, 10000, 100000, 1000000],
        default=[1000, 10000, 100000],
    )
    parser.add_argument(
        "--http", action="store_true", help="also measure authenticated TestClient queries"
    )
    args = parser.parse_args()
    if len(args.sizes) != 1:
        import subprocess

        results = []
        for n in args.sizes:
            command = [sys.executable, "-m", "scripts.benchmark", "--sizes", str(n)]
            if args.http:
                command.append("--http")
            results.append(json.loads(subprocess.check_output(command)))
        print(json.dumps(results, indent=2))
        return
    size = args.sizes[0]
    print(f"Benchmarking {size:,} events", file=sys.stderr, flush=True)
    with tempfile.TemporaryDirectory(prefix="cyber-sentinel-benchmark-") as tmp:
        directory = Path(tmp).resolve()
        if shutil.disk_usage(tmp).free < size * 4096 + 512 * MIB:
            raise RuntimeError("Insufficient space for a disposable benchmark")
        os.environ.pop("DATABASE_URL", None)
        os.environ["SENTINEL_DATA"] = str(directory)
        from backend.db import DATA, Session, engine, migrate
        from backend.pipeline import initialize

        if (
            DATA != directory
            or engine.name != "sqlite"
            or Path(engine.url.database).parent != directory
        ):
            raise RuntimeError("Refusing a non-temporary database")
        migrate()
        with Session(engine) as db:
            initialize(db)
            db.commit()
        report = {
            "utc": datetime.now(UTC).isoformat(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "logical_cpus": os.cpu_count(),
            "sqlalchemy": version("sqlalchemy"),
            "sqlite": engine.dialect.dbapi.sqlite_version,
            "source_sha256": {
                f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
                for f in (
                    "backend/db.py",
                    "backend/main.py",
                    "backend/auth.py",
                    "scripts/benchmark.py",
                    "backend/pipeline.py",
                    "backend/engine.py",
                    "backend/parsers.py",
                    "backend/search.py",
                )
            },
            **run(size, directory, args.http),
        }
        engine.dispose()
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
