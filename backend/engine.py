"""Offline signal detection over normalized events. A match is a review lead."""

import hashlib
import ipaddress
import json
import re
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

import yaml

from .parsers import LEVELS

TEST_HASH = hashlib.sha256(b"CYBER SENTINEL TEST").hexdigest()
ATTACK = {
    "T1110": ("Brute Force", "Credential Access"),
    "T1078": ("Valid Accounts", "Initial Access"),
    "T1098": ("Account Manipulation", "Persistence"),
}


def _rule(number, title, severity, description, technique=""):
    name, tactic = ATTACK.get(technique, ("", ""))
    return {
        "id": f"CS-{number:03}",
        "title": title,
        "severity": severity,
        "description": description,
        "technique": technique,
        "technique_name": name,
        "tactic": tactic,
        "version": "1.0",
        "source": "CYBER SENTINEL",
        "license": "Project license",
        "enabled": True,
    }


RULES = [
    _rule(
        1,
        "Repeated sign-in failures",
        "high",
        "Five failed sign-ins within five minutes for one host, client and account.",
        "T1110",
    ),
    _rule(
        2,
        "Success after sign-in failures",
        "critical",
        "Success following three or more failures for the same host, client and account in ten minutes.",
        "T1078",
    ),
    _rule(
        3,
        "Unusual lab authentication",
        "medium",
        "A synthetic event was explicitly marked as unusual authentication.",
        "T1078",
    ),
    _rule(
        4,
        "Sensitive account change",
        "high",
        "An account creation, reset or modification was recorded.",
        "T1098",
    ),
    _rule(
        5,
        "Expected source silent",
        "medium",
        "The latest observed event from a monitored host is over one hour old.",
    ),
    _rule(
        6,
        "Local indicator match",
        "high",
        "An event field matches an active, unexpired local indicator.",
    ),
    _rule(
        7,
        "Large high-port transfer",
        "medium",
        "At least 1,000,000 outbound bytes to a dynamic port (49152 or higher).",
    ),
    _rule(
        8,
        "Training file fingerprint",
        "low",
        "The recorded SHA-256 matches the harmless CYBER SENTINEL TEST marker.",
    ),
    _rule(
        9,
        "High-priority Suricata alert",
        "high",
        "Suricata classified an alert as high or critical.",
    ),
    _rule(
        10,
        "Security configuration change",
        "medium",
        "A policy or security setting change was recorded.",
    ),
]

_FIELDS = {
    "host",
    "source_type",
    "event_type",
    "severity",
    "event_code",
    "message",
    "source_ip",
    "destination_ip",
    "username",
    "process_name",
    "file_hash",
    "domain",
    "url",
    "source_port",
    "destination_port",
    "bytes_out",
}
_ALIASES = {
    "EventID": "event_code",
    "Computer": "host",
    "TargetUserName": "username",
    "Image": "process_name",
    "SourceIp": "source_ip",
    "DestinationIp": "destination_ip",
    "DestinationPort": "destination_port",
    "SourcePort": "source_port",
}
_COMPARISONS = {"gt", "gte", "lt", "lte"}
_TEXT = {"contains", "startswith", "endswith"}


class _Loader(yaml.BaseLoader):
    """Strings only, no YAML type constructors."""

    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep)
        if len(mapping) != len(node.value):
            raise ValueError("Duplicate key")
        return mapping


def _load(text):
    if not isinstance(text, str) or len(text.encode()) > 16_384 or "\x00" in text:
        raise ValueError("A rule must be UTF-8 text up to 16 KiB")
    try:
        depth = 0
        for i, token in enumerate(yaml.scan(text, Loader=_Loader)):
            if isinstance(
                token,
                (
                    yaml.tokens.AliasToken,
                    yaml.tokens.AnchorToken,
                    yaml.tokens.TagToken,
                    yaml.tokens.DirectiveToken,
                ),
            ):
                raise ValueError("Aliases, anchors, tags and directives are unsupported")  # noqa: TRY004
            if isinstance(
                token,
                (
                    yaml.tokens.BlockMappingStartToken,
                    yaml.tokens.BlockSequenceStartToken,
                    yaml.tokens.FlowSequenceStartToken,
                    yaml.tokens.FlowMappingStartToken,
                ),
            ):
                depth += 1
            if isinstance(
                token,
                (
                    yaml.tokens.BlockEndToken,
                    yaml.tokens.FlowSequenceEndToken,
                    yaml.tokens.FlowMappingEndToken,
                ),
            ):
                depth -= 1
            if i > 1024 or depth > 8:
                raise ValueError("Rule is too complex")
        result = yaml.load(text, Loader=_Loader)
    except yaml.YAMLError as exc:
        raise ValueError("Invalid YAML") from exc
    if not isinstance(result, dict):
        raise ValueError("Expected a single rule")  # noqa: TRY004
    # Reject escaped control characters and lone surrogates before storage.
    if "\\u0000" in json.dumps(result, ensure_ascii=False).encode().decode():
        raise ValueError("Null characters are unsupported")
    return result


def _condition(expr, names):
    """Parse OR, AND, NOT in increasing precedence to a tiny postfix program."""
    if not isinstance(expr, str) or len(expr) > 512 or not re.fullmatch(r"[a-zA-Z_0-9()\s]+", expr):
        raise ValueError("Only selection names, parentheses, and/or/not are supported")
    tokens = re.findall(r"\w+|[()]", expr)
    tokens.reverse()
    if len(tokens) > 64:
        raise ValueError("Condition exceeds 64 tokens")
    program = []

    def accept(value):
        if tokens and tokens[-1] == value:
            tokens.pop()
            return True
        return False

    def atom():
        if accept("not"):
            atom()
            program.append("not")
        elif accept("("):
            expression()
            if not accept(")"):
                raise ValueError("Unclosed parenthesis")
        elif tokens and tokens[-1] in names:
            program.append(tokens.pop())
        else:
            raise ValueError("Condition needs a valid selection")

    def group():
        atom()
        while accept("and"):
            atom()
            program.append("and")

    def expression():
        group()
        while accept("or"):
            group()
            program.append("or")

    expression()
    if tokens:
        raise ValueError("Unexpected condition operator")
    return program


def _predicate(key, value):
    field, _, mode = key.partition("|")
    field = _ALIASES.get(field, field)
    if field not in _FIELDS or mode not in _COMPARISONS | _TEXT | {""} or key.endswith("|"):
        raise ValueError(f"Unsupported Sigma field or modifier: {key[:64]}")
    values = value if isinstance(value, list) else [value]
    if not 1 <= len(values) <= 16 or not all(
        isinstance(v, str) and 1 <= len(v) <= 256 and not any(c in v for c in "*?\\\x00")
        for v in values
    ):
        raise ValueError("Expected 1–16 literals without wildcards, escapes or nulls")
    if mode in _COMPARISONS:
        if field not in {"source_port", "destination_port", "bytes_out"} or not all(
            re.fullmatch(r"\d{1,19}", v) for v in values
        ):
            raise ValueError("Numeric comparisons require port or byte count and unsigned integers")
        return [field, mode, [int(v) for v in values]]
    return [field, mode, [v.casefold() for v in values]]


def sigma(text: str) -> dict:
    """Validate and compile a documented Sigma subset into JSON-compatible data."""
    obj = _load(text)
    if set(obj) - {
        "title",
        "description",
        "level",
        "author",
        "source",
        "license",
        "version",
        "id",
        "date",
        "modified",
        "status",
        "references",
        "tags",
        "falsepositives",
        "fields",
        "logsource",
        "detection",
    }:
        raise ValueError("Unsupported rule property")
    for k in ("title", "description", "level", "author", "source", "license", "version", "id"):
        if k in obj and (not isinstance(obj[k], str) or len(obj[k]) > 512 or "\x00" in obj[k]):
            raise ValueError("Invalid rule metadata")
    level = obj.get("level", "medium")
    if level not in LEVELS or not obj.get("title", "").strip() or len(obj["title"]) > 128:
        raise ValueError("Expected a title up to 128 characters and a supported level")
    source = obj.get("logsource")
    if (
        not isinstance(source, dict)
        or set(source) - {"product", "service", "category"}
        or not all(isinstance(v, str) and re.fullmatch(r"[\w.-]{1,64}", v) for v in source.values())
    ):
        raise ValueError("logsource must be a map of product, service or category")
    detection = obj.get("detection")
    if not isinstance(detection, dict) or not 2 <= len(detection) <= 13:
        raise ValueError("Expected a condition and 1–12 selections")
    expr = detection.pop("condition", None)
    selections = {}
    for name, selection in detection.items():
        if (
            name in ("and", "or", "not")
            or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,63}", name)
            or not isinstance(selection, dict)
            or not 1 <= len(selection) <= 12
        ):
            raise ValueError("Expected named selection maps with 1–12 fields")
        selections[name] = [_predicate(k, v) for k, v in selection.items()]
    program = _condition(expr, selections)
    return {
        "id": "SIG-" + hashlib.sha256(text.encode()).hexdigest()[:24],
        "title": obj["title"],
        "severity": level,
        "description": obj.get("description", f"Sigma condition: {expr}"),
        "version": obj.get("version", "1"),
        "source": obj.get("source", obj.get("author", "Local import")),
        "license": obj.get("license", "Unspecified"),
        "technique": "",
        "logsource": source,
        "condition": expr,
        "selections": selections,
        "program": program,
        "enabled": True,
    }


def _match(event, field, mode, values):
    x = event.get(field)
    if x is None:
        return False
    if mode in _COMPARISONS:
        return any({"gt": x > v, "gte": x >= v, "lt": x < v, "lte": x <= v}[mode] for v in values)
    x = str(x).casefold()
    if mode == "contains":
        return any(v in x for v in values)
    if mode == "startswith":
        return x.startswith(tuple(values))
    if mode == "endswith":
        return x.endswith(tuple(values))
    return x in values


def _sigma_match(event, rule):
    for k, v in rule["logsource"].items():
        field = {"category": "event_type", "product": "source_type", "service": "process_name"}[k]
        if str(event.get(field) or "").casefold() != v.casefold():
            return False
    stack = []
    for token in rule["program"]:
        if token == "not":
            stack[-1] = not stack[-1]
        elif token in ("and", "or"):
            right = stack.pop()
            stack[-1] = stack[-1] and right if token == "and" else stack[-1] or right
        else:
            stack.append(all(_match(event, *test) for test in rule["selections"][token]))
    return stack[0]


def _instant(value):
    stamp = value if isinstance(value, datetime) else datetime.fromisoformat(value)
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _indicator(kind, value):
    if kind == "ip":
        try:
            return str(ipaddress.ip_address(value))
        except ValueError:
            return None
    if kind == "url":
        try:
            parts = urlsplit(value)
            if (
                not parts.hostname
                or parts.username is not None
                or parts.query
                or parts.fragment
                or parts.scheme not in ("http", "https")
            ):
                return None
            return parts._replace(netloc=parts.netloc.lower()).geturl()
        except ValueError:
            return None
    if kind == "domain":
        return value.casefold().rstrip(".")
    return value.casefold()


def _index(indicators, now):
    index = {}
    for i in indicators:
        if i.get("status") != "active":
            continue
        try:
            if i.get("expires_at") and _instant(i["expires_at"]) <= now:
                continue
        except (ValueError, TypeError):
            continue
        kind = i["type"].lower().replace(" ", "_")
        kind = {"file_hash": "hash", "ip_address": "ip", "sha256": "hash"}.get(kind, kind)
        val = _indicator(kind, i["value"].strip())
        if val:
            index[(kind, val)] = i.get("id")
    return index


def _hits(e, index):
    for field, kind in [
        ("source_ip", "ip"),
        ("destination_ip", "ip"),
        ("domain", "domain"),
        ("url", "url"),
        ("file_hash", "hash"),
    ]:
        if e.get(field):
            pair = (kind, _indicator(kind, e[field]))
            if pair in index:
                yield field, index[pair]


def detect(
    events: list[dict],
    indicators: list[dict],
    rules: list[dict],
    now: datetime,
    expected_hosts: list[str],
) -> list[dict]:
    """Re-evaluate a bounded snapshot, preserving supporting event IDs in event time."""
    now = _instant(now)
    active = {r["id"]: r for r in rules if r.get("enabled", True)}
    custom = [r for r in active.values() if "program" in r]
    index = _index(indicators, now) if "CS-006" in active else {}
    alerts = []
    last = {}
    failures = defaultdict(deque)
    cooldown = {}

    def emit(rule_id, records, context=""):
        if rule_id not in active:
            return
        rule = active[rule_id]
        event = records[-1]
        identity = [rule_id, rule["version"], event.get("fingerprint") or event["id"]]
        alerts.append(
            {
                "rule_id": rule_id,
                "title": rule["title"],
                "severity": rule["severity"],
                "reason": (rule["description"] + " " + context).strip(),
                "event_ids": [r["id"] for r in records],
                "host": event.get("host") or "unknown",
                "fingerprint": hashlib.sha256(json.dumps(identity).encode()).hexdigest(),
            }
        )

    seen = set()
    for ts, _, e in sorted(
        ((_instant(e["timestamp"]), e["id"], e) for e in events), key=lambda item: item[:2]
    ):
        key = e.get("fingerprint") or e["id"]
        if key in seen:
            continue
        seen.add(key)
        host = e.get("host")
        if ts <= now:
            last[host] = (ts, e)
        kind = e.get("event_type")
        if (
            kind in ("login_failed", "login_success")
            and host
            and host != "unknown"
            and e.get("username")
            and e.get("source_ip")
        ):
            group = (host, e["source_ip"], e["username"])
            queue = failures[group]
            while queue and ts - queue[0][0] > timedelta(minutes=10):
                queue.popleft()
            if kind == "login_failed":
                queue.append((ts, e))
                window = timedelta(minutes=5)
                if (
                    len(queue) >= 5
                    and ts - queue[-5][0] <= window
                    and (group not in cooldown or ts - cooldown[group] > window)
                ):
                    emit(
                        "CS-001",
                        [queue[i][1] for i in range(-5, 0)],
                        "Grouped by host, source IP and username.",
                    )
                    cooldown[group] = ts
            elif len(queue) >= 3 and queue[-3][0] < ts:
                previous = [record for t, record in queue if t < ts]
                if len(previous) >= 3:
                    emit("CS-002", previous[-3:] + [e], "Grouped by host, source IP and username.")
                queue.clear()
            else:
                queue.clear()
        if kind == "unusual_auth" and "synthetic" in (e.get("tags") or []):
            emit("CS-003", [e])
        if kind == "account_change":
            emit("CS-004", [e])
        if index:
            hits = list(_hits(e, index))
            if hits:
                emit(
                    "CS-006",
                    [e],
                    "Matched "
                    + ", ".join(
                        f"{field} (IOC {id_})" if id_ is not None else field for field, id_ in hits
                    )
                    + ".",
                )
        if (
            kind == "network"
            and (e.get("bytes_out") or 0) >= 1_000_000
            and (e.get("destination_port") or 0) >= 49152
        ):
            emit("CS-007", [e])
        if e.get("file_hash") == TEST_HASH:
            emit("CS-008", [e])
        if (
            kind == "alert"
            and e.get("source_type") == "suricata"
            and e.get("severity") in ("high", "critical")
        ):
            emit("CS-009", [e])
        if kind == "security_change":
            emit("CS-010", [e])
        for rule in custom:
            if _sigma_match(e, rule):
                emit(rule["id"], [e], "Matched condition: " + rule["condition"])
    for host in sorted(set(expected_hosts)):
        if host in last and now - last[host][0] > timedelta(hours=1):
            emit("CS-005", [last[host][1]], "Last event: " + last[host][0].isoformat())
    return alerts
