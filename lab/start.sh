#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VM="$DIR/vm"

[[ -f "$VM/servera.qcow2" ]] || { echo "no VM yet; run $DIR/setup.sh" >&2; exit 1; }
[[ -f "$VM/seed.iso" ]] || { echo "no seed.iso; run $DIR/setup.sh" >&2; exit 1; }

if [[ -f "$VM/qemu.pid" ]] && kill -0 "$(cat "$VM/qemu.pid")" 2>/dev/null; then
  echo "already running (pid $(cat "$VM/qemu.pid"))"
  exit 0
fi

qemu-system-x86_64 \
  -enable-kvm -cpu host -smp 2 -m 3072 \
  -drive file="$VM/servera.qcow2",if=virtio,format=qcow2 \
  -drive file="$VM/vdb.qcow2",if=virtio,format=qcow2 \
  -drive file="$VM/vdc.qcow2",if=virtio,format=qcow2 \
  -drive file="$VM/seed.iso",media=cdrom,readonly=on \
  -netdev user,id=net0,hostfwd=tcp:127.0.0.1:2222-:22 \
  -device virtio-net-pci,netdev=net0 \
  -display none -serial file:"$VM/serial.log" \
  -pidfile "$VM/qemu.pid" -daemonize

echo "VM started. Connect with: $DIR/ssh.sh"
"$DIR/server.sh" >/dev/null 2>&1 || true
