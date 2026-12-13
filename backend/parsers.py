"""Bounded, offline decoders. Inputs are untrusted and never used as paths or commands."""

import csv
import hashlib
import ipaddress
import json
import re
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

VERSION = "1.3"
MAX_FILE = 10 * 1024 * 1024
MAX_RECORD = 64 * 1024
MAX_ROWS = 20_000
FORMATS = (
    "auto",
    "json",
    "jsonl",
    "csv",
    "syslog",
    "linux",
    "ssh",
    "apache",
    "nginx",
    "windows",
    "evtx",
    "firewall",
    "zeek",
    "suricata",
    "wazuh",
    "osquery",
)
LEVELS = ("informational", "low", "medium", "high", "critical")
SECRET = re.compile(
    r"(?i)password|passwd|passphrase|secret|cookie|token|api[_-]?key|authorization|session|credential|private[_-]?key|^pwd$"
)
INLINE = re.compile(
    r"(?i)\b(?:password|passwd|pwd|passphrase|secret|cookie|[\w-]{0,32}token|api[_-]?key|authorization|session|credential)\s*[:=]"
)
# Do not collect request targets, referrers or user agents from web access logs.
WEB = re.compile(r'^(\S+) \S+ \S+ \[([^\]]+)\] "([A-Z]{1,16}) [^"]+" (\d{3}) (?:\d+|-)(?: |$)')
SYS = re.compile(
    r"^(?:<(\d{1,3})>)?(?:1 )?([A-Z][a-z]{2} +\d{1,2} \d\d:\d\d:\d\d|\d{4}-\d\d-\d\dT\S+) (\S+) (.+)$"
)
SSH = re.compile(
    r"\b(Failed|Accepted) (?:password|publickey|keyboard-interactive(?:/pam)?) for (?:invalid user )?(\S+) from (\S+) port (\d+)\b"
)
WIN = {
    "4625": "login_failed",
    "4624": "login_success",
    "4720": "account_change",
    "4724": "account_change",
    "4738": "account_change",
    "4719": "security_change",
}


def canonical_ip(value):
    """Compare event and indicator addresses in their stored form."""
    addr = ipaddress.ip_address(value)
    return str(getattr(addr, "ipv4_mapped", None) or addr)


def _iso(t):
    return t.astimezone(UTC).isoformat(timespec="microseconds")


def _time(value, now):
    value = str(value).strip()
    if re.fullmatch(r"\d{1,10}(?:\.\d+)?", value):
        return datetime.fromtimestamp(float(value), UTC)
    if re.fullmatch(r"\d{13}", value):
        return datetime.fromtimestamp(int(value) / 1000, UTC)
    if value[:1].isalpha():
        stamp = datetime.strptime(f"{now.year} {value}", "%Y %b %d %H:%M:%S").replace(tzinfo=UTC)
        if stamp > now + timedelta(days=1):
            stamp = stamp.replace(year=stamp.year - 1)
        return stamp
    if "/" in value:
        return datetime.strptime(value, "%d/%b/%Y:%H:%M:%S %z").astimezone(UTC)
    if not re.match(r"^\d{4}-\d\d-\d\d[T ]\d\d:\d\d", value):
        raise ValueError
    stamp = datetime.fromisoformat(value)
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _url(value):
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
        return None
    return parts._replace(netloc=parts.netloc.lower(), query="", fragment="").geturl()


def _clean(x, depth=0):
    if depth > 10:
        raise ValueError
    if isinstance(x, dict):
        return {k: "[redacted]" if SECRET.search(k) else _clean(v, depth + 1) for k, v in x.items()}
    if isinstance(x, list):
        return [_clean(v, depth + 1) for v in x]
    if isinstance(x, str):
        pos = INLINE.search(x)
        if pos:
            return x[: pos.start()] + "[redacted]"
        if "://" in x:
            return re.sub(
                r'https?://[^\s"]+',
                lambda m: _url(m.group()) or "[redacted]",
                x,
                flags=re.IGNORECASE,
            )
    return x


def _integer(x, upper):
    if x in (None, "", "-"):
        return None
    if not re.fullmatch(r"\d{1,19}", str(x)) or int(x) > upper:
        raise ValueError
    return int(x)


def _text(value, size=255):
    if not isinstance(value, str) or value.strip() in ("", "-") or len(value) > size:
        raise ValueError
    return value.strip()


def _wazuh(raw):
    """Project a Wazuh alert. Do not keep full_log or the original data map."""
    agent, rule, data = raw.get("agent"), raw.get("rule"), raw.get("data", {})
    if not all(isinstance(x, dict) for x in (agent, rule, data)):
        raise ValueError
    level = _integer(rule.get("level"), 16)
    code = rule.get("id")
    if level is None or _integer(code, 2**63 - 1) is None:
        raise ValueError
    # A local triage convention. Never infer an authentication event from a rule number.
    rank = sum(level >= low for low in (3, 7, 10, 13))
    return {
        "host": _text(agent.get("name")),
        "timestamp": raw.get("timestamp"),
        "event_id": raw.get("id"),
        "event_type": "alert",
        "event_code": str(code),
        "severity": LEVELS[rank],
        "message": _text(rule.get("description"), 8192),
        "tags": [f"wazuh-level-{level}"],
        "source_ip": data.get("srcip"),
        "destination_ip": data.get("dstip"),
        "source_port": data.get("srcport"),
        "destination_port": data.get("dstport"),
        "username": data.get("srcuser"),
    }


def _osquery(raw):
    """One event per result envelope, including count-only snapshots."""
    name = _text(raw.get("name"))
    host = _text(raw.get("hostIdentifier"))
    stamp = raw.get("unixTime")
    if not re.fullmatch(r"[0-9]{1,10}", str(stamp)):
        raise ValueError
    if "diffResults" in raw:
        raise ValueError
    action = raw.get("action")
    if action == "snapshot":
        items = raw.get("snapshot")
        if (
            "columns" in raw
            or not isinstance(items, list)
            or not all(isinstance(item, dict) for item in items)
        ):
            raise ValueError
        message = f"{name} · {len(items)} rows"
        columns = {}
    elif action in ("added", "removed"):
        columns = raw.get("columns")
        if "snapshot" in raw or not isinstance(columns, dict) or not columns:
            raise ValueError
        message = name
    else:
        raise ValueError
    return {
        "host": host,
        "timestamp": stamp,
        "event_type": f"osquery_{action}",
        "event_code": name,
        "message": message,
        "username": columns.get("username"),
        "process_name": columns.get("process_name"),
        "sha256": columns.get("sha256"),
    }


def _record(obj, fmt, now, *, legacy_evtx=False):
    if not isinstance(obj, dict) or not obj:
        raise ValueError
    original = json.dumps(
        obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False, allow_nan=False
    )
    if len(original.encode()) > MAX_RECORD or "\\u0000" in original:
        raise ValueError
    raw = _clean(obj)
    if fmt in ("json", "jsonl", "auto"):
        if (
            isinstance(raw.get("rule"), dict)
            and "level" in raw["rule"]
            and "agent" in raw
            and "timestamp" in raw
        ):
            fmt = "wazuh"
        elif "hostIdentifier" in raw and "unixTime" in raw and "action" in raw:
            fmt = "osquery"
    # Preserve the pre-profile JSON fingerprint on ordinary Wazuh alerts.
    # Earlier installations stored timestamped exports as generic JSON.
    identity_source = None
    if fmt == "wazuh":
        source = raw.get("source_type") or raw.get("source") or "json"
        identity_source = source.strip() if isinstance(source, str) else "json"
        raw = _wazuh(raw)
    elif fmt == "osquery":
        raw = _osquery(raw)
        if raw["sha256"] is not None and (
            not isinstance(raw["sha256"], str) or len(raw["sha256"]) != 64
        ):
            raise ValueError

    def pick(*keys, default=None, size=255):
        for k in keys:
            x = raw.get(k)
            if x is not None and x not in ("", "-"):
                if type(x) not in (str, int, float) or len(str(x)) > size:
                    raise ValueError
                return str(x).strip()
        return default

    stamp = _time(
        pick("timestamp", "@timestamp", "ts", "time", "TimeCreated", "SystemTime", "datetime"), now
    )
    if fmt in ("json", "jsonl", "csv", "auto"):
        if "EventID" in raw:
            fmt = "windows"
        elif "id.orig_h" in raw:
            fmt = "zeek"
        elif "event_type" in raw and ("flow_id" in raw or "alert" in raw):
            fmt = "suricata"
        else:
            fmt = pick("source_type", "source", default="json" if fmt == "jsonl" else fmt)
    code = pick("event_code", "EventID", "event_id_code", "status")
    category = pick("event_type", "action", "_path", default="log")
    level = pick("severity", "level", default="informational").lower()
    message = pick("message", "Message", "msg", default="", size=8192)
    if fmt == "windows":
        if not code:
            raise ValueError
        # Numeric IDs can mean different things in different provider namespaces.
        provider = pick("Provider", "ProviderName")
        channel = pick("Channel", "LogName")
        if (not provider or provider.casefold() == "microsoft-windows-security-auditing") and (
            not channel or channel.casefold() == "security"
        ):
            category = WIN.get(code, category)
        level = pick("LevelDisplayName", default=level).lower()
    if fmt == "suricata" and "alert" in raw:
        alert = raw["alert"]
        if not isinstance(alert, dict):
            raise ValueError
        category = "alert"
        message = str(alert.get("signature", message))[:8192]
        code = str(alert.get("signature_id", code or ""))[:64]
        level = {"1": "high", "2": "medium", "3": "low", "4": "informational"}.get(
            str(alert.get("severity")), level
        )
    level = {
        "info": "informational",
        "notice": "low",
        "warning": "medium",
        "warn": "medium",
        "error": "high",
        "debug": "informational",
    }.get(level, level)
    if level not in LEVELS or not fmt or len(fmt) > 64 or not category or len(category) > 100:
        raise ValueError
    tags = raw.get("tags", [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    if (
        not isinstance(tags, list)
        or len(tags) > 32
        or not all(isinstance(t, str) and len(t) <= 64 for t in tags)
    ):
        raise ValueError

    def ip(*keys):
        value = pick(*keys)
        if not value:
            return None
        return canonical_ip(value)

    file_hash = pick("file_hash", "sha256", "SHA256", "md5", "sha1")
    if file_hash and (
        len(file_hash) not in (32, 40, 64, 128) or not re.fullmatch(r"[a-fA-F0-9]+", file_hash)
    ):
        raise ValueError
    url = pick("url", size=2048)
    event = {
        "event_id": pick("event_id", "RecordId", "EventRecordID", "uid"),
        "timestamp": _iso(stamp),
        "ingestion_timestamp": _iso(now),
        "source_type": fmt,
        "event_type": category,
        "host": pick(
            "host", "hostname", "Computer", "MachineName", "sensor_name", default="unknown"
        ),
        "severity": level,
        "source_ip": ip("source_ip", "src_ip", "src", "SRC", "id.orig_h", "IpAddress", "SourceIp"),
        "destination_ip": ip(
            "destination_ip", "dest_ip", "dst_ip", "dst", "DST", "id.resp_h", "DestinationIp"
        ),
        "source_port": _integer(
            pick("source_port", "src_port", "SPT", "id.orig_p", "IpPort", "SourcePort"), 65535
        ),
        "destination_port": _integer(
            pick(
                "destination_port", "dest_port", "dst_port", "DPT", "id.resp_p", "DestinationPort"
            ),
            65535,
        ),
        "username": pick("username", "user", "TargetUserName", "SubjectUserName"),
        "process_name": pick("process_name", "process", "ProcessName", "Image", size=1024),
        "file_hash": file_hash.lower() if file_hash else None,
        "event_code": code,
        "message": message or category,
        "raw_event": raw,
        "tags": tags,
        "parser_version": VERSION,
        "bytes_out": _integer(pick("bytes_out", "orig_bytes"), 2**63 - 1),
        "url": _url(url) if url else None,
        "domain": (pick("domain", "query", "server_name") or "").casefold().rstrip(".") or None,
    }
    if legacy_evtx and "Provider" in obj:
        # Older native conversions omitted this attribute. Match their identities
        # only when the same file digest is already registered in that workspace.
        original = json.dumps(
            {k: v for k, v in obj.items() if k != "Provider"},
            separators=(",", ":"),
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
        )
    event["fingerprint"] = hashlib.sha256(
        f"{identity_source or fmt}\n{event['timestamp']}\n{original}".encode()
    ).hexdigest()
    return event


def _line(line, fmt):
    if fmt in ("apache", "nginx", "auto") and (web := WEB.match(line)):
        src, ts, method, status = web.groups()
        return {
            "source_ip": src,
            "timestamp": ts,
            "event_type": "http",
            "message": f"{method} {status}",
            "status": status,
            "severity": "medium" if int(status) >= 500 else "informational",
        }, "web" if fmt == "auto" else fmt
    match = SYS.match(line)
    if not match or fmt in ("apache", "nginx"):
        raise ValueError
    pri, ts, host, msg = match.groups()
    level = (
        (
            "critical",
            "critical",
            "critical",
            "high",
            "medium",
            "low",
            "informational",
            "informational",
        )[int(pri) % 8]
        if pri
        else "informational"
    )
    item = {"timestamp": ts, "host": host, "message": msg, "severity": level}
    if ":" in msg:
        item["process_name"] = msg.split(":", 1)[0].split("[", 1)[0][:100]
    if ssh := SSH.search(msg):
        state, user, src, port = ssh.groups()
        item.update(
            username=user,
            source_ip=src,
            source_port=port,
            process_name="sshd",
            event_type="login_failed" if state == "Failed" else "login_success",
        )
        return item, "ssh"
    if fmt == "ssh":
        raise ValueError
    if "SRC=" in msg and "DST=" in msg:
        item.update(re.findall(r"\b(SRC|DST|SPT|DPT|PROTO)=([^ ]+)", msg))
        item["event_type"] = "network"
        return item, "firewall"
    if fmt == "firewall":
        raise ValueError
    return item, "syslog" if fmt == "auto" else fmt


def _object(pairs):
    d = dict(pairs)
    if len(pairs) != len(d):
        raise ValueError
    return d


def parse(
    data: bytes, format: str = "auto", progress=None, *, legacy_evtx=False
) -> tuple[list[dict], list[str]]:
    """Return normalized events and location-only errors, failing closed on batch limits."""
    if len(data) > MAX_FILE or format not in FORMATS:
        raise ValueError("Unsupported format or file exceeds 10 MiB")
    events, errors = [], []
    now = datetime.now(UTC)
    counts = {}

    def accept(row, source, *, legacy=False):
        event = _record(row, source, now, legacy_evtx=legacy)
        # Preserve e.g. identical second-resolution syslog lines in one file.
        # The nth occurrence gets the same identity on re-import.
        if not event["event_id"]:
            base = event["fingerprint"]
            counts[base] = counts.get(base, 0) + 1
            if counts[base] > 1:
                event["fingerprint"] = hashlib.sha256(f"{base}:{counts[base]}".encode()).hexdigest()
        events.append(event)

    if format == "evtx" or (format == "auto" and data.startswith(b"ElfFile\x00")):
        from .evtx import rows as decode

        binary = decode(data)
        for i, row in enumerate(binary, 1):
            if progress and (i == 1 or i % 200 == 0):
                progress(i - 1, len(binary))
            try:
                accept(row, "windows", legacy=legacy_evtx)
            except (ValueError, OverflowError, OSError, RecursionError):
                errors.append(f"Record {i}: invalid fields or size")
        return events, errors
    data = data.removeprefix(b"\xef\xbb\xbf").strip()
    if not data:
        return [], ["Empty log"]
    fmt = format
    first = data.partition(b"\n")[0]
    if fmt == "auto":
        if data.startswith(b"#"):
            fmt = "zeek"
        elif data.startswith((b"{", b"[")):
            fmt = "json"
        elif b"," in first and first.split(b",")[0].strip(b'"') in (
            b"time",
            b"timestamp",
            b"ts",
            b"event_type",
            b"host",
            b"source_type",
            b"TimeCreated",
        ):
            fmt = "csv"
    if fmt in (
        "json",
        "windows",
        "zeek",
        "suricata",
        "firewall",
        "wazuh",
        "osquery",
    ) and data.startswith((b"[", b"{")):
        try:
            obj = json.loads(data.decode(), object_pairs_hook=_object)
        except (ValueError, RecursionError):
            if data.startswith(b"["):
                return [], ["Invalid JSON array"]
        else:
            rows = obj if isinstance(obj, list) else [obj]
            if len(rows) > MAX_ROWS:
                raise ValueError("More than 20000 records")
            for i, row in enumerate(rows, 1):
                if progress and (i == 1 or i % 200 == 0):
                    progress(i - 1, len(rows))
                try:
                    accept(row, fmt)
                except (ValueError, OverflowError, OSError, RecursionError):
                    errors.append(f"Record {i}: invalid fields or size")
            return events, errors
    if data.count(b"\n") >= MAX_ROWS + 100:
        raise ValueError("Too many lines")
    headers = None
    lines = data.split(b"\n")
    for i, chunk in enumerate(lines, 1):
        if progress and (i == 1 or i % 200 == 0):
            progress(i - 1, len(lines))
        if not chunk.strip():
            continue
        if len(events) + len(errors) >= MAX_ROWS:
            raise ValueError("More than 20000 records")
        try:
            if len(chunk) > MAX_RECORD:
                raise ValueError
            line = chunk.decode().strip("\r")
            source = fmt
            if fmt == "zeek" and line.startswith("#"):
                if line.startswith("#fields\t"):
                    headers = line.split("\t")[1:]
                continue
            if fmt == "csv" or (fmt == "zeek" and headers is not None):
                cells = next(csv.reader([line], strict=True)) if fmt == "csv" else line.split("\t")
                if headers is None:
                    headers = cells
                    continue
                if len(headers) != len(set(headers)) or not all(headers) or len(headers) > 256:
                    raise ValueError
                row = dict(zip(headers, cells, strict=True))
            elif fmt in ("json", "jsonl", "suricata", "windows", "zeek", "wazuh", "osquery") or (
                fmt in ("auto", "firewall") and line.lstrip().startswith("{")
            ):
                row = json.loads(line, object_pairs_hook=_object)
                if source == "auto":
                    source = "json"
            else:
                row, source = _line(line, fmt)
            accept(row, source)
        except (ValueError, RecursionError, csv.Error, OverflowError, OSError):
            errors.append(f"Line {i}: invalid syntax, fields or size")
    return events, errors
