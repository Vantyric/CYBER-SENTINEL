#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
if [ "${1:-}" = "--install" ] || [ ! -x .venv/bin/python ] || [ ! -s frontend/dist/index.html ]; then
    for tool in uv node npm; do
        command -v "$tool" >/dev/null || { echo "Install $tool · راجع docs/DEPLOYMENT-GUIDE.md"; exit 1; }
    done
    [ "$(node -p 'process.versions.node.split(".")[0]')" = 24 ] || { echo 'Node.js 24 required'; exit 1; }
    uv sync --python 3.13 --frozen
    (cd frontend && npm ci && npm run build)
    if [ "${1:-}" = "--install" ]; then exit 0; fi
fi
exec .venv/bin/python -m scripts.workspace "$@"
