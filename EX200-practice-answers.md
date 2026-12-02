# RHCSA Practice Exam — Answer Key & Grading Notes

Do not read this until your 3-hour timer is done. All commands assume `root`
unless a `su -` is shown.

---

## Q1 — Static networking

```bash
hostnamectl set-hostname servera.lab.example.com

nmcli connection show                       # find your connection name
nmcli connection modify "Wired connection 1" \
  ipv4.method manual \
  ipv4.addresses 172.25.250.10/24 \
  ipv4.gateway 172.25.250.254 \
  ipv4.dns 172.25.250.254
nmcli connection up "Wired connection 1"

# Verify
ip -4 addr show
ip route
cat /etc/resolv.conf
hostname -f
```

Persistent check: `nmcli -g ipv4.method connection show "Wired connection 1"`
must return `manual`.

`nmtui` is also acceptable if the interface is the only one configured.

---

## Q2 — Repositories

On **both** systems create `/etc/yum.repos.d/exam.repo`:

```ini
[baseos]
name=BaseOS
baseurl=http://content.example.com/rhel9/BaseOS
enabled=1
gpgcheck=0

[appstream]
name=AppStream
baseurl=http://content.example.com/rhel9/AppStream
enabled=1
gpgcheck=0
```

```bash
dnf clean all
dnf repolist
```

Both `baseos` and `appstream` must appear. A repo that is defined but
disabled fails the task.

---

## Q3 — Users and groups

```bash
groupadd sysadmins
useradd -G sysadmins lisa
useradd -G sysadmins alex
useradd -s /sbin/nologin bob

echo f0rgetme | passwd --stdin lisa
echo f0rgetme | passwd --stdin alex
echo f0rgetme | passwd --stdin bob
```

Verify:

```bash
id lisa          # groups must include sysadmins
id alex
getent passwd bob   # shell must be /sbin/nologin
id bob           # must NOT list sysadmins
```

Common mistakes: putting `bob` in `sysadmins`, or making `sysadmins` his
primary group (`-g` instead of `-G`).

---

## Q4 — UID 2500

```bash
useradd -u 2500 contractor
echo Redhat123 | passwd --stdin contractor
id contractor
```

---

## Q5 — Cron

```bash
crontab -u lisa -e
```

Add:

```
30 17 * * * /usr/bin/logger "RHCSA practice"
```

Verify: `crontab -l -u lisa`

Notes: five time fields, then the command. `30 17` = 17:30.
`logger` lives at `/usr/bin/logger`.

---

## Q6 — Collaborative directory

```bash
mkdir -p /shared/sysadmins
chgrp sysadmins /shared/sysadmins
chmod 2770 /shared/sysadmins
ls -ld /shared/sysadmins
```

Expected: `drwxrws--- root sysadmins`.

The leading `2` in `2770` is setgid, which makes new files inherit the
group. `chmod g+s` is equivalent. Note: setgid affects group inheritance;
use `chmod 2770` or `chmod 2770` + verify — do not use `2775`.

---

## Q7 — Chrony

Edit `/etc/chrony.conf`, add (or replace the pool lines with):

```
server classroom.example.com iburst
```

```bash
systemctl enable --now chronyd
chronyc sources -v
timedatectl
```

If a `pool` line remains pointing at an unreachable NTP pool, the client
may still sync from `classroom`, but removing/staying consistent is cleaner.

---

## Q8 — Find and copy

```bash
mkdir -p /root/lisa-files
find / -xdev -type f -user lisa -exec cp -a {} /root/lisa-files/ \; 2>/dev/null
ls -l /root/lisa-files
```

`-xdev` avoids walking network/other filesystems. `cp -a` preserves
timestamps and permissions. Add `-exec cp --parents ...` if you want the
directory structure preserved.

---

## Q9 — Text filtering

```bash
grep -i http /etc/services > /root/http-services
```

Do **not** pipe through `sort` — the task requires the original order.
Verify with `diff <(grep -i http /etc/services) /root/http-services`.

---

## Q10 — Archives

```bash
tar czf /root/etc.tar.gz  /etc
tar cjf /root/etc.tar.bz2 /etc
tar cJf /root/etc.tar.xz  /etc
```

Verify each with `tar tf <file> | head`. Warnings about sockets or files
changing while reading are harmless; a nonzero exit due to "file changed as
we read it" can be avoided with `--ignore-failed-read`.

---

## Q11 — Automount

```bash
dnf install -y autofs
```

Create `/etc/auto.master.d/guests.autofs`:

```
/home/guests  /etc/auto.guests
```

Create `/etc/auto.guests`:

```
remoteuser2  -rw,sync  classroom.example.com:/home/guests/remoteuser2
```

```bash
systemctl enable --now autofs
su - remoteuser2          # triggers the mount
df -h /home/guests/remoteuser2
```

`-rw` makes it writable. Do not create `/home/guests/remoteuser2` by hand —
autofs must create the mount point. On RHEL 9 the drop-in directory
`/etc/auto.master.d/` is preferred over editing `auto.master` directly.

---

## Q12 — Password aging

Edit `/etc/login.defs`:

```
PASS_MAX_DAYS   30
```

Verify by creating a throwaway user:

```bash
useradd agetest
chage -l agetest | grep "Maximum number of days"
userdel -r agetest
```

---

## Q13 — Script

`/root/findbig.sh`:

```bash
#!/bin/bash
mkdir -p /root/bigfiles
find /var -type f -size +10M -exec cp -a {} /root/bigfiles/ \;
```

```bash
chmod +x /root/findbig.sh
/root/findbig.sh
```

`-size +10M` means strictly greater than 10 MB. `chmod +x` is a scored
requirement.

---

## Q14 — sudo

```bash
echo '%ops ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/ops
chmod 440 /etc/sudoers.d/ops
visudo -cf /etc/sudoers.d/ops
```

The `%` prefix means "group". A file in `/etc/sudoers.d` must not contain
a dot in its name and must be mode 0440 (sudo silently ignores otherwise).

---

## Q15 — Rootless image

```bash
loginctl enable-linger devuser

su - devuser
mkdir -p ~/build && cd ~/build
wget http://content.example.com/Containerfile
podman build -t webapp .
podman images
```

`enable-linger` is what allows user services to run at boot without a login.
Build from the directory containing the `Containerfile` (the trailing `.`).

---

## Q16 — Rootless service

As `devuser`:

```bash
mkdir -p /opt/in /opt/out          # as root, then:
chown devuser:devuser /opt/in /opt/out

su - devuser
podman run -d --name webapp \
  -v /opt/in:/opt/incoming:Z \
  -v /opt/out:/opt/outgoing:Z \
  localhost/webapp

mkdir -p ~/.config/systemd/user
cd ~/.config/systemd/user
podman generate systemd --name webapp --files --new

podman stop webapp
podman rm webapp

systemctl --user daemon-reload
systemctl --user enable --now container-webapp
systemctl --user status container-webapp

loginctl enable-linger devuser      # if not already done in Q15
```

Reboot test:

```bash
reboot
# after boot, as devuser:
systemctl --user status container-webapp
```

Notes:

- `:Z` relabels the bind mount for SELinux. Without it the container may
  fail to write.
- `--new` makes the unit create/remove the container itself, so you can
  delete the manually created one.
- On newer podman, `podman generate systemd` is deprecated in favour of
  Quadlet. Both are accepted on RHEL 9; if the generator is unavailable:

```bash
mkdir -p ~/.config/containers/systemd
cat > ~/.config/containers/systemd/container-webapp.container <<'EOF'
[Container]
Image=localhost/webapp
ContainerName=webapp
Volume=/opt/in:/opt/incoming:Z
Volume=/opt/out:/opt/outgoing:Z

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user start container-webapp
```

- Enabling linger is a **root** action; running a user service at boot
  without it fails.

---

## Q17 — Tuned

```bash
dnf install -y tuned
systemctl enable --now tuned
tuned-adm recommend
tuned-adm profile <recommended-profile>
tuned-adm active
```

On a VM the recommendation is usually `virtual-guest`. Any profile matching
`tuned-adm recommend` output scores full marks.

---

## Q18 — httpd on 8080

```bash
dnf install -y httpd

# Listen 8080
sed -i 's/^Listen 80$/Listen 8080/' /etc/httpd/conf/httpd.conf
grep '^Listen' /etc/httpd/conf/httpd.conf

# SELinux (semanage comes from policycoreutils-python-utils)
dnf install -y policycoreutils-python-utils   # only if semanage is missing
semanage port -a -t http_port_t -p tcp 8080
# if it already exists: semanage port -m -t http_port_t -p tcp 8080
semanage port -l | grep http_port_t

# Firewall
firewall-cmd --permanent --add-port=8080/tcp
firewall-cmd --reload

# Service
systemctl enable --now httpd
systemctl status httpd

# Verify
curl http://localhost:8080/
ss -ltnp | grep 8080
```

Do **not** `chcon`/`restorecon` `/var/www/html` — it is already labelled
`httpd_sys_content_t`. The two things that break a non-standard port are
SELinux port labelling and the firewall.

---

## Q19 — Root password reset (serverb)

1. Reboot and interrupt GRUB (press any key during the countdown).
2. Edit the default entry with `e`.
3. On the `linux` line append `rd.break`.
4. `Ctrl+x` to boot.
5. At the switch-root prompt:

```bash
mount -o remount,rw /sysroot
chroot /sysroot
echo newrootpw | passwd --stdin root
touch /.autorelabel
exit
exit
```

The system reboots and relabels SELinux contexts (this takes a while — do
not interrupt it). Forgetting `touch /.autorelabel` leaves root unable to
log in with SELinux enforcing.

---

## Q20 — LVM, 8 MB extents, 40 extents

```bash
fdisk /dev/vdb
# n -> p -> accept defaults or set size -> t -> 8e (Linux LVM) -> w
partprobe /dev/vdb

pvcreate /dev/vdb1
vgcreate -s 8M datavg /dev/vdb1
lvcreate -l 40 -n webvol datavg

mkfs.ext4 /dev/datavg/webvol
mkdir -p /mnt/webvol
```

`/etc/fstab` (prefer UUID):

```bash
blkid /dev/datavg/webvol
echo 'UUID=<uuid> /mnt/webvol ext4 defaults 0 0' >> /etc/fstab
mount -a
df -h /mnt/webvol
```

Size check: 40 extents × 8 MB = **320 MB**. `lvs` should show ~320M.

Gotcha: `vgcreate` without `-s 8M` uses the default 4 MB extents and the
size will be wrong even though the LV has 40 extents.

---

## Q21 — Extend `myvol`

```bash
lvs
lvextend -r -L 200M /dev/vg/myvol
df -h
```

`-r` resizes the filesystem in the same command. If you omit it:

- ext4 → `resize2fs /dev/vg/myvol`
- XFS → `xfs_growfs /mountpoint` (XFS can only grow while mounted)

Check with `lvs` and `df -h`. The grader accepts 190–210 MB.

Note: `-L 200M` sets the **total** size to 200 MB, it does not add 200 MB.
If the task said "add 200 MB" you would use `-L +200M`.

---

## Q22 — Swap

```bash
fdisk /dev/vdb
# n -> p -> size +512M -> t -> 82 (Linux swap) -> w
partprobe /dev/vdb

mkswap /dev/vdb2
echo 'UUID=<uuid> none swap defaults 0 0' >> /etc/fstab
swapon -a
swapon --show
free -h
```

Use the UUID from `blkid`, not the device name, for persistence.
`swapon -a` reads fstab; `swapon -s` is the older equivalent.

---

## Self-grading checklist

Give yourself the full points only if the requirement works **after a
reboot** where the task demands persistence.

| # | Requirement | Pts | OK? |
|---|---|---|---|
| 1 | Static IP, gw, DNS, hostname persistent | 15 | |
| 2 | Both repos enabled on both hosts | 15 | |
| 3 | sysadmins, lisa/alex in it, bob nologin + not in it, passwords | 25 | |
| 4 | contractor UID 2500 | 10 | |
| 5 | lisa cron 17:30 logger | 10 | |
| 6 | /shared/sysadmins 2770 sysadmins | 15 | |
| 7 | chrony → classroom, enabled | 10 | |
| 8 | lisa's files copied | 10 | |
| 9 | http lines, original order | 10 | |
| 10 | 3 archives valid | 10 | |
| 11 | autofs mount works, enabled | 15 | |
| 12 | PASS_MAX_DAYS 30 | 5 | |
| 13 | script works + executable | 10 | |
| 14 | %ops NOPASSWD drop-in, mode 440 | 10 | |
| 15 | linger + webapp image | 15 | |
| 16 | user service survives reboot + volumes | 25 | |
| 17 | recommended tuned profile active | 5 | |
| 18 | httpd :8080, SELinux, firewall, enabled | 15 | |
| 19 | serverb root = newrootpw, boots enforcing | 15 | |
| 20 | datavg 8M extents, webvol 40 extents, ext4, fstab | 25 | |
| 21 | myvol ~200M with grown fs | 10 | |
| 22 | 512M swap active + fstab | 10 | |
| | **Total** | **300** | |

---

## Timing plan for the real exam

The real exam is 3 hours for roughly 20 tasks. A workable split:

- 0:00–0:10 — read every task, note the ones with dependencies
  (repos and networking block almost everything).
- 0:10–0:30 — networking, hostname, repos, chrony. These unblock `dnf`.
- 0:30–1:30 — users, groups, cron, permissions, find/grep/tar, autofs.
- 1:30–2:20 — containers and the systemd user service (the slowest tasks).
- 2:20–2:45 — LVM, swap, httpd/SELinux/firewall, tuned.
- 2:45–3:00 — reboot and re-verify persistence.

If a task is stuck for more than 10 minutes, leave it, finish the rest, and
come back. Partial credit is real — a mounted LV with no fstab entry still
scores.
