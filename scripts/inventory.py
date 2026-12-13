"""Export locked package names, origins and declared licenses. No registry access."""

import csv
import json
import tomllib
from importlib import metadata
from pathlib import Path
from urllib.parse import quote

root = Path(__file__).resolve().parents[1]
docs = root / "docs"
licenses = {
    "pywin32": "PSF-2.0",
    "detect-secrets": "Apache-2.0",
    "colorama": "BSD-3-Clause",
    "tzdata": "Apache-2.0",
    "apache software license": "Apache-2.0",
}
components = {}


def record(kind, name, version, license):
    ref = f"pkg:{kind}/{quote(name, safe='/')}@{version}"
    components[ref] = dict(
        type="library",
        name=name,
        version=version,
        purl=ref,
        licenses=[{"license": {"name": license}}],
    )


for p in tomllib.loads((root / "uv.lock").read_text())["package"]:
    name = p["name"]
    if name == "cyber-sentinel":
        continue
    if name in licenses:
        lic = licenses[name]
    else:
        m = metadata.metadata(name)
        lic = (
            m.get("License-Expression")
            or next(
                (
                    v.split(" :: ")[-1]
                    for v in m.get_all("Classifier", [])
                    if v.startswith("License :: OSI Approved")
                ),
                None,
            )
            or m["License"]
        )
    lic = licenses.get(lic.lower(), lic)
    record("pypi", name, p["version"], lic.splitlines()[0])

for path, p in json.loads((root / "frontend/package-lock.json").read_text())["packages"].items():
    if not path:
        continue
    record("npm", path.split("node_modules/")[-1], p["version"], p["license"])
with (docs / "DEPENDENCIES.csv").open("w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(["name", "version", "declared_license", "purl"])
    for ref, p in sorted(components.items()):
        writer.writerow([p["name"], p["version"], p["licenses"][0]["license"]["name"], ref])
(docs / "sbom.cdx.json").write_text(
    json.dumps(
        dict(
            bomFormat="CycloneDX",
            specVersion="1.5",
            version=1,
            components=list(components.values()),
        ),
        indent=2,
    )
    + "\n"
)
