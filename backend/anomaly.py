"""Experimental local ranking of occupied five-minute windows. No I/O or actions."""

import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from statistics import mean, median, pstdev

FEATURES = ("events", "source_count", "login_failures", "changes", "log1p_bytes_out")
TREES = 64
SAMPLE = 128
MODEL_SEED = 1327
MAX_ROWS = 2000
type Vector = tuple[float, ...]


def features(rows: list[dict]) -> Vector:
    """Only aggregate features enter the estimators. Missing optional fields contribute zero."""
    return (
        len(rows),
        len({r["source_ip"] for r in rows if r.get("source_ip")}),
        sum(r["event_type"] == "login_failed" for r in rows),
        sum(r["event_type"] in {"security_change", "account_change"} for r in rows),
        math.log1p(sum(r.get("bytes_out") or 0 for r in rows)),
    )


@lru_cache(maxsize=SAMPLE + 1)
def correction(n: int) -> float:
    """Mean excess depth of an unsplit leaf, using the exact finite harmonic sum."""
    if n < 2:
        return 0.0
    return 2 * (sum(1 / i for i in range(1, n)) - (n - 1) / n)


@dataclass(frozen=True, slots=True)
class Split:
    column: int
    cut: float
    left: "Split | float"
    right: "Split | float"


def _grow(rows: list[Vector], rng: random.Random, depth: int, limit: int) -> Split | float:
    if len(rows) > 1 and depth < limit:
        for col in rng.sample(range(len(FEATURES)), len(FEATURES)):
            values = [r[col] for r in rows]
            low, high = min(values), max(values)
            if low == high:
                continue
            # Ensure both children are nonempty even if the floating-point cut rounds up.
            cut = min(low + rng.random() * (high - low), math.nextafter(high, low))
            left = [r for r in rows if r[col] <= cut]
            right = [r for r in rows if r[col] > cut]
            return Split(
                col, cut, _grow(left, rng, depth + 1, limit), _grow(right, rng, depth + 1, limit)
            )
    return depth + correction(len(rows))


class Forest:
    """Isolation Forest with uniform random feature selection among varying features."""

    def __init__(self, reference: list[Vector]):
        n = min(SAMPLE, len(reference))
        if n < 2:
            raise ValueError("At least two reference windows required")
        self.normalizer = correction(n)
        limit = math.ceil(math.log2(n))
        rng = random.Random(MODEL_SEED)
        self.trees = [_grow(rng.sample(reference, n), rng, 0, limit) for _ in range(TREES)]

    def score(self, row: Vector) -> float:
        depth = 0.0
        for node in self.trees:
            while isinstance(node, Split):
                node = node.left if row[node.column] <= node.cut else node.right
            depth += node
        return 2 ** (-depth / (len(self.trees) * self.normalizer))


class Baseline:
    """Largest absolute deviation across the same features, with a scale floor of one."""

    def __init__(self, reference: list[Vector]):
        self.centers = tuple(map(mean, zip(*reference)))
        self.scales = tuple(max(1.0, pstdev(col)) for col in zip(*reference))

    def score(self, row: Vector) -> float:
        return max(abs(x - c) / s for x, c, s in zip(row, self.centers, self.scales, strict=True))

    def distance(self, a: Vector, b: Vector) -> float:
        return math.sqrt(sum(((x - y) / s) ** 2 for x, y, s in zip(a, b, self.scales, strict=True)))


@dataclass(frozen=True, slots=True)
class Window:
    start: datetime
    positions: tuple[int, ...]
    vector: Vector


def _validate(row: dict) -> datetime:
    if not isinstance(row, dict):
        raise ValueError
    for name in ("host", "timestamp", "event_type"):
        value = row.get(name)
        if not isinstance(value, str) or not value.strip() or len(value) > 255:
            raise ValueError
    source = row.get("source_ip")
    if source is not None and (not isinstance(source, str) or len(source) > 64):
        raise ValueError
    volume = row.get("bytes_out")
    if volume is not None and (type(volume) is not int or not 0 <= volume < 2**63):
        raise ValueError
    time = datetime.fromisoformat(row["timestamp"])
    if time.tzinfo is None:
        raise ValueError
    utc = time.astimezone(UTC)
    return utc.replace(minute=utc.minute // 5 * 5, second=0, microsecond=0)


def windows(rows: list[dict]) -> list[Window]:
    """Aggregate by exact host and UTC bin. Only 1-based input positions leave this function."""
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError(f"Expected an Events JSON array with 1–{MAX_ROWS} entries")
    groups = defaultdict(list)
    ids = set()
    for index, row in enumerate(rows, 1):
        try:
            start = _validate(row)
            # An Events export has a unique local ID. Never double-count duplicate exports.
            key = row.get("id")
            if type(key) is not int or key <= 0 or key in ids:
                raise ValueError
            ids.add(key)
        except (ValueError, OverflowError):
            raise ValueError(f"Invalid or duplicate Events entry at position {index}") from None
        groups[start, row["host"]].append(index)
    return [
        Window(start, tuple(indices), features([rows[i - 1] for i in indices]))
        for (start, _), indices in sorted(groups.items())
    ]


def cluster_summary(reference: list[Vector], recent: list[Vector], scale: Baseline) -> list[dict]:
    """Up to three descriptive groups. Neither training nor scaling uses recent rows."""
    # Deterministic farthest-first initialization in the baseline's standardized space.
    distinct = sorted(set(reference))
    centers = [min(distinct, key=lambda r: scale.distance(r, scale.centers))]
    while len(centers) < min(3, len(distinct)):
        centers.append(max(distinct, key=lambda r: min(scale.distance(r, c) for c in centers)))

    def label(row):
        return min(range(len(centers)), key=lambda i: scale.distance(row, centers[i]))

    for _ in range(16):
        buckets = defaultdict(list)
        for row in reference:
            buckets[label(row)].append(row)
        updated = [tuple(map(mean, zip(*buckets[i]))) for i in sorted(buckets)]
        if updated == centers:
            break
        centers = updated
    prior_counts = Counter(map(label, reference))
    current_counts = Counter(map(label, recent))
    return [
        {
            "group": i + 1,
            "reference_windows": prior_counts[i],
            "recent_windows": current_counts[i],
            "center": dict(zip(FEATURES, (round(x, 6) for x in center), strict=True)),
        }
        for i, center in enumerate(centers)
    ]


def rank(rows: list[dict]) -> dict:
    """Fit strictly on past observations. Return a private review aid without original text."""
    samples = windows(rows)
    times = sorted({s.start for s in samples})
    cut = times[4 * len(times) // 5]
    past = [s for s in samples if s.start < cut]
    recent = [s for s in samples if s.start >= cut]
    vectors = [s.vector for s in past]
    if len(times) < 5 or len(past) < 16 or len(set(vectors)) < 2:
        raise ValueError("Need 5 time bins, 16 prior host windows and variation in past features")
    forest = Forest(vectors)
    baseline = Baseline(vectors)
    centers = tuple(map(median, zip(*vectors)))
    scores = sorted(((forest.score(s.vector), s) for s in recent), key=lambda p: -p[0])
    reviewed = []
    for score, window in scores[:10]:
        row = window.vector
        distance, neighbor = min((baseline.distance(row, r.vector), r.positions) for r in past)
        delta = {}
        for i, name in enumerate(FEATURES):
            masked = row[:i] + (centers[i],) + row[i + 1 :]
            delta[name] = round(score - forest.score(masked), 6)
        reviewed.append(
            {
                "positions": window.positions,
                "isolation_score": round(score, 6),
                "observed": dict(zip(FEATURES, row, strict=True)),
                "score_drop_at_reference_median": delta,
                "nearest_reference_positions": neighbor,
                "standardized_distance": round(distance, 6),
            }
        )
    return {
        "scope": "Experimental ranking of supplied rows only. No field calibration.",
        "events": len(rows),
        "occupied_times": len(times),
        "reference_windows": len(past),
        "scored_windows": len(recent),
        "reference_medians": dict(zip(FEATURES, centers, strict=True)),
        "recent_medians": dict(
            zip(FEATURES, map(median, zip(*(s.vector for s in recent))), strict=True)
        ),
        "clusters": cluster_summary(vectors, [s.vector for s in recent], baseline),
        "top_windows": reviewed,
    }
