"""Local observable interchange and opt-in descriptive analysis."""

import math
import statistics
from collections import Counter

from sqlalchemy import select

from .db import Event


def stix_observables(bundle):
    """Map a deliberately small subset of STIX 2.1 SCOs. Reject any unknown object."""
    if bundle.get("type") != "bundle" or not isinstance(bundle.get("objects"), list):
        raise ValueError("Expected a STIX bundle")
    out = []
    for obj in bundle["objects"]:
        kind = obj["type"]
        if obj.get("spec_version") != "2.1" or any(
            k in obj for k in ["object_marking_refs", "granular_markings", "extensions", "defanged"]
        ):
            raise ValueError("Only unmarked, simple STIX 2.1 observables are supported")
        if kind == "file":
            mapped = "hash"
            value = obj["hashes"]["SHA-256"]
            if len(value) != 64:
                raise ValueError("Expected SHA-256")
        else:
            mapped = {
                "ipv4-addr": "ip",
                "ipv6-addr": "ip",
                "domain-name": "domain",
                "url": "url",
            }.get(kind)
            if mapped is None:
                raise ValueError("Unsupported object. No STIX pattern interpretation")
            value = obj["value"]
        out.append(
            dict(
                type=mapped,
                value=value,
                source="STIX 2.1 · " + obj["id"],
                status="inactive",
                confidence=0,
            )
        )
    return out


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
