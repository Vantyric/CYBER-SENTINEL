import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from backend.engine import RULES, TEST_HASH, detect, sigma
from backend.parsers import parse

NOW = datetime(2026, 12, 12, tzinfo=UTC)
SAMPLES = Path(__file__).resolve().parents[1] / "sample-data"


def evt(i=1, age=0, kind="log", **kwargs):
    return {
        "id": i,
        "host": "lab",
        "timestamp": (NOW - timedelta(seconds=age)).isoformat(),
        "event_type": kind,
        "source_ip": "192.0.2.1",
        "username": "trainee",
        **kwargs,
    }


def match(number, events, indicators=None):
    return detect(events, indicators or [], [RULES[number - 1]], NOW, ["lab"])


def failures(*ages):
    return [evt(i, age, "login_failed") for i, age in enumerate(ages, 1)]


def test_boundary_failures():
    assert not match(1, failures(300, 5, 4, 3))
    assert not match(1, failures(301, 120, 90, 10, 0))
    group = failures(300, 120, 90, 10, 0, 0)
    alerts = match(1, group)
    assert len(alerts) == 1 and alerts[0]["event_ids"] == [1, 2, 3, 4, 5]
    assert alerts == match(1, list(reversed(group)) + group)
    assert not match(1, [group[0]] * 5)
    assert len(match(1, failures(700, 699, 698, 697, 696, 25, 24, 23, 22, 21))) == 2


@pytest.mark.parametrize("field", ["source_ip", "username", "host"])
def test_auth_groups(field):
    seq = failures(60, 50, 40, 30, 20)
    seq[-1][field] = "other"
    assert not match(1, seq)
    seq[-1]["event_type"] = "login_success"
    assert not match(2, seq)


def test_success_sequence():
    success = evt(7, 0, "login_success")
    assert not match(2, [*failures(601, 120, 3), success])
    assert not match(2, [*failures(15, 10, 0), success])
    assert not match(2, [*failures(10, 9, 8), evt(6, 11, "login_success")])
    seq = [success, *failures(600, 500, 1)]
    assert match(2, seq)[0]["event_ids"] == [1, 2, 3, 7]
    assert len(match(2, [*seq, evt(8, 0, "login_success")])) == 1


@pytest.mark.parametrize(
    ("number", "positive", "negative"),
    [
        (
            3,
            evt(kind="unusual_auth", tags=["synthetic"]),
            evt(kind="unusual_auth", tags=["synthetic-data"]),
        ),
        (4, evt(kind="account_change"), evt(kind="account_changed")),
        (5, evt(age=3601), evt(age=3600)),
        (
            7,
            evt(kind="network", bytes_out=1000000, destination_port=49152),
            evt(kind="network", bytes_out=999999, destination_port=49152),
        ),
        (8, evt(file_hash=TEST_HASH), evt(file_hash=TEST_HASH[:-1] + "X")),
        (
            9,
            evt(kind="alert", source_type="suricata", severity="high"),
            evt(kind="alert", source_type="suricata", severity="medium"),
        ),
        (10, evt(kind="security_change"), evt(kind="security_change_requested")),
    ],
)
def test_single_signal(number, positive, negative):
    assert not match(number, [negative])
    result = match(number, [positive])
    assert len(result) == 1 and result[0]["rule_id"] == f"CS-{number:03}"
    assert result[0]["reason"] and result[0]["event_ids"] == [1]
    assert not detect([positive], [], [{**RULES[number - 1], "enabled": False}], NOW, ["lab"])


def test_source_and_transfer_boundaries():
    assert not match(5, [])
    assert not match(5, [evt(age=4000), evt(2, 50)])
    assert not detect([evt(age=3601)], [], RULES, NOW, [])
    assert not match(7, [evt(kind="network", bytes_out=1000000, destination_port=49151)])
    assert not match(9, [evt(kind="alert", source_type="other", severity="critical")])


@pytest.mark.parametrize(
    ("kind", "value", "field", "observed"),
    [
        ("ip", "2001:db8::1", "destination_ip", "2001:0db8::1"),
        ("hash", TEST_HASH.upper(), "file_hash", TEST_HASH),
        ("domain", "Demo.invalid.", "domain", "demo.invalid"),
        ("url", "https://DEMO.invalid/A", "url", "https://demo.invalid/A"),
    ],
)
def test_indicator(kind, value, field, observed):
    indicator = {
        "type": kind,
        "value": value,
        "status": "active",
        "expires_at": (NOW + timedelta(seconds=1)).isoformat(),
        "id": 12,
    }
    rows = [evt(**{field: observed})]
    assert field in match(6, rows, [indicator])[0]["reason"]
    assert not match(6, rows, [{**indicator, "status": "retired"}])
    assert not match(6, rows, [{**indicator, "expires_at": NOW.isoformat()}])
    assert not match(6, rows, [{**indicator, "expires_at": "bad"}])
    assert not match(6, rows, [{**indicator, "value": value + "x"}])


def test_fixture_to_alert_and_replay():
    data = (SAMPLES / "log-ssh.txt").read_bytes()
    custom = sigma((SAMPLES / "log-sigma.yml").read_text())

    def run():
        events, errors = parse(data, "auto")
        assert not errors
        return detect([{**e, "id": i} for i, e in enumerate(events)], [], [*RULES, custom], NOW, [])

    output = run()
    assert output == run()
    assert len(output) == 7 and {x["rule_id"] for x in output} == {"CS-001", "CS-002", custom["id"]}


YAML = """title: Lab signal
logsource: {}
detection:
    main:
        message|contains: [error, alert]
        destination_port|gte: 99
    alternative:
        EventID: 4625
    filter:
        host|startswith: deV
    condition: (main or alternative) and not filter
level: critical
"""


def test_sigma_boolean_logic():
    rule = json.loads(json.dumps(sigma(YAML)))
    rows = [
        evt(1, message="Error reported", destination_port=99),
        evt(2, message="ALERT", destination_port=98),
        evt(3, event_code="4625"),
        evt(4, host="dev01", event_code="4625"),
    ]
    matches = detect(rows, [], [rule], NOW, [])
    assert [e["event_ids"] for e in matches] == [[1], [3]]
    assert all(e["severity"] == "critical" for e in matches)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("logsource: {}", "logsource: {other: value}"),
        ("main or alternative", "missing"),
        ("main or alternative", "main and"),
        ("main or alternative", "1 of them"),
        ("message|contains", "message|re"),
        ("message|contains", "unknown|contains"),
        ("destination_port|gte", "username|gt"),
        ("[error, alert]", "'*'"),
        ("title: Lab signal", "title: one\ntitle: two"),
        ("title: Lab signal", "title: &name Lab"),
        ("title: Lab signal", "title: !!str text"),
        ("title: Lab signal", "title: !!python/name:os.getcwd ''"),
        ("title: Lab signal", "title: *alias"),
        ("title: Lab signal", ""),
        ("title: Lab signal", "title: " + ("x" * 16384)),
        ("level: critical", "level: unknown"),
        ("level: critical", "level: [invalid"),
        ("level: critical", "level: critical\n---\ntitle: Another"),
        ("level: critical", "level: critical\ncondition: another"),
    ],
)
def test_invalid_sigma(old, new):
    with pytest.raises(ValueError):
        sigma(YAML.replace(old, new))


@pytest.mark.parametrize(
    "condition",
    [
        "(",
        ")",
        "(main",
        "unknown",
        "1 of them",
        "or",
        "not",
        "main main",
        "main or",
        "not " * 65 + "main",
    ],
)
def test_invalid_conditions(condition):
    with pytest.raises(ValueError):
        sigma(YAML.replace("(main or alternative) and not filter", condition))


@pytest.mark.parametrize(
    "rule",
    [
        "",
        "title: x\nlogsource: {}",
        "[]",
        "title: []",
        "title: " + "[" * 10 + "]" * 10,
        'title: "\\0"',
        YAML.replace("main:", "main: []\n    broken:"),
    ],
)
def test_invalid_shape(rule):
    with pytest.raises(ValueError):
        sigma(rule)


def test_sigma_source_and_endswith():
    rule = sigma(
        YAML.replace(
            "logsource: {}", "logsource: {product: linux, category: log, service: test}"
        ).replace("message|contains", "message|endswith")
    )
    good = evt(message="last ERROR", destination_port=100, source_type="linux", process_name="test")
    wrong = {**good, "source_type": "windows", "id": 2}
    assert detect([good, wrong], [], [rule], NOW, [])[0]["event_ids"] == [1]
    assert not detect([{**good, "message": "ERROR first"}], [], [rule], NOW, [])


@pytest.mark.parametrize(
    "value", ["https://demo.invalid/path?key=1", "https://example.invalid/#x", "https://[bad"]
)
def test_unsafe_url_indicator(value):
    assert not match(6, [evt(url=value)], [{"type": "url", "value": value, "status": "active"}])
