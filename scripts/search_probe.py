"""Measure three search shapes on an isolated, in-memory synthetic SQLite fixture."""

import hashlib
import json
import sqlite3
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import sqlalchemy as sa

from backend import db, search


def run():
    storage = sa.create_engine("sqlite://")
    db.Base.metadata.create_all(storage)
    size = 20000
    with db.Session(storage) as s:
        s.add(db.Source(id=1, fingerprint="probe"))
        s.flush()
        s.execute(
            sa.insert(db.Event),
            [
                dict(
                    timestamp="2026-12-12T00:00:00.000000+00:00",
                    batch=1,
                    host="training",
                    fingerprint=f"event-{i}",
                    data={"message": "review" if i % 4000 == 0 else "routine"},
                )
                for i in range(size)
            ],
        )
        s.commit()
        shapes = {
            "missing": ({"q": "absent"}, 0),
            "rare": ({"q": "review"}, 5),
            "full": ({"host": "training"}, size),
        }
        timings = {k: [] for k in shapes}
        for i in range(31):
            for name, (params, expected) in shapes.items():
                start = perf_counter_ns()
                page = search.search(s, "events", params)
                elapsed = (perf_counter_ns() - start) / 1e6
                if page["total"] != expected or len(page["items"]) != min(expected, 25):
                    raise RuntimeError("Wrong search totals")
                if i:
                    timings[name].append(round(elapsed, 4))
    storage.dispose()
    return {
        "sqlite": sqlite3.sqlite_version,
        "search_sha256": hashlib.sha256(Path(search.__file__).read_bytes()).hexdigest(),
        "rows": size,
        "median_ms": {k: round(median(v), 4) for k, v in timings.items()},
        "samples_ms": timings,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
