"""Self-contained, script-free local report. Only receives export-filtered records."""

import json
from html import escape

STYLE = """
@page { size: A4; margin: 16mm }
body{max-width:56rem;margin:auto;padding:2rem;color:#192c41;font:16px/1.55 system-ui,sans-serif;overflow-wrap:anywhere}
article{break-before:page;border-top:4px solid #087168;padding-block:1rem}
article:first-of-type{break-before:auto}
header{font-weight:750;letter-spacing:.12em;font-size:.8rem;color:#075d56}
h1{line-height:1.2;font-size:1.8rem;margin-bottom:.25rem} h2{font-size:1.1rem;color:#23405b}
dl{display:grid;grid-template-columns:minmax(6rem,24%) 1fr;gap:.35rem 1rem}
dt{font-weight:650}dd{margin:0}
pre{font:12px/1.5 ui-monospace,monospace;white-space:pre-wrap;background:#f3f6fa;padding:1rem;border-radius:6px}
small{color:#435b73}
@media print{body{padding:0} h1,h2{break-after:avoid}}
"""


def html_report(rows):
    pieces = [
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Cyber Sentinel · investigation report</title>',
        f"<style>{STYLE}</style>",
    ]
    for row in rows:

        def field(k):
            return escape(str(row.get(k, "—")))

        label = "SYNTHETIC LAB" if row.get("training") else "LOCAL WORKSPACE"
        pieces.append(
            f'<article dir="auto"><header>CYBER SENTINEL · {label} · #{field("id")}</header><h1>{field("title")}</h1><small>{field("created_at")} · {field("author")}</small><h2>Review summary</h2><p>{field("summary")}</p><dl>'
        )
        for name in ("resource", "scope", "confidence", "limitations", "recommendation"):
            pieces.append(f"<dt>{name.title()}</dt><dd>{field(name)}</dd>")
        pieces.append(
            "</dl><h2>References</h2><p>"
            + escape(" · ".join(row.get("references", [])) or "See aggregate data")
            + "</p>"
        )
        pieces.append(
            "<h2>Recorded observations</h2><pre>"
            + escape(json.dumps(row["data"], ensure_ascii=False, indent=2))
            + "</pre></article>"
        )
    return "".join(pieces)
