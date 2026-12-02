#!/usr/bin/env bash
# Fetch the third-party assets the web terminal needs (not committed).
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$DIR/bin" "$DIR/web/assets"

if [[ ! -x "$DIR/bin/ttyd" ]]; then
  echo "fetching ttyd (optional fallback terminal)"
  curl -fL -o "$DIR/bin/ttyd" \
    https://github.com/tsl0922/ttyd/releases/latest/download/ttyd.x86_64
  chmod +x "$DIR/bin/ttyd"
fi

fetch() { # dest url
  [[ -s "$1" ]] && return 0
  echo "fetching $(basename "$1")"
  curl -fsSL "$2" -o "$1"
}
fetch "$DIR/web/assets/xterm.js"    "https://cdn.jsdelivr.net/npm/@xterm/xterm@5.5.0/lib/xterm.js"
fetch "$DIR/web/assets/xterm.css"   "https://cdn.jsdelivr.net/npm/@xterm/xterm@5.5.0/css/xterm.css"
fetch "$DIR/web/assets/addon-fit.js" "https://cdn.jsdelivr.net/npm/@xterm/addon-fit@0.10.0/lib/addon-fit.js"

echo "assets ready"
