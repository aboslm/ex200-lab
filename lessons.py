# Teaching content and command checks for the EX200 simulator.
# Plain strings; the builder converts backticks/bold to HTML.

LESSONS = {
"Q1": {
"why": "A server's address must be predictable. DHCP can hand out a different address after a lease expires, and then SSH, DNS and firewall rules silently break. The exam checks the saved connection profile, not just the address in the running kernel.",
"steps": [
"Find the connection name with `nmcli connection show`.",
"Set method, address, gateway and DNS on that profile.",
"Apply it with `nmcli connection up`.",
"Set the persistent hostname with `hostnamectl`.",
],
"commands": [
("nmcli connection show", "Lists profiles and shows which one is active. Use the NAME column, not the device name."),
('nmcli connection modify "<name>" ipv4.method manual ipv4.addresses 172.25.250.10/24 ipv4.gateway 172.25.250.254 ipv4.dns 172.25.250.254', "Writes the values into the profile. The interface does not change yet."),
('nmcli connection up "<name>"', "Applies the profile. If you are connected over SSH to the old address, your session drops; reconnect to the new IP."),
("hostnamectl set-hostname servera.lab.example.com", "Writes /etc/hostname and updates the running hostname. It does not create a DNS record."),
],
"verify": [
"`ip -4 addr show` shows the address on the interface.",
"`ip route` shows `default via 172.25.250.254`.",
"`hostname -f` returns the FQDN.",
"`nmcli -g ipv4.method connection show \"<name>\"` prints `manual`.",
],
"pitfalls": [
"Using `ip addr add` — works now, gone after reboot.",
"Forgetting `ipv4.dns`, so name resolution fails.",
"Editing the wrong connection (for example `lo`).",
"Setting only the short hostname.",
],
"hints": [
"`nmcli connection show` gives you the exact profile name.",
"`nmcli connection show \"<name>\" | grep ipv4` shows what is saved.",
"Persistence means the profile says `manual`, not the live interface.",
],
},
"Q2": {
"why": "Every package install goes through a repository. If a repo is wrong or disabled, `dnf install` fails, and most later tasks depend on installing something.",
"steps": [
"Create `/etc/yum.repos.d/exam.repo`.",
"Add one `[section]` per repo with `baseurl`, `enabled=1`, `gpgcheck=0`.",
"Clear the cache and list the repos.",
],
"commands": [
("vi /etc/yum.repos.d/exam.repo", "The filename must end in `.repo`; DNF ignores other extensions."),
("[baseos]\nname=BaseOS\nbaseurl=http://content.example.com/rhel9/BaseOS\nenabled=1\ngpgcheck=0", "One section per repository. `baseurl` points at the directory that contains `repodata/`."),
("[appstream]\nname=AppStream\nbaseurl=http://content.example.com/rhel9/AppStream\nenabled=1\ngpgcheck=0", "AppStream holds many packages, including httpd and tuned."),
("dnf clean all && dnf repolist", "Drops cached metadata and asks every enabled repo for its package list."),
],
"verify": [
"`dnf repolist` lists `baseos` and `appstream`.",
"`curl -I http://content.example.com/rhel9/BaseOS/repodata/repomd.xml` returns 200.",
],
"pitfalls": [
"`gpgcheck=1` with no imported key — every package fails.",
"A typo or trailing slash in the URL.",
"`enabled=0`.",
"Configuring only BaseOS and forgetting AppStream.",
],
"hints": [
"`dnf repolist --all` also shows disabled repos.",
"`baseurl` is the folder containing `repodata`, not the `repodata` folder itself.",
],
},
"Q3": {
"why": "Groups grant access at scale. A user's secondary group adds access without changing their primary group. A nologin shell blocks interactive login but still allows services.",
"steps": [
"Create the group.",
"Create lisa and alex with `-G` (secondary group).",
"Create bob with `-s /sbin/nologin` and no `-G`.",
"Set all three passwords.",
],
"commands": [
("groupadd sysadmins", "Creates the group; the GID is chosen automatically."),
("useradd -G sysadmins lisa", "`-G` adds a supplementary group. Lisa's primary group stays her own."),
("useradd -G sysadmins alex", "The same for alex."),
("useradd -s /sbin/nologin bob", "No interactive shell, and no `-G`, so bob is not in sysadmins."),
('echo f0rgetme | passwd --stdin lisa', "Sets the password without a prompt. RHEL's passwd supports --stdin."),
],
"verify": [
"`id lisa` and `id alex` include `sysadmins`.",
"`getent passwd bob` ends in `/sbin/nologin`.",
"`id bob` does not list `sysadmins`.",
],
"pitfalls": [
"`-g sysadmins` makes it the primary group — the task asks for secondary.",
"Adding bob to sysadmins.",
"Using `/bin/false` when the task says nologin.",
],
"hints": [
"`id <user>` shows primary and supplementary groups.",
"`getent group sysadmins` lists members, including those using it as primary.",
],
},
"Q4": {
"why": "Some applications expect a fixed UID (shared storage, NFS, audit rules). `useradd -u` sets it; if the UID is already taken, the command fails.",
"steps": [
"Check the UID is free.",
"Create the user with `-u 2500`.",
"Set the password.",
],
"commands": [
("getent passwd 2500", "Prints nothing if the UID is free."),
("useradd -u 2500 contractor", "Creates the user with that exact UID."),
('echo Redhat123 | passwd --stdin contractor', "Sets the password."),
],
"verify": [
"`id contractor` shows `uid=2500`.",
"`getent passwd contractor` shows the home directory and shell.",
],
"pitfalls": [
"UID already in use.",
"Forgetting the password.",
],
"hints": [
"`id -u contractor` prints only the number.",
],
},
"Q5": {
"why": "cron runs commands on a schedule. The five time fields are minute, hour, day-of-month, month, day-of-week, in that order. 17:30 is `30 17`.",
"steps": [
"Edit lisa's crontab as root.",
"Add the line.",
"List it back.",
],
"commands": [
("crontab -u lisa -e", "Edits lisa's crontab without switching users."),
('30 17 * * * /usr/bin/logger "RHCSA practice"', "At 17:30 every day, run logger. Absolute paths matter because cron's PATH is minimal."),
("crontab -l -u lisa", "Shows the installed job."),
],
"verify": [
"`crontab -l -u lisa` shows the line.",
"After 17:30, `journalctl | grep 'RHCSA practice'` shows the message.",
],
"pitfalls": [
"Swapping minute and hour: `17 30` is invalid (hour 30).",
"Using a bare command name that cron cannot find.",
"Editing root's crontab instead of lisa's.",
],
"hints": [
"Five fields, then the command.",
"`30 17` means 30 minutes past 17:00.",
],
},
"Q6": {
"why": "Setgid (the leading `2` in `2770`) makes new files inherit the directory's group. Without it, files get the creator's primary group and other members lose access.",
"steps": [
"Create the directory.",
"Change the group owner.",
"Set mode 2770.",
"Confirm the `s` in the group execute position.",
],
"commands": [
("mkdir -p /shared/sysadmins", "Creates the path."),
("chgrp sysadmins /shared/sysadmins", "Sets the group owner."),
("chmod 2770 /shared/sysadmins", "`2` is setgid; `770` is rwx for owner and group, nothing for others."),
],
"verify": [
"`ls -ld /shared/sysadmins` shows `drwxrws---` and group `sysadmins`.",
"Create a file as a member and run `ls -l`; its group is `sysadmins`.",
],
"pitfalls": [
"`2775` leaves other users with read and execute.",
"Forgetting setgid, so new files get the wrong group.",
"Changing the owner instead of the group.",
],
"hints": [
"The leading `2` is the setgid bit.",
"`stat -c '%a %G' /shared/sysadmins` gives mode and group in one line.",
],
},
"Q7": {
"why": "Time drift breaks Kerberos, TLS, logs and clusters. chrony keeps the clock in sync; `iburst` sends a burst at startup so the first sync is fast.",
"steps": [
"Add the server to `/etc/chrony.conf`.",
"Enable and start chronyd.",
"Check the sources.",
],
"commands": [
("vi /etc/chrony.conf", "Add or replace the server/pool lines."),
("server classroom.example.com iburst", "Uses classroom as the time source; `iburst` speeds up the initial sync."),
("systemctl enable --now chronyd", "Starts it now and at every boot."),
("chronyc sources -v", "`^*` marks the selected source."),
],
"verify": [
"`chronyc tracking` shows a reference and a small offset.",
"`timedatectl` reports that the clock is synchronized.",
],
"pitfalls": [
"Leaving a pool line pointing at an unreachable server.",
"Forgetting `enable`, so it does not survive reboot.",
],
"hints": [
"`chronyc sources` lists configured sources; `^*` is the active one.",
],
},
"Q8": {
"why": "`find` can select by owner and act on each result. `-exec ... \\;` runs the command once per file; `cp -a` preserves timestamps and permissions.",
"steps": [
"Create the destination.",
"Find files owned by lisa.",
"Copy each one.",
],
"commands": [
("mkdir -p /root/lisa-files", "Destination directory."),
("find / -xdev -type f -user lisa -exec cp -a {} /root/lisa-files/ \\;", "`-xdev` stays on the root filesystem; `-user lisa` filters; `-exec` copies. `{}` is the current file."),
],
"verify": [
"`ls -l /root/lisa-files` is non-empty.",
"`find /root/lisa-files -type f | wc -l` shows how many were copied.",
],
"pitfalls": [
"Forgetting `\\;` (the shell eats an unescaped semicolon).",
"Using `-name` instead of `-user`.",
"Trying to copy directories without `-r`.",
],
"hints": [
"First run `find / -user lisa -type f` without `-exec` to see the matches.",
"`-exec cmd {} \\;` — the escaped semicolon terminates the command.",
],
},
"Q9": {
"why": "`grep` preserves input order; `sort` does not. The task asks for the original order, so do not sort.",
"steps": [
"Run grep with `-i`.",
"Redirect the output to the file.",
],
"commands": [
("grep -i http /etc/services > /root/http-services", "Case-insensitive match; `>` writes the lines in the same order they appear."),
],
"verify": [
"`wc -l /root/http-services`.",
"`diff <(grep -i http /etc/services) /root/http-services` prints nothing.",
],
"pitfalls": [
"Piping through `sort`, which changes the order.",
"Using `>>` and duplicating lines on a second run.",
],
"hints": [
"`-i` is case-insensitive.",
"Use `diff` with process substitution to compare.",
],
},
"Q10": {
"why": "tar bundles files; the flag letter chooses the compressor: `z`=gzip, `j`=bzip2, `J`=xz. The archive name and the compressor must match.",
"steps": [
"Run tar three times with the right flags.",
"List each archive.",
],
"commands": [
("tar czf /root/etc.tar.gz /etc", "`c` create, `z` gzip, `f` file."),
("tar cjf /root/etc.tar.bz2 /etc", "`j` bzip2."),
("tar cJf /root/etc.tar.xz /etc", "`J` xz (capital J)."),
],
"verify": [
"`tar tf /root/etc.tar.gz | head` lists contents without extracting.",
"`file /root/etc.tar.gz` reports gzip.",
],
"pitfalls": [
"Using `z` for bzip2 or xz.",
"Lowercase `j` versus uppercase `J`.",
"Putting the filename before the flags.",
],
"hints": [
"gzip to `z`, bzip2 to `j`, xz to `J`.",
"`tar tf` tests an archive safely.",
],
},
"Q11": {
"why": "autofs mounts on demand and unmounts when idle. The master file maps a mount point to a map file; the map file maps a key to an NFS source.",
"steps": [
"Install autofs.",
"Add a master entry.",
"Create the map entry.",
"Enable autofs.",
],
"commands": [
("dnf install -y autofs", "Installs the daemon and the systemd unit."),
("/home/guests /etc/auto.guests", "In `/etc/auto.master.d/guests.autofs`: mount everything under `/home/guests` using that map."),
("remoteuser2 -rw,sync classroom.example.com:/home/guests/remoteuser2", "The map: key `remoteuser2`, options, then the NFS export."),
("systemctl enable --now autofs", "Starts it and keeps it across reboot."),
],
"verify": [
"`ls /home/guests/remoteuser2` triggers the mount.",
"`findmnt /home/guests/remoteuser2` shows the NFS source.",
"`systemctl status autofs` is active.",
],
"pitfalls": [
"Creating the mount point by hand; autofs wants to create it.",
"Wrong master syntax: mount point and map file on one line.",
"Forgetting `-rw` when the task says writable.",
],
"hints": [
"`/etc/auto.master.d/*.autofs` is included by `auto.master`.",
"The map key is the directory name under the mount point.",
],
},
"Q12": {
"why": "`/etc/login.defs` supplies defaults for new accounts. Changing `PASS_MAX_DAYS` affects users created afterwards, not existing ones.",
"steps": [
"Edit the value.",
"Create a test user.",
"Check the effective values with `chage`.",
],
"commands": [
("vi /etc/login.defs", "Find `PASS_MAX_DAYS`."),
("PASS_MAX_DAYS 30", "New passwords expire after 30 days."),
("useradd agetest && chage -l agetest | grep Maximum", "Verifies the default; then `userdel -r agetest`."),
],
"verify": [
"`grep PASS_MAX_DAYS /etc/login.defs` shows 30.",
"`chage -l agetest` shows `Maximum number of days : 30`.",
],
"pitfalls": [
"Using `chage` on one user instead of the default.",
"Editing `PASS_WARN_AGE` by mistake.",
],
"hints": [
"`grep PASS_MAX_DAYS /etc/login.defs`.",
"`chage -l <user>` shows the effective values.",
],
},
"Q13": {
"why": "A script turns a repeated task into one command. `find -size +10M` selects files larger than 10 MB; `cp -a` preserves them.",
"steps": [
"Write the script.",
"Make it executable.",
"Run it.",
],
"commands": [
("vi /root/findbig.sh", "Create the file."),
("#!/bin/bash\nmkdir -p /root/bigfiles\nfind /var -type f -size +10M -exec cp -a {} /root/bigfiles/ \\;", "The shebang picks bash; the rest creates the target and copies matches."),
("chmod +x /root/findbig.sh && /root/findbig.sh", "The executable bit is part of the task."),
],
"verify": [
"`ls -l /root/findbig.sh` shows `x`.",
"`ls /root/bigfiles` is non-empty.",
],
"pitfalls": [
"Forgetting `chmod +x`.",
"`-size 10M` means exactly 10 MB; `+10M` means larger.",
"No shebang.",
],
"hints": [
"`-size +10M` is strictly greater than 10 MB.",
"`bash -n script.sh` checks syntax without running it.",
],
},
"Q14": {
"why": "sudoers rules grant privilege per group. A drop-in file keeps the main file clean and is the supported way to add local rules.",
"steps": [
"Create `/etc/sudoers.d/ops`.",
"Add the rule.",
"Validate the syntax.",
],
"commands": [
("echo '%ops ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/ops", "`%` means group; `NOPASSWD` skips the password prompt."),
("chmod 440 /etc/sudoers.d/ops", "sudo ignores files that are writable by group or others."),
("visudo -cf /etc/sudoers.d/ops", "Checks the syntax without editing."),
],
"verify": [
"`sudo -l -U <user-in-ops>` shows the rule.",
"`visudo -c` reports no errors.",
],
"pitfalls": [
"Editing `/etc/sudoers` directly and breaking sudo.",
"File mode not 440.",
"Using a filename with a dot; sudo ignores those.",
],
"hints": [
"Drop-ins live in `/etc/sudoers.d/`.",
"`visudo -cf` validates a file.",
],
},
"Q15": {
"why": "Rootless podman stores images per user. `loginctl enable-linger` starts the user's systemd session at boot so containers can run without a login.",
"steps": [
"Confirm devuser exists.",
"Enable linger as root.",
"Switch to devuser, download and build.",
],
"commands": [
("loginctl enable-linger devuser", "Makes user services start at boot; required for Q16."),
("su - devuser", "Switch to the user so the image lands in their storage."),
("wget http://content.example.com/Containerfile", "Fetch the build recipe."),
("podman build -t webapp .", "The `.` is the build context: the directory containing the Containerfile."),
],
"verify": [
"`podman images` shows `localhost/webapp`.",
"`loginctl show-user devuser -p Linger` prints `Linger=yes`.",
],
"pitfalls": [
"Building as root; the image goes to root's storage, not devuser's.",
"Forgetting linger.",
"Running `podman build` from the wrong directory.",
],
"hints": [
"`loginctl show-user <user> -p Linger`.",
"`podman images` is per-user.",
],
},
"Q16": {
"why": "A user service ties a container to systemd, so it starts at boot and restarts on failure. Lingering is what makes boot-time start possible for a user service.",
"steps": [
"Create host directories and give them to devuser.",
"Run the container with the two volumes.",
"Generate a systemd unit.",
"Remove the manual container.",
"Enable the unit.",
],
"commands": [
("podman run -d --name webapp -v /opt/in:/opt/incoming:Z -v /opt/out:/opt/outgoing:Z localhost/webapp", "`-d` detached; `:Z` relabels for SELinux."),
("mkdir -p ~/.config/systemd/user && cd ~/.config/systemd/user", "Where user units live."),
("podman generate systemd --name webapp --files --new", "Writes `container-webapp.service`; `--new` makes the unit create and remove the container."),
("podman rm -f webapp", "Remove the manual container so the unit owns it."),
("systemctl --user daemon-reload && systemctl --user enable --now container-webapp", "Loads and enables the unit."),
],
"verify": [
"`systemctl --user status container-webapp` is active.",
"Reboot, then check the same command as devuser.",
"Place a file in `/opt/in`; it appears processed in `/opt/out`.",
],
"pitfalls": [
"No linger, so the unit does not start at boot.",
"Forgetting `:Z`, so SELinux blocks writes.",
"Leaving the manual container running, causing a name conflict.",
],
"hints": [
"`podman generate systemd --new` is the classic path; Quadlet is the newer one.",
"`systemctl --user` talks to the user's systemd instance.",
],
},
"Q17": {
"why": "tuned applies a set of kernel and I/O settings for a workload. The recommended profile is the safe starting point.",
"steps": [
"Install tuned.",
"Enable it.",
"Ask for the recommendation and apply it.",
],
"commands": [
("dnf install -y tuned", "Installs the daemon."),
("systemctl enable --now tuned", "Starts it now and at boot."),
("tuned-adm recommend", "Prints the profile for this machine, often `virtual-guest`."),
("tuned-adm profile <name>", "Applies the profile."),
],
"verify": [
"`tuned-adm active` shows the current profile.",
],
"pitfalls": [
"Installing but not enabling.",
"Typing a profile name that does not exist.",
],
"hints": [
"`tuned-adm list` shows every available profile.",
],
},
"Q18": {
"why": "A non-standard port needs three things: the daemon config, an SELinux port label, and a firewall rule. Miss one and the service is unreachable.",
"steps": [
"Install httpd.",
"Change `Listen` to 8080.",
"Allow the port in SELinux.",
"Open the firewall permanently.",
"Enable and start the service.",
],
"commands": [
("dnf install -y httpd", "Installs Apache."),
("sed -i 's/^Listen 80$/Listen 8080/' /etc/httpd/conf/httpd.conf", "Changes the listening port."),
("semanage port -a -t http_port_t -p tcp 8080", "Labels 8080 as an HTTP port. Use `-m` if it already exists. Needs `policycoreutils-python-utils`."),
("firewall-cmd --permanent --add-port=8080/tcp && firewall-cmd --reload", "Opens the port persistently."),
("systemctl enable --now httpd", "Starts it and keeps it across reboot."),
],
"verify": [
"`curl http://localhost:8080/` returns the page.",
"`ss -ltnp | grep 8080` shows httpd listening.",
"`semanage port -l | grep http_port_t` includes 8080.",
],
"pitfalls": [
"Opening the firewall but not SELinux, or the reverse.",
"Using `--permanent` without `--reload`.",
"Editing `/var/www/html`; not needed and forbidden.",
],
"hints": [
"`semanage port -l | grep 8080` shows the label.",
"`firewall-cmd --list-ports` shows the open ports.",
],
},
"Q19": {
"why": "The root password lives in `/etc/shadow`, but you cannot edit it without booting. `rd.break` stops before the real root is mounted, so you can remount it read-write and change the hash.",
"steps": [
"Boot, interrupt GRUB, edit the kernel line, append `rd.break`.",
"Remount `/sysroot` read-write.",
"chroot in and set the password.",
"Touch `/.autorelabel`.",
],
"commands": [
("rd.break", "Kernel argument: break in the initramfs before switch-root."),
("mount -o remount,rw /sysroot", "The real root is read-only at this point."),
("chroot /sysroot", "Enter the real system."),
("echo newrootpw | passwd --stdin root", "Sets the new password."),
("touch /.autorelabel", "SELinux relabels on the next boot; without it root may be denied."),
],
"verify": [
"SSH as root with the new password.",
"`getenforce` returns `Enforcing`.",
],
"pitfalls": [
"Forgetting `/.autorelabel`.",
"Editing `/etc/shadow` by hand and mistyping the hash.",
"Not remounting read-write.",
],
"hints": [
"`rd.break` is the key kernel argument.",
"`/.autorelabel` is mandatory with SELinux.",
],
},
"Q20": {
"why": "LVM pools space and lets you resize. The extent size is fixed at `vgcreate` time; 40 extents times 8 MB is 320 MB.",
"steps": [
"Partition `/dev/vdb` as Linux LVM.",
"Create the PV, the VG with 8 MB extents, and the LV with 40 extents.",
"Format ext4, add fstab, mount.",
],
"commands": [
("fdisk /dev/vdb", "`n` new partition, `t` type `8e` (Linux LVM), `w` write."),
("pvcreate /dev/vdb1", "Initializes the partition as an LVM physical volume."),
("vgcreate -s 8M datavg /dev/vdb1", "`-s` sets the extent size for the whole volume group."),
("lvcreate -l 40 -n webvol datavg", "`-l` counts extents; `-L` would be a size."),
("mkfs.ext4 /dev/datavg/webvol", "Creates the filesystem."),
("echo 'UUID=... /mnt/webvol ext4 defaults 0 0' >> /etc/fstab && mount -a", "Persistent mount; get the UUID with `blkid`."),
],
"verify": [
"`vgs` shows 8.00m extents.",
"`lvs` shows about 320M.",
"`findmnt /mnt/webvol` shows it mounted.",
],
"pitfalls": [
"Forgetting `-s 8M`; the default 4 MB extents give the wrong size.",
"Using `-L 40` (40 bytes) instead of `-l 40`.",
"Wrong partition type.",
],
"hints": [
"`vgs -o vg_extent_size` shows the extent size directly.",
],
},
"Q21": {
"why": "`lvextend` grows the logical volume; the filesystem must grow too. `-r` does both in one step. `-L 200M` sets the total size, not the increment.",
"steps": [
"Check the current size.",
"Extend and resize in one command.",
"Verify the LV and the filesystem.",
],
"commands": [
("lvs vg/myvol", "Shows the current size and filesystem type."),
("lvextend -r -L 200M /dev/vg/myvol", "`-r` calls resize2fs or xfs_growfs automatically."),
("lvs vg/myvol", "Shows the new size."),
],
"verify": [
"`df -h` if mounted, or `dumpe2fs -h /dev/vg/myvol | grep 'Block count'`.",
"The size is between 190 and 210 MB.",
],
"pitfalls": [
"Forgetting the filesystem resize.",
"`-L +200M` adds 200 MB instead of setting 200 MB.",
"XFS can only grow while mounted; `-r` handles it.",
],
"hints": [
"`lvextend -r` is the one-step answer.",
"`lvs --units m` makes the size readable.",
],
},
"Q22": {
"why": "Swap is disk used as slow RAM. The partition type and `mkswap` matter; an fstab entry makes it survive reboot.",
"steps": [
"Partition `/dev/vdb` as Linux swap.",
"Write the swap signature.",
"Add fstab and activate.",
],
"commands": [
("fdisk /dev/vdb", "`n`, size `+512M`, `t` type `82` (Linux swap), `w`."),
("mkswap /dev/vdb2", "Writes the swap signature."),
("echo 'UUID=... none swap defaults 0 0' >> /etc/fstab", "Persistent; use the UUID from `blkid`."),
("swapon -a", "Activates everything listed in fstab."),
],
"verify": [
"`swapon --show` lists the device.",
"`free -h` shows about 512 MB of swap.",
],
"pitfalls": [
"Forgetting `mkswap`.",
"Wrong partition type.",
"Using the device name in fstab instead of the UUID.",
],
"hints": [
"`swapon --show` lists active swap.",
"`free -h` shows the total.",
],
},
}

# Regex checks: [pattern, label]. "bad" entries warn about common mistakes.
CHECKS = {
"Q1": {"must": [
(r"hostnamectl|set-hostname", "set the persistent hostname"),
(r"172\.25\.250\.10", "set the address 172.25.250.10/24"),
(r"172\.25\.250\.254", "set the gateway and/or DNS to .254"),
(r"nmcli|nmtui", "use nmcli or nmtui"),
(r"manual", "set the method to manual"),
], "bad": [
(r"ipv4\.method\s+dhcp", "the profile is still DHCP"),
(r"ip\s+addr\s+add", "`ip addr add` is not persistent"),
]},
"Q2": {"must": [
(r"yum\.repos\.d|\.repo", "create a .repo file"),
(r"[Bb]ase[Oo][Ss]|baseos", "BaseOS repo"),
(r"[Aa]pp[Ss]tream|appstream", "AppStream repo"),
(r"baseurl", "set baseurl"),
(r"enabled\s*=\s*1|enabled=1", "enable the repos"),
(r"gpgcheck\s*=\s*0|gpgcheck=0", "disable gpgcheck"),
], "bad": [
(r"gpgcheck\s*=\s*1", "gpgcheck=1 will fail without an imported key"),
]},
"Q3": {"must": [
(r"groupadd\s+sysadmins", "create the sysadmins group"),
(r"lisa", "create lisa"),
(r"alex", "create alex"),
(r"bob", "create bob"),
(r"nologin", "give bob a nologin shell"),
(r"passwd", "set the passwords"),
], "bad": [
(r"useradd[^\n]*-G\s+sysadmins[^\n]*bob", "bob must not be in sysadmins"),
(r"useradd[^\n]*-g\s+sysadmins", "-g makes sysadmins the primary group; the task asks for secondary"),
]},
"Q4": {"must": [
(r"useradd[^\n]*-u\s+2500", "create the user with UID 2500"),
(r"contractor", "create contractor"),
(r"passwd", "set the password"),
], "bad": []},
"Q5": {"must": [
(r"30\s+17", "schedule 17:30 (30 17)"),
(r"logger", "run logger"),
(r"lisa|crontab\s+-u\s+lisa", "install it for lisa"),
], "bad": [
(r"^\s*17\s+30", "17 30 is the wrong order (hour 30 is invalid)"),
]},
"Q6": {"must": [
(r"mkdir[^\n]*shared/sysadmins", "create /shared/sysadmins"),
(r"chgrp\s+sysadmins|chown[^\n]*:sysadmins", "set the group owner to sysadmins"),
(r"2770|g\+s", "set setgid and mode 2770"),
], "bad": [
(r"2775|2777|777", "the mode gives other users access"),
]},
"Q7": {"must": [
(r"classroom\.example\.com", "use classroom.example.com"),
(r"iburst", "add iburst"),
(r"chronyd", "configure chronyd"),
(r"enable", "enable the service at boot"),
], "bad": []},
"Q8": {"must": [
(r"find", "use find"),
(r"-user\s+lisa", "filter by owner lisa"),
(r"cp", "copy the files"),
(r"/root/lisa-files", "copy into /root/lisa-files"),
], "bad": [
(r"-name\s+lisa", "`-name` matches filenames, not owners"),
]},
"Q9": {"must": [
(r"grep", "use grep"),
(r"-i|\[Hh\]ttp", "match case-insensitively"),
(r"/root/http-services", "write to /root/http-services"),
(r">", "redirect into the file"),
], "bad": [
(r"sort", "sort changes the original order"),
]},
"Q10": {"must": [
(r"etc\.tar\.gz", "create etc.tar.gz"),
(r"etc\.tar\.bz2", "create etc.tar.bz2"),
(r"etc\.tar\.xz", "create etc.tar.xz"),
(r"tar", "use tar"),
], "bad": []},
"Q11": {"must": [
(r"autofs", "install/configure autofs"),
(r"/home/guests", "use /home/guests as the mount point"),
(r"remoteuser2", "map remoteuser2"),
(r"classroom\.example\.com", "use the classroom NFS server"),
(r"auto\.master|auto\.master\.d", "add the master entry"),
(r"-rw", "make the mount writable"),
], "bad": [
(r"mkdir[^\n]*/home/guests/remoteuser2", "do not create the mount point by hand"),
]},
"Q12": {"must": [
(r"PASS_MAX_DAYS", "set PASS_MAX_DAYS"),
(r"30", "set it to 30"),
], "bad": []},
"Q13": {"must": [
(r"find", "use find"),
(r"-size\s+\+10M", "match files larger than 10M"),
(r"cp", "copy the files"),
(r"/root/bigfiles", "copy into /root/bigfiles"),
(r"chmod\s+\+x|chmod\s+7", "make the script executable"),
], "bad": [
(r"-size\s+10M", "`-size 10M` means exactly 10 MB; use +10M"),
]},
"Q14": {"must": [
(r"%ops", "grant the ops group"),
(r"NOPASSWD", "allow passwordless sudo"),
(r"ALL", "grant full commands"),
(r"sudoers\.d", "use a drop-in file"),
], "bad": []},
"Q15": {"must": [
(r"enable-linger", "enable lingering for devuser"),
(r"podman\s+build", "build with podman"),
(r"webapp", "name the image webapp"),
(r"Containerfile", "use the provided Containerfile"),
], "bad": []},
"Q16": {"must": [
(r"container-webapp", "name the unit container-webapp"),
(r"systemctl\s+--user", "use a systemd user unit"),
(r"enable", "enable it"),
(r"/opt/in:/opt/incoming", "mount /opt/in at /opt/incoming"),
(r"/opt/out:/opt/outgoing", "mount /opt/out at /opt/outgoing"),
(r"generate\s+systemd|\.container", "generate a unit or write a Quadlet"),
], "bad": [
(r"systemctl\s+enable\s+container-webapp", "use `systemctl --user` for a user unit"),
]},
"Q17": {"must": [
(r"tuned", "install tuned"),
(r"tuned-adm\s+profile", "apply a profile"),
(r"recommend|virtual-guest|throughput|balanced", "use the recommended profile"),
(r"enable", "enable at boot"),
], "bad": []},
"Q18": {"must": [
(r"httpd", "install/configure httpd"),
(r"8080", "use port 8080"),
(r"semanage", "label the port in SELinux"),
(r"firewall-cmd", "open the firewall"),
(r"--permanent", "make the firewall rule permanent"),
(r"enable", "enable httpd at boot"),
], "bad": [
(r"setenforce\s+0", "do not disable SELinux"),
(r"systemctl\s+disable\s+firewalld", "do not disable the firewall"),
]},
"Q19": {"must": [
(r"rd\.break", "append rd.break"),
(r"remount,rw\s+/sysroot|remount\s+rw\s+/sysroot", "remount /sysroot read-write"),
(r"chroot\s+/sysroot", "chroot into /sysroot"),
(r"passwd", "set the root password"),
(r"\.autorelabel", "touch /.autorelabel"),
], "bad": [
(r"setenforce\s+0", "do not disable SELinux"),
]},
"Q20": {"must": [
(r"vgcreate[^\n]*-s\s+8M", "create the VG with 8M extents"),
(r"lvcreate[^\n]*-l\s+40", "create the LV with 40 extents"),
(r"mkfs\.ext4", "format ext4"),
(r"/mnt/webvol", "mount at /mnt/webvol"),
(r"fstab", "add the persistent mount"),
(r"datavg", "use the VG datavg"),
(r"webvol", "use the LV webvol"),
], "bad": [
(r"lvcreate[^\n]*-L\s+40", "`-L 40` is 40 bytes; use `-l 40`"),
]},
"Q21": {"must": [
(r"lvextend", "use lvextend"),
(r"200M", "set the size to 200M"),
(r"resize2fs|xfs_growfs|-r", "grow the filesystem"),
(r"myvol", "target myvol"),
], "bad": [
(r"\+200M", "`+200M` adds 200M instead of setting 200M"),
]},
"Q22": {"must": [
(r"mkswap", "write the swap signature"),
(r"swapon", "activate the swap"),
(r"512", "use 512M"),
(r"fstab", "add the persistent entry"),
(r"swap", "configure swap"),
], "bad": []},
}

# --- What to memorize vs what to understand -------------------------------
# Memorize = exact syntax, paths, flags, numbers you must recall from memory.
# Understand = the model/why, so you can debug when the exact command fails.

MEM = {
"Q1": [
r"`nmcli connection show` to get the profile name.",
r"`nmcli connection modify \"<name>\" ipv4.method manual ipv4.addresses A/24 ipv4.gateway G ipv4.dns D`",
r"`nmcli connection up \"<name>\"`",
r"`hostnamectl set-hostname servera.lab.example.com`",
r"Files: `/etc/hostname`, `/etc/NetworkManager/system-connections/`",
],
"Q2": [
r"Directory: `/etc/yum.repos.d/` and a file ending in `.repo`.",
r"Keys: `[section]`, `name=`, `baseurl=`, `enabled=1`, `gpgcheck=0`.",
r"`dnf clean all` then `dnf repolist`.",
],
"Q3": [
r"`groupadd sysadmins`",
r"`useradd -G sysadmins lisa` — `-G` is secondary.",
r"`useradd -s /sbin/nologin bob`",
r"`passwd --stdin` (or `passwd`).",
r"Verify with `id`, `getent passwd`, `getent group`.",
],
"Q4": [
r"`useradd -u 2500 contractor`",
r"Check with `id contractor` or `getent passwd contractor`.",
],
"Q5": [
r"`crontab -u lisa -e`",
r"`30 17 * * * /usr/bin/logger \"RHCSA practice\"`",
r"`crontab -l -u lisa`",
],
"Q6": [
r"`mkdir -p /shared/sysadmins`",
r"`chgrp sysadmins /shared/sysadmins`",
r"`chmod 2770 /shared/sysadmins`",
r"Verify: `ls -ld`, `stat -c '%a %G'`.",
],
"Q7": [
r"`/etc/chrony.conf`: `server <host> iburst` (or `pool`).",
r"`systemctl enable --now chronyd`",
r"`chronyc sources -v`, `chronyc tracking`, `timedatectl`.",
],
"Q8": [
r"`find / -xdev -type f -user lisa -exec cp -a {} /root/lisa-files/ \\;`",
r"`mkdir -p /root/lisa-files`",
],
"Q9": [
r"`grep -i http /etc/services > /root/http-services`",
r"Compare: `diff <(grep -i http /etc/services) /root/http-services`.",
],
"Q10": [
r"`tar czf /root/etc.tar.gz /etc` — gzip.",
r"`tar cjf /root/etc.tar.bz2 /etc` — bzip2.",
r"`tar cJf /root/etc.tar.xz /etc` — xz (capital J).",
r"List with `tar tf`.",
],
"Q11": [
r"`/etc/auto.master.d/<name>.autofs`: `/home/guests /etc/auto.guests`.",
r"`/etc/auto.guests`: `remoteuser2 -rw,sync classroom.example.com:/home/guests/remoteuser2`.",
r"`systemctl enable --now autofs`.",
r"Verify: `findmnt /home/guests/remoteuser2`.",
],
"Q12": [
r"`/etc/login.defs`: `PASS_MAX_DAYS 30`.",
r"Verify with `chage -l <user>`.",
],
"Q13": [
r"`#!/bin/bash`",
r"`find /var -type f -size +10M -exec cp -a {} /root/bigfiles/ \\;`",
r"`chmod +x /root/findbig.sh`",
],
"Q14": [
r"`/etc/sudoers.d/<name>` — no dot in the filename.",
r"`%ops ALL=(ALL) NOPASSWD: ALL`",
r"`chmod 440 /etc/sudoers.d/<name>`",
r"`visudo -cf /etc/sudoers.d/<name>`",
],
"Q15": [
r"`loginctl enable-linger devuser`",
r"`podman build -t webapp .`",
r"`podman images`",
],
"Q16": [
r"`podman run -d --name webapp -v /opt/in:/opt/incoming:Z -v /opt/out:/opt/outgoing:Z localhost/webapp`",
r"`~/.config/systemd/user/`",
r"`podman generate systemd --name webapp --files --new`",
r"`systemctl --user daemon-reload`",
r"`systemctl --user enable --now container-webapp`",
],
"Q17": [
r"`dnf install tuned`",
r"`systemctl enable --now tuned`",
r"`tuned-adm recommend`",
r"`tuned-adm profile <name>`",
r"`tuned-adm active`",
],
"Q18": [
r"`/etc/httpd/conf/httpd.conf`: `Listen 8080`.",
r"`semanage port -a -t http_port_t -p tcp 8080`",
r"`firewall-cmd --permanent --add-port=8080/tcp`",
r"`firewall-cmd --reload`",
r"`systemctl enable --now httpd`",
],
"Q19": [
r"`rd.break`",
r"`mount -o remount,rw /sysroot`",
r"`chroot /sysroot`",
r"`passwd root`",
r"`touch /.autorelabel`",
],
"Q20": [
r"`fdisk /dev/vdb`: `n`, `t`, `8e`, `w`.",
r"`pvcreate /dev/vdb1`",
r"`vgcreate -s 8M datavg /dev/vdb1`",
r"`lvcreate -l 40 -n webvol datavg`",
r"`mkfs.ext4 /dev/datavg/webvol`",
r"fstab: `UUID=... /mnt/webvol ext4 defaults 0 0`; `mount -a`.",
],
"Q21": [
r"`lvextend -r -L 200M /dev/vg/myvol`",
r"`lvs`, `df -h`.",
r"ext4: `resize2fs`; XFS: `xfs_growfs`.",
],
"Q22": [
r"`fdisk /dev/vdb`: `n`, `+512M`, `t`, `82`, `w`.",
r"`mkswap /dev/vdb2`",
r"`swapon -a`",
r"fstab: `UUID=... none swap defaults 0 0`.",
r"`swapon --show`, `free -h`.",
],
}

UND = {
"Q1": [
r"The saved connection profile is the persistent config; the live interface is separate.",
r"`ip addr add` works now but disappears on reboot.",
r"Manual method requires address, gateway and DNS together.",
r"`hostnamectl` writes `/etc/hostname`; it does not create DNS records.",
r"Verify persistence on the profile, not just the running address.",
],
"Q2": [
r"`baseurl` must point at the directory that contains `repodata/`, not at `repodata`.",
r"DNF caches metadata; `clean all` forces a refresh.",
r"`gpgcheck=1` needs the repo's key imported first.",
r"BaseOS and AppStream are separate repos; many packages live in AppStream.",
r"A URL typo shows up as a 404 on `repomd.xml`.",
],
"Q3": [
r"`-G` adds a supplementary group; `-g` changes the primary group.",
r"`nologin` blocks interactive login but the account can still own files and run services.",
r"Most users get a private group with the same name (UPG).",
r"Membership lives in `/etc/group`; `id` shows effective groups.",
r"Existing sessions need a re-login to pick up new groups.",
],
"Q4": [
r"UIDs are the kernel's identity; usernames are for humans.",
r"Fixed UIDs matter for NFS, shared storage and audit rules.",
r"If the UID is taken, `useradd` fails — check first.",
],
"Q5": [
r"Fields: minute, hour, day-of-month, month, day-of-week.",
r"`30 17` means 17:30; swapping them is invalid.",
r"cron's PATH is minimal; use absolute paths.",
r"User crontabs live in `/var/spool/cron/`.",
r"Output goes to logs/mail, not to your terminal.",
],
"Q6": [
r"setgid (`2`) makes new files inherit the directory's group.",
r"`770` gives owner and group rwx; others nothing.",
r"The `s` in `drwxrws---` is the setgid bit.",
r"Without setgid, new files get the creator's primary group.",
r"root bypasses permissions; that is expected.",
],
"Q7": [
r"NTP corrects the clock gradually; `iburst` speeds the first exchange.",
r"`^*` is the selected source; `^+` is a candidate.",
r"Time matters for Kerberos, TLS, logs and clusters.",
r"`enable` = boot persistence; `--now` = start immediately.",
],
"Q8": [
r"`-exec ... \\;` runs once per file; `+` batches arguments.",
r"`{}` is the current path; the escaped `;` ends the command.",
r"`-xdev` stays on one filesystem.",
r"`-user` matches the owner; `-name` matches the filename.",
r"`cp -a` preserves timestamps and permissions.",
],
"Q9": [
r"grep preserves input order; `sort` changes it.",
r"`>` truncates the file; `>>` appends.",
r"`-i` means case-insensitive.",
r"`<(command)` is process substitution — compare without a temp file.",
],
"Q10": [
r"`c` create, `t` list, `x` extract.",
r"`z` gzip, `j` bzip2, `J` xz.",
r"The extension is a convention, not enforcement; match the compressor.",
r"`tar tf` tests an archive without extracting it.",
],
"Q11": [
r"autofs mounts on access and unmounts when idle.",
r"The master file maps a mount point to a map file; the map maps a key to a source.",
r"Do not create the mount point by hand; autofs does.",
r"`-rw` is an NFS mount option.",
r"The first access to the path triggers the mount.",
],
"Q12": [
r"`login.defs` sets defaults for new users only.",
r"`chage` changes aging for one existing user.",
r"`/etc/shadow` stores the hash and aging fields.",
r"Prove it by creating a test user and checking `chage -l`.",
],
"Q13": [
r"`+10M` means larger than 10 MB; `10M` means exactly 10 MB.",
r"The executable bit is required to run the script directly.",
r"`bash -n` checks syntax without running.",
r"Quote paths in loops; spaces break unquoted variables.",
],
"Q14": [
r"`%` means group; no `%` means user.",
r"`NOPASSWD` skips the password prompt.",
r"sudo ignores drop-ins with a dot in the name or bad mode.",
r"A syntax error in sudoers can lock you out; always validate.",
],
"Q15": [
r"Rootless podman stores images per user.",
r"Linger starts the user's systemd session at boot.",
r"The build context is the directory containing the Containerfile (`.`).",
r"Build as the user who will run the service.",
],
"Q16": [
r"User units run under the user's systemd instance, not PID 1.",
r"Linger is required for boot-time user services.",
r"`:Z` relabels the bind mount for SELinux.",
r"`--new` makes the unit create and remove the container.",
r"Remove the manual container to avoid a name conflict.",
r"Quadlet is the newer alternative to `podman generate systemd`.",
],
"Q17": [
r"A tuned profile is a bundle of kernel and I/O settings.",
r"The recommendation depends on the platform (VM vs bare metal).",
r"There is no single best profile; use the recommendation.",
],
"Q18": [
r"SELinux port labels control which ports a service may bind.",
r"File contexts (`httpd_sys_content_t`) are separate from port labels.",
r"`--permanent` needs `--reload` to take effect.",
r"Open both SELinux and the firewall; missing one blocks access.",
r"`/var/www/html` is already labeled; do not change it.",
],
"Q19": [
r"`rd.break` stops in the initramfs before switch-root.",
r"`/sysroot` is the real root, mounted read-only at that point.",
r"`chroot` changes the root; `passwd` edits the real shadow file.",
r"`/.autorelabel` makes SELinux relabel on boot; without it login can be denied.",
r"The relabel reboot takes time; do not interrupt it.",
],
"Q20": [
r"LVM layers: PV → VG → LV.",
r"Extent size is fixed when you create the VG.",
r"`-l` counts extents; `-L` is a size.",
r"40 extents × 8 MB = 320 MB.",
r"Use UUIDs in fstab; device names can change.",
r"`mount -a` tests fstab without rebooting.",
],
"Q21": [
r"`-L 200M` sets the total size; `+200M` adds to it.",
r"`-r` resizes the filesystem in the same step.",
r"XFS grows only while mounted; ext4 can grow unmounted.",
r"Grow the LV first, then the filesystem.",
],
"Q22": [
r"Swap is disk used as slow RAM.",
r"The partition type and the `mkswap` signature both matter.",
r"fstab makes it persistent; `swapon -a` activates it.",
r"Prefer UUID over device names in fstab.",
],
}
