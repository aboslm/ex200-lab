#!/usr/bin/env bash
# Start the local web app (simulator + embedded real terminal).
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ -s "$DIR/web/assets/xterm.js" ]] || "$DIR/fetch-assets.sh"

if ss -ltn 2>/dev/null | grep -q '127.0.0.1:8000'; then
  echo "already running: http://127.0.0.1:8000/"
  exit 0
fi

setsid -f node "$DIR/web/server.js" >"$DIR/vm/web.log" 2>&1
sleep 1

if ss -ltn 2>/dev/null | grep -q '127.0.0.1:8000'; then
  echo "ready: http://127.0.0.1:8000/"
else
  echo "failed to start web server:" >&2
  tail -20 "$DIR/vm/web.log" >&2 || true
  exit 1
fi
