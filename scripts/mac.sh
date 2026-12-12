#!/bin/bash
# Local SQLite operator helper. Foreground service, explicitly selected data directory.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
fail() { printf '%s\n' "$1" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "Missing $1 · الأداة غير مثبّتة. راجع docs/MAC.ar.md"; }
[ -z "${DATABASE_URL:-}" ] || fail 'This helper supports default SQLite only · راجع دليل PostgreSQL'
export SENTINEL_DATA="${SENTINEL_DATA:-$PWD/data}"
export SECURE_COOKIE=0
port="${SENTINEL_PORT:-8765}"
cli() { .venv/bin/python -m backend.cli "$@"; }
installed() {
  [ -x .venv/bin/python ] && [ -s frontend/dist/index.html ] || fail 'Run ./scripts/mac.sh install first · ثبّت التبعيات أولًا'
}
existing() {
  installed
  [ -s "$SENTINEL_DATA/sentinel.sqlite" ] || fail 'Select the existing SENTINEL_DATA or use init or demo for a new workspace · اختر مجلد البيانات أولًا'
}
case "${1:-help}" in
  install)
    need uv
    need node
    need npm
    [ "$(node -p 'process.versions.node.split(".")[0]')" = 24 ] || fail 'Select Node.js 24 · اختر إصدار Node.js 24'
    uv sync --frozen --python 3.13
    (cd frontend && npm ci && npm run build)
    installed
    cli --help >/dev/null
    printf '%s\n' 'Ready · تم التثبيت'
    ;;
  init|demo)
    installed
    [ ! -e "$SENTINEL_DATA/sentinel.sqlite" ] || fail 'Existing workspace · توجد قاعدة سابقة. استخدم start'
    printf '%s\n' 'Save the one-time credential privately · احفظ كلمة المرور في مكان خاص'
    if [ "$1" = demo ]; then cli init --username analyst --demo; else cli init --username analyst; fi
    ;;
  check)
    existing
    cli status
    ;;
  start)
    existing
    printf '%s\n' "http://127.0.0.1:$port · Control+C to stop · للإيقاف"
    exec .venv/bin/python -m backend.cli serve --port "$port"
    ;;
  backup)
    existing
    [ "$#" -eq 2 ] || fail 'backup NEW_SNAPSHOT_DIRECTORY'
    cli backup "$2"
    shasum -a 256 "$2/manifest.json"
    ;;
  restore)
    installed
    [ "$#" -eq 3 ] || fail 'restore SNAPSHOT NEW_DIRECTORY'
    cli restore "$2" "$3"
    SENTINEL_DATA="$3" cli status
    ;;
  upgrade)
    installed
    [ "$#" -eq 3 ] || fail 'upgrade FOLLOW_UP_SNAPSHOT NEW_DIRECTORY'
    cli restore "$2" "$3"
    SENTINEL_DATA="$3" cli upgrade
    SENTINEL_DATA="$3" cli status
    ;;
  *)
    printf '%s\n' 'Usage: ./scripts/mac.sh install | init | demo | start | check | backup NEW | restore SNAPSHOT NEW | upgrade FOLLOW_UP_SNAPSHOT NEW' 'Stop the foreground service with Control+C before database operations. راجع docs/MAC.ar.md'
    ;;
esac
