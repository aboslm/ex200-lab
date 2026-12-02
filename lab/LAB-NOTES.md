# One-VM Lab — How to Use It

This is a real Rocky 9 machine for running the exam commands. The browser
simulator gives you the tasks, the teaching, and the static check; this VM
gives you real output.

## Start / connect

```bash
cd ~/redhattest
./lab/setup.sh          # first time: installs QEMU, downloads ~650 MB, boots
./lab/server.sh         # starts the simulator + embedded terminal
xdg-open http://127.0.0.1:8000/
```

Use **Live terminal** in the page. `./lab/ssh.sh` is the fallback.

Password (if you use `ssh` without the key): `redhat` — for `root`,
`devuser`, and `remoteuser2`.

Other commands:

```bash
./lab/start.sh          # boot after a stop
./lab/stop.sh           # shut down
./lab/reset.sh          # wipe and rebuild the VM from the clean image
tail -f lab/vm/serial.log   # boot log if SSH does not come up
```

## What to do

1. Open `EX200-exam-simulator.html` for the task text and **Learn this task**.
2. In a second window, `./lab/ssh.sh` and run the commands for real.
3. Run the real checker on the VM:

```bash
LAB=1 /root/grade.sh
```

Copy `grade.sh` to the VM first:

```bash
scp -i lab/vm/id_ed25519 -P 2222 grade.sh root@127.0.0.1:/root/
```

## What works on this VM

| Tasks | Status |
|---|---|
| Q2–Q18 | Fully executable. Real `dnf`, `systemctl`, SELinux, firewalld, podman, httpd. |
| Q20, Q21, Q22 | LVM and swap on `/dev/vdb`; `vg/myvol` is pre-created on `/dev/vdc`. |
| Q1 | **Do not change the IP** — the VM uses QEMU user networking (10.0.2.15). Changing it cuts SSH. Practice the `nmcli` steps in the simulator; on the VM you can set the hostname and inspect with `nmcli`. |
| Q19 | Not available: it needs a bootloader console and a second system. Practice it from the answer key. |

## Task-specific notes

- **Q2 repos**: the public Rocky URLs work from this VM:
  `https://dl.rockylinux.org/pub/rocky/9/BaseOS/x86_64/os/` and
  `https://dl.rockylinux.org/pub/rocky/9/AppStream/x86_64/os/`.
  (The real exam uses a local `content.example.com`; the steps are identical.)
- **Q7 chrony**: use `pool 2.pool.ntp.org iburst` — the VM has internet.
  `classroom.example.com` points back to the VM itself, so it is not a usable
  time source.
- **Q11 autofs**: `classroom.example.com` resolves to `127.0.0.1`, and the VM
  exports `/home/guests` to itself, so the autofs task actually mounts.
- **Q15/Q16**: `devuser` exists (password `redhat`). `loginctl enable-linger`
  and the systemd user service work normally.
- **Q20/Q22**: `/dev/vdb` is a blank 10 GB disk. Partition it.
- **Q21**: `vg/myvol` already exists on `/dev/vdc` at 100 MB, ext4.

## Reset

`./lab/reset.sh` destroys the VM and recreates it from the cloud image. It
keeps the downloaded base image, so it does not download again.
