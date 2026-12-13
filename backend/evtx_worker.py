"""One-shot EVTX conversion. No paths, external provider catalogs or deleted records."""

import io
import json
import sys

if sys.platform != "win32":
    import resource

from evtx import PyEvtxParser

MAX_INPUT = 10 * 1024**2
MAX_OUTPUT = 16 * 1024**2
MAX_ROWS = 20_000


def scalar(x):
    if isinstance(x, dict):
        x = x.get("#text")
    if isinstance(x, (int, str)) and len(str(x)) <= 1024:
        return str(x)
    return None


def convert(r):
    event = json.loads(r["data"])["Event"]
    meta = event["System"]
    when = meta.get("TimeCreated") or {}
    stamp = (when.get("#attributes") or {}).get("SystemTime") or r["timestamp"].removesuffix(" UTC")
    fields = event.get("EventData") or {}
    provider = meta.get("Provider")
    if isinstance(provider, dict):
        provider = (provider.get("#attributes") or {}).get("Name")
    record = {
        "timestamp": stamp,
        "Computer": scalar(meta.get("Computer")),
        "EventID": scalar(meta["EventID"]),
        "EventRecordID": str(r["event_record_id"]),
        "Channel": scalar(meta.get("Channel")),
        "severity": {"1": "critical", "2": "high", "3": "medium"}.get(
            str(meta.get("Level")), "informational"
        ),
        "tags": ["evtx"],
    }
    if provider is not None:
        if not scalar(provider):
            raise ValueError
        record["Provider"] = scalar(provider)
    for k in (
        "TargetUserName",
        "SubjectUserName",
        "IpAddress",
        "IpPort",
        "ProcessName",
        "SourceIp",
        "DestinationIp",
        "SourcePort",
        "DestinationPort",
        "Image",
    ):
        if v := scalar(fields.get(k)):
            record[k] = v
    return record


def limits():
    if sys.platform == "win32":
        from backend.worker_limits import windows_limits

        windows_limits(8, 512)
    else:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
        if sys.platform.startswith("linux"):
            _, hard = resource.getrlimit(resource.RLIMIT_AS)
            bound = 512 * 1024**2
            if hard != resource.RLIM_INFINITY:
                bound = min(bound, hard)
            resource.setrlimit(resource.RLIMIT_AS, (bound, bound))


def encode(items):
    used = 0
    for i, item in enumerate(items, 1):
        if i > MAX_ROWS:
            raise ValueError
        try:
            record = convert(item)
        except (TypeError, ValueError, KeyError, AttributeError):
            record = None
        line = json.dumps(record, ensure_ascii=True)
        used += len(line) + 1
        if used > MAX_OUTPUT:
            raise ValueError
        yield line


def run():
    limits()
    content = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(content) > MAX_INPUT:
        raise ValueError
    parser = PyEvtxParser(io.BytesIO(content), number_of_threads=1, validate_checksums=True)
    for line in encode(parser.records_json()):
        print(line)


if __name__ == "__main__":
    run()
