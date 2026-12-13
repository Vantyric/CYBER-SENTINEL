"""Evaluate the experimental anomaly ranker or inspect an authorized local Events JSON export."""

import argparse
import hashlib
import json
import math
import platform
import random
import tracemalloc
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter_ns

from backend import anomaly

MAX_BYTES = 4 * 1024 * 1024
# Disjoint host cohorts with independent seeds. Each series contains 16 observations per host.
COHORTS = {"train": (616, 64), "validation": (1471, 24), "test": (2983, 48)}
MODES = ("volume", "failures", "changes", "transfer")


@dataclass(frozen=True, slots=True)
class Example:
    host: str
    period: int
    vector: anomaly.Vector
    mode: str


def generate(split: str) -> list[Example]:
    """Generate synthetic observations from latent activity, independently of the model."""
    seed, hosts = COHORTS[split]
    rng = random.Random(seed)
    samples = []
    for host in range(hosts):
        activity = rng.randint(4, 18)
        for period in range(16):
            mode = "routine"
            if split != "train" and rng.random() < 0.12:
                mode = rng.choice(MODES)
            n = max(1, round(rng.gauss(activity, 3)))
            if mode == "volume":
                n += rng.randint(8, 24)
            failure_rate = rng.uniform(0.28, 0.8) if mode == "failures" else 0.07
            change_rate = rng.uniform(0.2, 0.7) if mode == "changes" else 0.03
            rows = []
            for _ in range(n):
                p = rng.random()
                kind = "activity"
                if p < failure_rate:
                    kind = "login_failed"
                elif p < failure_rate + change_rate:
                    kind = "security_change"
                rows.append(
                    {
                        "source_ip": f"192.0.2.{rng.randint(1, 12)}",
                        "event_type": kind,
                        "bytes_out": int(rng.lognormvariate(7, 1.2)) if rng.random() < 0.35 else 0,
                    }
                )
            if mode == "transfer":
                rows[0]["bytes_out"] += int(rng.lognormvariate(12, 1.7))
            samples.append(Example(f"{split}-{host}", period, anomaly.features(rows), mode))
    return samples


def counts(tp: int, fp: int, fn: int, tn: int) -> dict:
    def ratio(a, b):
        return round(a / b, 6) if b else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def measure(scored: list[tuple[float, str]], threshold: float) -> dict:
    positive = sum(mode != "routine" for _, mode in scored)
    tp = sum(score >= threshold and mode != "routine" for score, mode in scored)
    fp = sum(score >= threshold and mode == "routine" for score, mode in scored)
    return counts(tp, fp, positive - tp, len(scored) - positive - fp)


def threshold_on_validation(scored: list[tuple[float, str]]) -> float:
    """Group tied scores. Prefer fewer false positives, then a higher threshold for equal F1."""
    positive = sum(mode != "routine" for _, mode in scored)
    if not positive:
        raise ValueError("Validation requires a labeled shift")
    ranked = sorted(scored, reverse=True)
    tp = 0
    candidates = []
    for n, (score, mode) in enumerate(ranked, 1):
        tp += mode != "routine"
        if n < len(ranked) and ranked[n][0] == score:
            continue
        candidates.append((2 * tp / (positive + n), tp - n, score))
    return max(candidates)[2]


def describe(samples: list[Example]) -> dict:
    data = [[r.host, r.period, r.vector, r.mode] for r in samples]
    digest = hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()
    return {
        "windows": len(samples),
        "hosts": len({s.host for s in samples}),
        "positive": sum(s.mode != "routine" for s in samples),
        "feature_and_label_sha256": digest,
    }


def benchmark(estimator, train, validation, test):
    reference = [r.vector for r in train]
    start = perf_counter_ns()
    model = estimator(reference)
    fit_ms = (perf_counter_ns() - start) / 1e6
    tuning = [(model.score(r.vector), r.mode) for r in validation]
    threshold = threshold_on_validation(tuning)
    timings = []
    scored = []
    for row in test:
        start = perf_counter_ns()
        score = model.score(row.vector)
        timings.append(perf_counter_ns() - start)
        scored.append((score, row.mode))
    timings.sort()
    # Use a separate run so the allocator probe does not inflate the latency measurements.
    if tracemalloc.is_tracing():
        raise ValueError("Run evaluation without an existing allocator trace")
    tracemalloc.start()
    try:
        probe = estimator(reference)
        for row in test:
            probe.score(row.vector)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return {
        "threshold": threshold,
        "validation": measure(tuning, threshold),
        "test": measure(scored, threshold),
        "test_by_synthetic_shift": {
            mode: {
                "total": sum(label == mode for _, label in scored),
                "flagged": sum(label == mode and score >= threshold for score, label in scored),
            }
            for mode in MODES
        },
        "fit_ms": round(fit_ms, 4),
        "score_us": {
            f"p{p}": timings[math.ceil(p * len(timings) / 100) - 1] / 1000 for p in (50, 95, 99)
        },
        "fit_and_score_peak_python_bytes": peak,
    }


def evaluate():
    cohorts = {name: generate(name) for name in COHORTS}
    return {
        "scope": "Synthetic five-minute host windows only. No field accuracy estimate.",
        "python": platform.python_version(),
        "system": platform.system(),
        "machine": platform.machine(),
        "features": anomaly.FEATURES,
        "seeds": {k: v[0] for k, v in COHORTS.items()},
        "cohorts": {k: describe(v) for k, v in cohorts.items()},
        "forest_config": {
            "seed": anomaly.MODEL_SEED,
            "trees": anomaly.TREES,
            "sample": anomaly.SAMPLE,
        },
        "isolation_forest": benchmark(anomaly.Forest, **cohorts),
        "max_standardized_deviation": benchmark(anomaly.Baseline, **cohorts),
    }


def _unique(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError
    return row


def _reject_constant(_):
    raise ValueError


def read_export(path: Path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular Events export")
    with path.open("rb") as source:
        raw = source.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Export exceeds 4 MiB")
    try:
        rows = json.loads(
            raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_reject_constant
        )
    except (ValueError, RecursionError):
        raise ValueError("Expected UTF-8 Events JSON") from None
    return anomaly.rank(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("evaluate", help="Run a fixed synthetic held-out evaluation")
    local = commands.add_parser("score", help="Rank later windows using earlier observations")
    local.add_argument("export", type=Path, help="Private local Events JSON array")
    args = parser.parse_args(argv)
    try:
        result = evaluate() if args.command == "evaluate" else read_export(args.export)
    except OSError:
        parser.error("Cannot read local export")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
