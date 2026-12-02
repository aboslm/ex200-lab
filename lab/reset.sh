#!/usr/bin/env bash
# Wipe the VM and rebuild it from the pristine cloud image.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VM="$DIR/vm"

"$DIR/stop.sh" || true
rm -f "$VM/servera.qcow2" "$VM/vdb.qcow2" "$VM/vdc.qcow2" "$VM/seed.iso" "$VM/qemu.pid"
exec "$DIR/setup.sh"
