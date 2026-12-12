"""Time a disposable on-disk SQLite workspace from the repository root. No user data."""

import json
import os
import resource
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median


def main():
    root = Path.cwd()
    sys.path.insert(0, str(root))
    with tempfile.TemporaryDirectory(prefix="sentinel-probe-") as folder:
        os.environ.pop("DATABASE_URL", None)
        os.environ.update(SENTINEL_DATA=folder, SECURE_COOKIE="0")
        credentials = json.loads(
            subprocess.check_output(
                [sys.executable, "-m", "backend.cli", "init", "--username", "probe", "--demo"]
            )
        )
        from fastapi.testclient import TestClient

        timings = {}

        def tick(key, start):
            timings.setdefault(key, []).append(round((time.perf_counter() - start) * 1000, 2))

        def size():
            return sum(p.stat().st_size for p in Path(folder).rglob("*") if p.is_file())

        start = time.perf_counter()
        from backend import db
        from backend.main import app

        with TestClient(app) as c:
            c.base_url = "http://testserver/api/v1/"
            c.get("health").raise_for_status()
            tick("app_import_to_health", start)

            def timed(key, path, method="GET", **kwargs):
                start = time.perf_counter()
                r = c.request(method, path, **kwargs)
                tick(key, start)
                r.raise_for_status()
                return r.json()

            def wait_for(key, states):
                deadline = time.monotonic() + 60
                while time.monotonic() < deadline:
                    result = c.get(f"ingest/jobs/{key}").raise_for_status().json()
                    if result["status"] in states:
                        return result
                    time.sleep(0.005)
                raise TimeoutError("job")

            def batch(index):
                raw = "".join(
                    f"2026-12-11T11:00:00Z bench{index} sshd[{i}]: Accepted password for learner{i} from 192.0.2.9 port 40000 ssh2\n"
                    for i in range(5000)
                ).encode()
                return timed(
                    "submit", "ingest/jobs?format=ssh", "POST", files={"file": ("trial.log", raw)}
                )["id"]

            for i in range(7):
                timed("warm_login" if i else "first_login", "login", "POST", json=credentials)
            case = c.get("incidents").json()["items"][0]["id"]
            report = (
                c.post(
                    "reports", json={"title": "timing", "resource": "incidents", "target_id": case}
                )
                .raise_for_status()
                .json()["id"]
            )
            before = size()
            during = []
            for i in range(3):
                start = time.perf_counter()
                key = batch(i)
                wait_for(key, ["running"])
                with ThreadPoolExecutor(1) as pool:
                    queued = pool.submit(
                        timed,
                        "busy_report_write",
                        "reports",
                        "POST",
                        json={"title": "queued", "resource": "incidents", "target_id": case},
                    )
                    result = wait_for(key, ["completed", "failed", "partial"])
                    tick("submit_to_commit_observed", start)
                    assert result["accepted"] == 5000, result["status"]
                    queued.result()
                key = batch(i + 10)
                wait_for(key, ["running"])
                during.append(size())
                start = time.perf_counter()
                c.post(f"ingest/jobs/{key}/cancel", json={}).raise_for_status()
                wait_for(key, ["cancelled"])
                tick("cancel_to_rollback_observed", start)
            for _ in range(9):
                for name, path in [
                    ("search", "events?q=learner4999"),
                    ("page", "events?host=bench1&page=20"),
                    ("case", f"incidents/{case}"),
                    ("report", f"reports/{report}"),
                ]:
                    result = timed(name, path)
                    if name in ("search", "page"):
                        assert result["items"]
                timed(
                    "idle_report_write",
                    "reports",
                    "POST",
                    json={"title": "idle", "resource": "incidents", "target_id": case},
                )
            assert c.get("events").json()["total"] == 17625
            print(
                json.dumps(
                    dict(
                        version=app.version,
                        python=sys.version.split()[0],
                        engine=db.engine.name,
                        initial_events=2625,
                        final_events=17625,
                        input_rows=5000,
                        disk_bytes=[before, *during, size()],
                        max_rss_native_units=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                        median_ms={k: round(median(v), 2) for k, v in timings.items()},
                        samples_ms=timings,
                    ),
                    indent=2,
                )
            )
        db.engine.dispose()


if __name__ == "__main__":
    main()
