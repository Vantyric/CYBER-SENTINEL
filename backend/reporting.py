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


def html_report(rows, *, lang="en"):
    """Translate the layout, retain recorded statements verbatim in their own direction."""
    ar = lang == "ar"
    direction = "rtl" if ar else "ltr"

    def tr(en, arabic):
        return arabic if ar else en

    title = tr("Investigation report", "تقرير التحقيق")
    pieces = [
        f'<!doctype html><html lang="{lang}" dir="{direction}"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width">'
        f"<title>Cyber Sentinel · {title}</title><style>{STYLE}</style><body>",
    ]
    for row in rows:

        def field(k):
            return escape(str(row.get(k, "—")))

        label = (
            tr("SYNTHETIC LAB", "تدريب اصطناعي")
            if row.get("training")
            else tr("LOCAL WORKSPACE", "مساحة محلية")
        )
        pieces.append(
            f"<article><header>CYBER SENTINEL · {label} · <bdi>#{field('id')}</bdi></header>"
            f'<h1 dir="auto">{field("title")}</h1><small><bdi>{field("created_at")}</bdi> · <bdi>{field("author")}</bdi></small>'
            f'<h2>{tr("Review summary", "ملخص المراجعة")}</h2><p dir="auto">{field("summary")}</p><dl>'
        )
        for name, translation in (
            ("resource", "المورد"),
            ("scope", "النطاق"),
            ("confidence", "الثقة"),
            ("limitations", "الحدود"),
            ("recommendation", "التوصية"),
        ):
            pieces.append(
                f'<dt>{tr(name.title(), translation)}</dt><dd dir="auto">{field(name)}</dd>'
            )
        pieces.append(
            f'</dl><h2>{tr("References", "المراجع")}</h2><p dir="auto">'
            + escape(
                " · ".join(row.get("references", []))
                or tr("See aggregate data", "راجع البيانات المجمعة")
            )
            + "</p>"
        )
        pieces.append(
            f'<h2>{tr("Recorded observations", "الملاحظات المسجلة")}</h2><pre dir="ltr">'
            + escape(json.dumps(row["data"], ensure_ascii=False, indent=2))
            + "</pre></article>"
        )
    return "".join(pieces) + "</body></html>"
