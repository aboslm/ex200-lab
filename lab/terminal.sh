#!/usr/bin/env bash
# Start the browser terminal bridge (ttyd) for the simulator's Live terminal button.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="$DIR/bin/ttyd"

[[ -x "$BIN" ]] || { echo "ttyd missing at $BIN" >&2; exit 1; }
[[ -f "$DIR/vm/id_ed25519" ]] || { echo "VM key missing; run setup.sh" >&2; exit 1; }

if ss -ltn 2>/dev/null | grep -q '127.0.0.1:7681'; then
  echo "terminal already running on http://127.0.0.1:7681"
  exit 0
fi

setsid -f "$BIN" -p 7681 -i 127.0.0.1 -W \
  ssh -t -i "$DIR/vm/id_ed25519" -p 2222 \
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
  root@127.0.0.1 >"$DIR/vm/ttyd.log" 2>&1

sleep 1
if ss -ltn 2>/dev/null | grep -q '127.0.0.1:7681'; then
  echo "terminal ready: http://127.0.0.1:7681"
else
  echo "failed to start ttyd:" >&2
  tail -20 "$DIR/vm/ttyd.log" >&2 || true
  exit 1
fi
