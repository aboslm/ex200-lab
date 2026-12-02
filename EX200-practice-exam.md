# RHCSA (EX200) — Full-Length Practice Exam

**Version:** RHEL 9
**Time limit:** 3 hours (180 minutes)
**Total points:** 300
**Passing score:** 210 (70%)
**Format:** Performance-based. No multiple choice. You work on real systems.

> This is an original mock exam written to match the real EX200 format and
> objective list. It is **not** the real exam and contains no real exam items.

---

## Candidate Instructions — READ FIRST

You have two systems. Both are reachable by SSH from your workstation.

| System | FQDN | IP |
|---|---|---|
| servera | servera.lab.example.com | 172.25.250.10 |
| serverb | serverb.lab.example.com | 172.25.250.11 |

General rules:

1. The `root` password on **servera** is `redhat` and is already set.
   The `root` password on **serverb** is **unknown** and must be reset as
   part of this exam.
2. On **servera** you must configure networking yourself. On **serverb**
   networking is already configured — do not change it.
3. Configure NTP/chrony on **servera only**.
4. YUM/DNF repositories must be configured on **both** systems.
5. There is **no internet access**. The only content source is
   `http://content.example.com/rhel9/`.
6. Firewall and SELinux are **enabled and enforcing** on both systems.
   Do not disable them.
7. `vim` is **not installed**. Use `vi` (or install a package only if the
   exam task tells you to).
8. servera has three disks:
   - `/dev/vda` — root filesystem. **Do not touch it.**
   - `/dev/vdb` — use this for LVM and swap.
   - `/dev/vdc` — free disk, use if you need it.
9. All configuration must **survive a reboot** unless a task says otherwise.
10. You may use `man` pages and local documentation.

Write your answers as commands. The grader checks system state, not your notes.

---

## servera — 230 points

### Q1 — Static networking (15 pts)
Configure servera with these persistent settings:

- Hostname: `servera.lab.example.com`
- IPv4 address: `172.25.250.10/24`
- Gateway: `172.25.250.254`
- DNS: `172.25.250.254`
- Method: manual (no DHCP)

The settings must still be active after a reboot.

---

### Q2 — Software repositories (15 pts)
Configure DNF on **both servera and serverb** so that two repositories are
available and enabled:

- BaseOS: `http://content.example.com/rhel9/BaseOS`
- AppStream: `http://content.example.com/rhel9/AppStream`

GPG checking must be disabled. Verify with `dnf repolist`.

---

### Q3 — Users and groups (25 pts)
Create the following:

- Group `sysadmins`
- User `lisa`, secondary group `sysadmins`
- User `alex`, secondary group `sysadmins`
- User `bob`, **no interactive shell**, and **not** a member of `sysadmins`
- Password for `lisa`, `alex`, and `bob` must be `f0rgetme`

---

### Q4 — Specific UID (10 pts)
Create user `contractor` with UID **2500** and password `Redhat123`.

---

### Q5 — Scheduled task (10 pts)
Configure a cron job for user `lisa` that runs **every day at 17:30**
and executes:

```
logger "RHCSA practice"
```

---

### Q6 — Collaborative directory (15 pts)
Create `/shared/sysadmins` with these properties:

- Group owner: `sysadmins`
- Members of `sysadmins` can read, write, and enter it
- All other users have **no** access
- Files created inside automatically inherit the group `sysadmins`

(root always has access — that is expected.)

---

### Q7 — Time synchronization (10 pts)
Configure servera as a chrony client of `classroom.example.com`.
The service must be enabled at boot and currently running.

---

### Q8 — Find and copy (10 pts)
Find every file on servera owned by user `lisa` and copy them into
`/root/lisa-files`. Preserve timestamps and permissions where possible.

---

### Q9 — Text filtering (10 pts)
Copy every line from `/etc/services` that contains the string `http`
(case-insensitive) into `/root/http-services`, **keeping the original order**.

---

### Q10 — Archives (10 pts)
Create three compressed archives of `/etc` in `/root`:

1. `/root/etc.tar.gz` using gzip
2. `/root/etc.tar.bz2` using bzip2
3. `/root/etc.tar.xz` using xz

---

### Q11 — Automount (15 pts)
Configure autofs so that the home directory of the NFS user `remoteuser2`
is mounted on demand.

- Export server: `classroom.example.com`
- Export path: `/home/guests`
- Local mount point: `/home/guests/remoteuser2`
- The mount must be writable by the user
- autofs must start at boot

---

### Q12 — Password aging (5 pts)
Configure the system so that **newly created users** have their password
expire after **30 days**.

---

### Q13 — Shell script (10 pts)
Write an executable script `/root/findbig.sh` that:

- Creates `/root/bigfiles` if it does not exist
- Finds all regular files larger than **10 MB** under `/var`
- Copies them into `/root/bigfiles`

Run the script once so the copies exist.

---

### Q14 — sudo (10 pts)
Give members of the group `ops` full sudo privileges **without** being
prompted for a password. Use a drop-in file, not a direct edit of
`/etc/sudoers`.

---

### Q15 — Rootless container image (15 pts)
As user `devuser`:

- Enable lingering so user services can run without an active login
- Download `http://content.example.com/Containerfile` into a directory
- Build an image named `webapp` from it **without modifying the file**

---

### Q16 — Rootless container as a service (25 pts)
Still as `devuser`, create a systemd **user** service named
`container-webapp` that:

- Runs a container named `webapp` from the `webapp` image
- Starts automatically at boot (no manual login required)
- Mounts host `/opt/in` at container `/opt/incoming`
- Mounts host `/opt/out` at container `/opt/outgoing`
- Survives a reboot

Give `devuser` ownership of `/opt/in` and `/opt/out`.

---

### Q17 — Tuned (5 pts)
Install and enable `tuned`, then set the profile that `tuned` recommends
for this system.

---

### Q18 — Web server on a non-standard port (15 pts)
Install and configure `httpd` so that:

- It serves the existing content in `/var/www/html` — **do not modify those files**
- It listens on TCP port **8080**
- SELinux allows httpd to bind that port
- The firewall allows the port permanently
- The service starts automatically at boot

Verify with `curl http://localhost:8080/`.

---

## serverb — 70 points

### Q19 — Root password recovery (20 pts)
The root password on serverb is unknown. Reset it to `newrootpw`.
SELinux must still be enforcing and the system must boot normally afterward.

---

### Q20 — LVM with custom extent size (30 pts)
Using a partition on `/dev/vdb`:

- Create volume group `datavg` with **8 MB** extents
- Create logical volume `webvol` with **40 extents**
- Format it with **ext4**
- Mount it persistently at `/mnt/webvol`

---

### Q21 — Extend a logical volume (10 pts)
An existing logical volume `myvol` (volume group `vg`) is too small.
Extend it to approximately **200 MB** and grow the filesystem in the same
step. Sizes from 190 MB to 210 MB are accepted.

---

### Q22 — Swap (10 pts)
Add **512 MB** of swap space using a partition on `/dev/vdb`.
It must be active now and enabled at boot.

---

## Scoring

| Section | Points | Your score |
|---|---|---|
| servera (Q1–Q18) | 230 | |
| serverb (Q19–Q22) | 70 | |
| **Total** | **300** | |

Pass mark: **210**. Score one point per requirement met, partial credit
allowed on multi-part tasks. Do not look at the answer key until the timer
ends.

**Start the timer now. Good luck.**
