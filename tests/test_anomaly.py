"""Offline anomaly scoring contracts, including a real training workspace export."""

import json
import math
from datetime import UTC, datetime, timedelta
from itertools import combinations
from pathlib import Path

import pytest

from backend import anomaly
from scripts import anomaly_lab as lab


def example(i=0, **updates):
    start = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=5 * i)
    return {
        "id": i + 1,
        "host": "fixture-only",
        "timestamp": start.isoformat(),
        "event_type": "activity",
        "source_ip": "192.0.2.1",
        "bytes_out": i,
        **updates,
    }


def test_window_identity_event_time_and_features():
    rows = [
        example(0, event_type="account_change"),
        example(1),
        example(2, timestamp="2026-01-01T03:04:59.999+03:00", event_type="login_failed"),
        example(3, timestamp="2026-01-01T00:00:00Z", host="other", source_ip=None, bytes_out=None),
    ]
    first, different, later = anomaly.windows(rows)
    assert first.positions == (1, 3)
    assert first.vector == (2, 1, 1, 1, math.log1p(2))
    assert different.positions == (4,) and different.vector == (1, 0, 0, 0, 0)
    assert later.positions == (2,) and later.start - first.start == timedelta(minutes=5)


@pytest.mark.parametrize(
    "row",
    [
        None,
        {},
        example(host=" "),
        example(event_type=[]),
        example(id=True),
        example(id=0),
        example(source_ip=3),
        example(bytes_out=True),
        example(bytes_out=-1),
        example(bytes_out=2**63),
        example(timestamp="2026-01-01"),
        example(timestamp="0001-01-01T00:00:00+01:00"),
    ],
)
def test_reject_invalid_export_entries(row):
    with pytest.raises(ValueError, match="position 1"):
        anomaly.windows([row])


def test_refuse_repeated_insufficient_constant_and_large_samples():
    with pytest.raises(ValueError, match="position 2"):
        anomaly.windows([example(), example()])
    for data in ([], {}, [example()] * (anomaly.MAX_ROWS + 1)):
        with pytest.raises(ValueError, match="array"):
            anomaly.windows(data)
    for data in ([example(i) for i in range(19)], [example(i, bytes_out=1) for i in range(20)]):
        with pytest.raises(ValueError, match="variation"):
            anomaly.rank(data)
    with pytest.raises(ValueError, match="two reference"):
        anomaly.Forest([])


def test_forest_constant_leaf_and_shorter_paths():
    vector = (1, 1, 0, 0, 0)
    outlier = (40, 6, 12, 4, 16)
    assert anomaly.correction(1) == 0 and anomaly.correction(2) == 1
    assert anomaly.Forest([vector] * 32).score(vector) == pytest.approx(0.5)
    forest = anomaly.Forest([vector] * 32 + [outlier])
    assert 0 < forest.score(vector) < forest.score(outlier) < 1


def test_only_past_fits_scaling_splits_groups_and_neighbors():
    rows = [example(i, bytes_out=i % 2) for i in range(20)]
    a = anomaly.rank(rows)
    rows[-1]["bytes_out"] = 10**9
    b = anomaly.rank(rows)
    assert a["reference_medians"] == b["reference_medians"]
    assert b["scored_windows"] == 4 and b["reference_windows"] == 16
    assert len(b["clusters"]) == 2
    assert [x["center"] for x in a["clusters"]] == [x["center"] for x in b["clusters"]]
    assert sum(c["reference_windows"] for c in b["clusters"]) == 16
    assert sum(c["recent_windows"] for c in b["clusters"]) == 4
    for item in b["top_windows"]:
        assert min(item["positions"]) > 16
        assert max(item["nearest_reference_positions"]) <= 16
        assert set(item["score_drop_at_reference_median"]) == set(anomaly.FEATURES)
    assert "fixture-only" not in json.dumps(b)
    assert [v["isolation_score"] for v in b["top_windows"]] == [
        v["isolation_score"] for v in anomaly.rank(rows[::-1])["top_windows"]
    ]


def test_validation_ties_and_confusion_matrix():
    scored = [(0.8, "changes"), (0.2, "volume"), (0.2, "routine"), (0.2, "routine")]
    # Equal F1 at 0.8 and 0.2. Counting a subset of the tied rows would yield a false optimum.
    assert lab.threshold_on_validation(scored) == 0.8
    assert lab.measure(scored, 0.8) == {
        "tp": 1,
        "fp": 0,
        "fn": 1,
        "tn": 2,
        "precision": 1,
        "recall": 0.5,
        "f1": 0.666667,
    }
    assert lab.measure(scored, 1)["precision"] == 0
    with pytest.raises(ValueError, match="labeled"):
        lab.threshold_on_validation([(0.2, "routine")])


def test_independent_host_cohorts_and_recorded_benchmark(capsys):
    groups = {key: lab.generate(key) for key in lab.COHORTS}
    hosts = [{r.host for r in group} for group in groups.values()]
    assert all(a.isdisjoint(b) for a, b in combinations(hosts, 2))
    assert len({seed for seed, _ in lab.COHORTS.values()}) == 3
    assert {s.mode for s in groups["train"]} == {"routine"}
    assert all(len(g) == len({(r.host, r.period) for r in g}) for g in groups.values())
    lab.main(["evaluate"])
    result = json.loads(capsys.readouterr().out)
    saved = json.loads((Path(__file__).parents[1] / "benchmarks/ultimate/anomaly.json").read_text())
    for key, cls in [
        ("isolation_forest", anomaly.Forest),
        ("max_standardized_deviation", anomaly.Baseline),
    ]:
        model = cls([s.vector for s in groups["train"]])
        threshold = lab.threshold_on_validation(
            [(model.score(s.vector), s.mode) for s in groups["validation"]]
        )
        assert result[key]["threshold"] == pytest.approx(threshold)
        measured = lab.measure([(model.score(s.vector), s.mode) for s in groups["test"]], threshold)
        assert result[key]["test"] == measured == saved[key]["test"]
        assert sum(measured[k] for k in ("tp", "fp", "fn", "tn")) == len(groups["test"])
        times = list(result[key]["score_us"].values())
        assert times == sorted(times)
        assert result[key]["fit_and_score_peak_python_bytes"] > 0


@pytest.mark.parametrize("raw", [b'{"id":1,"id":2}', b"[NaN]", b"\xff", b"[[[["])
def test_local_parse_errors_do_not_echo_data(raw, tmp_path, capsys):
    path = tmp_path / "sensitive-name"
    path.write_bytes(raw)
    with pytest.raises(SystemExit) as err:
        lab.main(["score", str(path)])
    assert err.value.code == 2
    message = capsys.readouterr().err
    assert "sensitive-name" not in message and "Expected UTF-8" in message


def test_file_limits(tmp_path):
    file = tmp_path / "events"
    with pytest.raises(ValueError, match="regular"):
        lab.read_export(file)
    file.write_bytes(b" " * (lab.MAX_BYTES + 1))
    with pytest.raises(ValueError, match="4 MiB"):
        lab.read_export(file)
    link = tmp_path / "other"
    link.symlink_to(file)
    with pytest.raises(ValueError, match="regular"):
        lab.read_export(link)


def test_score_actual_training_events_export(api, tmp_path, capsys):
    api.post("lab/seed", json={}).raise_for_status()
    data = api.get("export/events?format=json")
    data.raise_for_status()
    file = tmp_path / "events.json"
    file.write_bytes(data.content)
    lab.main(["score", str(file)])
    raw = capsys.readouterr().out
    result = json.loads(raw)
    assert result["events"] == len(data.json()) == 200
    assert 1 <= len(result["top_windows"]) <= 10
    assert all(word not in raw for word in ("192.0.2.", "auth-01", "lab-user", "message"))
    assert file.read_bytes() == data.content
