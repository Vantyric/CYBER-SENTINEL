"""Local observable interchange and opt-in descriptive analysis."""

import ipaddress
import json
import math
import re
import statistics
from collections import Counter
from datetime import UTC, datetime
from urllib.parse import urlsplit
from uuid import UUID, uuid4, uuid5

from sqlalchemy import select

from .db import Event

_HASHES = {"MD5": 32, "SHA-1": 40, "SHA-256": 64, "SHA-512": 128}
_SCO_NAMESPACE = UUID("00abedb4-aa42-466c-9c01-fed23315a9b7")
_PATTERN = re.compile(
    r"\[\s*(?:(ipv4-addr|ipv6-addr|domain-name|url):value|file:hashes\.(MD5|'SHA-(?:1|256|512)'))"
    r"\s*=\s*'([^'\\\x00-\x20]{1,1024})'\s*\]",
    re.ASCII,
)


def _timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", value, re.ASCII
    ):
        raise ValueError("Expected STIX timestamp in UTC")
    return datetime.fromisoformat(value)


def _pattern(obj):
    """Translate one complete equality expression. Compound patterns fail closed."""
    if obj.get("pattern_type") != "stix" or obj.get("pattern_version", "2.1") != "2.1":
        raise ValueError("Expected STIX 2.1 pattern type")
    expr = obj.get("pattern")
    match = _PATTERN.fullmatch(expr) if isinstance(expr, str) and len(expr) <= 1200 else None
    if not match:
        raise ValueError("Only a single supported equality test in brackets is accepted")
    start = _timestamp(obj.get("valid_from"))
    if start > datetime.now(UTC):
        raise ValueError("Future validity is unsupported")
    props = {
        "confidence": obj.get("confidence", 0),
        "notes": "STIX indicator valid from " + start.isoformat(),
    }
    if type(props["confidence"]) is not int or not 0 <= props["confidence"] <= 100:
        raise ValueError("Expected integer confidence between 0 and 100")
    if "valid_until" in obj:
        expiry = _timestamp(obj["valid_until"])
        if expiry <= start:
            raise ValueError("Invalid STIX validity interval")
        props["expires_at"] = expiry.isoformat()
    if match[2]:
        return {"type": "file", "hashes": {match[2].strip("'"): match[3]}}, props
    return {"type": match[1], "value": match[3]}, props


def _values(obj):
    kind = obj.get("type")
    if kind == "file":
        hashes = obj.get("hashes")
        if not isinstance(hashes, dict) or not hashes or set(hashes) - set(_HASHES):
            raise ValueError("Expected supported STIX file hashes")
        for key, value in hashes.items():
            if (
                not isinstance(value, str)
                or len(value) != _HASHES[key]
                or not re.fullmatch(r"[A-Fa-f0-9]+", value)
            ):
                raise ValueError("File hash does not match its declared algorithm")
            yield "hash", value.lower()
        return
    if kind not in ("ipv4-addr", "ipv6-addr", "domain-name", "url"):
        raise ValueError("Unsupported STIX observable")
    value = obj.get("value")
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 1024
        or any(c.isspace() or ord(c) < 32 for c in value)
    ):
        raise ValueError("Expected a simple observable value")
    if kind in ("ipv4-addr", "ipv6-addr"):
        try:
            addr = ipaddress.ip_address(value)
        except ValueError as exc:
            raise ValueError("Invalid STIX IP address") from exc
        if "%" in value or kind != f"ipv{addr.version}-addr":
            raise ValueError("Unexpected IP family or zone")
        yield "ip", str(addr)
    elif kind == "domain-name":
        if not re.fullmatch(r"(?=.{1,253}\.?$)(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,63}\.?", value):
            raise ValueError("Expected a supported domain")
        yield "domain", value.casefold().rstrip(".")
    elif kind == "url":
        url = urlsplit(value)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username is not None
            or url.query
            or url.fragment
            or "\\" in value
        ):
            raise ValueError("Unsupported URL or private URL components")
        yield "url", value


def stix_observables(bundle):
    """Map a bounded, unmarked STIX 2.1 subset into inactive review records."""
    if (
        not isinstance(bundle, dict)
        or bundle.get("type") != "bundle"
        or any(k in bundle for k in ("object_marking_refs", "granular_markings", "extensions"))
        or not isinstance(bundle.get("objects"), list)
        or not 1 <= len(bundle["objects"]) <= 1000
    ):
        raise ValueError("Expected a STIX bundle with 1–1,000 objects")
    out = []
    for obj in bundle["objects"]:
        if (
            not isinstance(obj, dict)
            or obj.get("spec_version") != "2.1"
            or any(
                k in obj
                for k in ("object_marking_refs", "granular_markings", "extensions", "defanged")
            )
            or obj.get("revoked", False) is not False
        ):
            raise ValueError("Only unmarked, non-revoked simple STIX 2.1 objects are supported")
        kind = obj.get("type")
        id_ = obj.get("id")
        if (
            not isinstance(kind, str)
            or not isinstance(id_, str)
            or not id_.startswith(kind + "--")
            or len(id_) > 90
            or not re.fullmatch(
                r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", id_[len(kind) + 2 :]
            )
        ):
            raise ValueError("Invalid typed STIX identifier")
        observable, extra = _pattern(obj) if kind == "indicator" else (obj, {})
        for mapped, value in _values(observable):
            out.append(
                {
                    "type": mapped,
                    "value": value,
                    "source": "STIX 2.1 · " + id_,
                    "status": "inactive",
                    "confidence": 0,
                    **extra,
                }
            )
            if len(out) > 1000:
                raise ValueError("More than 1,000 flattened observable values")
    return out


def stix_bundle(rows):
    """Export minimal SCOs without notes, labels, actor or local confidence."""
    objects = []
    for row in rows:
        kind = row["type"]
        value = row["value"]
        if kind == "ip":
            kind = f"ipv{ipaddress.ip_address(value).version}-addr"
        elif kind == "domain":
            kind = "domain-name"
        elif kind == "hash":
            kind = "file"
        elif kind != "url":
            raise ValueError("Unsupported local indicator")
        if kind == "file":
            algorithm = {n: name for name, n in _HASHES.items()}.get(len(value))
            props = {"hashes": {algorithm: value}}
        else:
            props = {"value": value}
        list(_values({"type": kind, **props}))
        # These objects have only one contributing property and string values.
        canonical = json.dumps(props, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        objects.append(
            {
                "type": kind,
                "spec_version": "2.1",
                "id": f"{kind}--{uuid5(_SCO_NAMESPACE, canonical)}",
                **props,
            }
        )
    return {"type": "bundle", "id": f"bundle--{uuid4()}", "objects": objects}


def spikes(values):
    """Describe the final bucket against earlier ones. No persistence or alerting."""
    if len(values) < 8:
        raise ValueError("Eight or more buckets required")
    baseline = statistics.median(values[:-1])
    mad = statistics.median(abs(x - baseline) for x in values[:-1])
    threshold = baseline + max(5, math.ceil(3 * 1.4826 * mad))
    return dict(
        baseline=baseline,
        mad=mad,
        threshold=threshold,
        observed=values[-1],
        review=values[-1] > threshold,
    )


def summary(db, overview):
    types = Counter(db.scalars(select(Event.event_type).order_by(Event.id.desc()).limit(5000)))
    return dict(
        experimental=True,
        method="Last interval vs previous 23 intervals. Median + max(5, 3 scaled MAD).",
        activity=spikes([b["events"] for b in overview["series"]]),
        top_types_last_5000=types.most_common(10),
        caution="No learned model or validation on field data. Never use as an incident verdict.",
    )
