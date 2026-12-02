#!/usr/bin/env bash
# One Rocky 9 VM for real EX200 command practice. Run as your normal user:
#   ~/redhattest/lab/setup.sh
# It asks for your sudo password once, to install QEMU.
set -euo pipefail

LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VM_DIR="$LAB_DIR/vm"
SSH_PORT=2222
IMG_URL="https://dl.rockylinux.org/pub/rocky/9/images/x86_64/Rocky-9-GenericCloud-Base.latest.x86_64.qcow2"

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
die() { printf '\033[31merror:\033[0m %s\n' "$*" >&2; exit 1; }

[[ $EUID -ne 0 ]] || die "run as your normal user, not with sudo; the script calls sudo only for pacman"
[[ -e /dev/kvm ]] || die "/dev/kvm is missing; enable virtualization in BIOS"
command -v sudo >/dev/null || die "sudo not found"

if ! command -v qemu-system-x86_64 >/dev/null || ! command -v cloud-localds >/dev/null; then
  say "Installing QEMU (your password is needed once)"
  sudo pacman -S --needed --noconfirm qemu-base cloud-utils curl
fi

command -v qemu-system-x86_64 >/dev/null || die "qemu-system-x86_64 not found after install"
command -v cloud-localds >/dev/null || die "cloud-localds not found after install"

mkdir -p "$VM_DIR"
cd "$VM_DIR"

say "Downloading Rocky 9 cloud image (~650 MB)"
if [[ ! -s rocky9-base.qcow2 ]]; then
  curl -fL --retry 8 --retry-delay 5 -C - -o rocky9-base.qcow2 "$IMG_URL"
fi

if curl -fsSL "$IMG_URL.CHECKSUM" -o CHECKSUM 2>/dev/null && [[ -s CHECKSUM ]]; then
  want=$(awk '/SHA256/ && /qcow2/ {print $NF}' CHECKSUM | head -1)
  got=$(sha256sum rocky9-base.qcow2 | awk '{print $1}')
  [[ -z $want || $want == "$got" ]] || die "checksum mismatch: got $got, want $want"
  echo "checksum OK"
fi

if [[ ! -f id_ed25519 ]]; then
  ssh-keygen -t ed25519 -N "" -f id_ed25519 >/dev/null
fi
PUB=$(cat id_ed25519.pub)

say "Creating disks"
[[ -f servera.qcow2 ]] || qemu-img create -f qcow2 -b "$VM_DIR/rocky9-base.qcow2" -F qcow2 servera.qcow2 30G >/dev/null
[[ -f vdb.qcow2 ]]     || qemu-img create -f qcow2 vdb.qcow2 10G >/dev/null
[[ -f vdc.qcow2 ]]     || qemu-img create -f qcow2 vdc.qcow2 6G >/dev/null

say "Writing cloud-init seed"
cat > user-data <<'EOF'
#cloud-config
hostname: servera
fqdn: servera.lab.example.com
manage_etc_hosts: true
users:
  - name: devuser
    uid: 2002
    groups: wheel
    shell: /bin/bash
    lock_passwd: false
    ssh_authorized_keys:
      - __PUBKEY__
  - name: remoteuser2
    uid: 2001
    shell: /bin/bash
    home: /home/guests/remoteuser2
    create_home: false
    lock_passwd: false
    ssh_authorized_keys:
      - __PUBKEY__
chpasswd:
  list: |
    root:redhat
    devuser:redhat
    remoteuser2:redhat
  expire: false
ssh_pwauth: true
write_files:
  - path: /root/.ssh/authorized_keys
    owner: root:root
    permissions: '0600'
    content: |
      __PUBKEY__
  - path: /etc/ssh/sshd_config.d/99-exam.conf
    content: |
      PermitRootLogin yes
      PasswordAuthentication yes
  - path: /etc/yum.repos.d/zz-provision.repo
    content: |
      [baseos]
      name=Rocky BaseOS
      baseurl=https://dl.rockylinux.org/pub/rocky/9/BaseOS/x86_64/os/
      enabled=1
      gpgcheck=0

      [appstream]
      name=Rocky AppStream
      baseurl=https://dl.rockylinux.org/pub/rocky/9/AppStream/x86_64/os/
      enabled=1
      gpgcheck=0
packages:
  - firewalld
  - podman
  - nfs-utils
  - chrony
  - lvm2
runcmd:
  - [ sh, -c, "passwd -u root || true" ]
  - [ sh, -c, "systemctl restart sshd" ]
  - [ sh, -c, "setenforce 1 || true; sed -i 's/^SELINUX=.*/SELINUX=enforcing/' /etc/selinux/config" ]
  - [ sh, -c, "systemctl enable --now firewalld" ]
  - [ sh, -c, "dnf remove -y vim-enhanced || true" ]
  - [ sh, -c, "mkdir -p /home/guests/remoteuser2; chown 2001:2001 /home/guests/remoteuser2; chmod 700 /home/guests/remoteuser2" ]
  - [ sh, -c, "printf '127.0.0.1 classroom.example.com\\n' >> /etc/hosts" ]
  - [ sh, -c, "printf '/home/guests 127.0.0.0/8(rw,sync,no_subtree_check)\\n' > /etc/exports; systemctl enable --now nfs-server" ]
  - [ sh, -c, "for i in $(seq 1 30); do [ -b /dev/vdc ] && break; sleep 1; done; pvcreate -y /dev/vdc; vgcreate vg /dev/vdc; lvcreate -y -L 100M -n myvol vg; mkfs.ext4 -F /dev/vg/myvol" ]
  - [ sh, -c, "rm -f /etc/yum.repos.d/*.repo; dnf clean all" ]
EOF

cat > meta-data <<'EOF'
instance-id: servera-lab-01
local-hostname: servera
EOF

sed -i "s|__PUBKEY__|$PUB|g" user-data

rm -f seed.iso
cloud-localds seed.iso user-data meta-data

say "Starting the VM"
if [[ -f qemu.pid ]] && kill -0 "$(cat qemu.pid)" 2>/dev/null; then
  echo "already running (pid $(cat qemu.pid))"
else
  rm -f serial.log
  qemu-system-x86_64 \
    -enable-kvm -cpu host -smp 2 -m 3072 \
    -drive file="$VM_DIR/servera.qcow2",if=virtio,format=qcow2 \
    -drive file="$VM_DIR/vdb.qcow2",if=virtio,format=qcow2 \
    -drive file="$VM_DIR/vdc.qcow2",if=virtio,format=qcow2 \
    -drive file="$VM_DIR/seed.iso",media=cdrom,readonly=on \
    -netdev user,id=net0,hostfwd=tcp:127.0.0.1:${SSH_PORT}-:22 \
    -device virtio-net-pci,netdev=net0 \
    -display none -serial file:"$VM_DIR/serial.log" \
    -pidfile "$VM_DIR/qemu.pid" -daemonize
fi

say "Waiting for SSH (first boot installs packages; 2-5 minutes)"
ok=0
for i in $(seq 1 120); do
  if ssh -i "$VM_DIR/id_ed25519" -p "$SSH_PORT" \
       -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
       -o ConnectTimeout=3 -o BatchMode=yes root@127.0.0.1 true 2>/dev/null; then
    ok=1
    break
  fi
  printf '.'
  sleep 5
done
echo
if [[ $ok -ne 1 ]]; then
  echo "SSH did not come up. Last serial output:"
  tail -30 "$VM_DIR/serial.log" 2>/dev/null || true
  die "VM is running but SSH is not ready; check $VM_DIR/serial.log"
fi

"$DIR/server.sh" >/dev/null 2>&1 || true

say "Ready"
cat <<EOF
  Connect:   $LAB_DIR/ssh.sh
  Or:        ssh -i $VM_DIR/id_ed25519 -p $SSH_PORT root@127.0.0.1
  Password:  redhat   (root, devuser, remoteuser2)
  Stop:      $LAB_DIR/stop.sh
  Reset:     $LAB_DIR/reset.sh
  Notes:     $LAB_DIR/LAB-NOTES.md
EOF
