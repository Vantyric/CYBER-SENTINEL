"""One-shot EVTX conversion. No paths, external provider catalogs or deleted records."""

import io
import json
import resource
import sys

from evtx import PyEvtxParser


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


def run():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
    if sys.platform.startswith("linux"):
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2,) * 2)
    stream = io.BytesIO(sys.stdin.buffer.read(10 * 1024**2 + 1))
    parser = PyEvtxParser(stream, number_of_threads=1, validate_checksums=True)
    used = 0
    for i, item in enumerate(parser.records_json(), 1):
        if i > 20000:
            raise ValueError
        try:
            record = convert(item)
        except (TypeError, ValueError, KeyError, AttributeError):
            record = None
        line = json.dumps(record, ensure_ascii=True)
        used += len(line) + 1
        if used > 16 * 1024**2:
            raise ValueError
        print(line)


if __name__ == "__main__":
    run()
