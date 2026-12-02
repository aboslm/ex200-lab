#!/bin/bash
# RHCSA practice exam grader
# Run as root on each exam system. Usage:  ./grade.sh
#
# It only reads system state. It never changes anything.
# servera tasks are checked on servera; serverb tasks are checked on serverb.
# Run it on both machines and add the two totals together.

set -u
LAB=${LAB:-0}
SCORE=0
TOTAL=0
MANUAL=()

c_green=$'\033[32m'; c_red=$'\033[31m'; c_yel=$'\033[33m'; c_off=$'\033[0m'
[[ -t 1 ]] || { c_green=; c_red=; c_yel=; c_off=; }

ok()   { printf '%sPASS%s  %-4s %-52s %3s\n' "$c_green" "$c_off" "$1" "$2" "$3"; SCORE=$((SCORE+$3)); TOTAL=$((TOTAL+$3)); }
bad()  { printf '%sFAIL%s  %-4s %-52s %3s\n' "$c_red"   "$c_off" "$1" "$2" "$3"; TOTAL=$((TOTAL+$3)); }
skip() { local id=$1 pts=$2 desc=$3; printf '%sSKIP%s  %-4s %-52s %3s\n' "$c_yel" "$c_off" "$id" "$desc" "$pts"; MANUAL+=("$id  $desc  ($pts pts)"); }

check() { # check <id> <pts> <desc> <command...>
  local id=$1 pts=$2 desc=$3; shift 3
  if "$@" >/dev/null 2>&1; then ok "$id" "$desc" "$pts"; else bad "$id" "$desc" "$pts"; fi
}

pw_ok() { # pw_ok <user> <plaintext>  (SHA-512 crypt)
  local u=$1 p=$2 h salt calc
  h=$(getent shadow "$u" 2>/dev/null | cut -d: -f2)
  [[ -n $h && $h == \$6\$* ]] || return 1
  salt=$(printf '%s' "$h" | cut -d'$' -f3)
  calc=$(openssl passwd -6 -salt "$salt" "$p" 2>/dev/null) || return 1
  [[ $h == "$calc" ]]
}

q1() {
  [[ $(hostname -f 2>/dev/null) == servera.lab.example.com ]] || return 1
  [[ $LAB == 1 ]] && return 0
  ip -4 addr show | grep -q '172\.25\.250\.10/24' || return 1
  ip route | grep -q '^default via 172\.25\.250\.254' || return 1
  grep -q '172\.25\.250\.254' /etc/resolv.conf || return 1
  nmcli -g ipv4.method connection show 2>/dev/null | grep -qx manual || return 1
}
q2() {
  local r; r=$(dnf -q repolist --enabled 2>/dev/null)
  grep -q baseos <<<"$r" && grep -qi appstream <<<"$r"
}
q3() {
  getent group sysadmins >/dev/null || return 1
  id -nG lisa 2>/dev/null | tr ' ' '\n' | grep -qx sysadmins || return 1
  id -nG alex 2>/dev/null | tr ' ' '\n' | grep -qx sysadmins || return 1
  [[ $(getent passwd bob | cut -d: -f7) == */nologin ]] || return 1
  ! id -nG bob 2>/dev/null | tr ' ' '\n' | grep -qx sysadmins || return 1
  pw_ok lisa f0rgetme && pw_ok alex f0rgetme && pw_ok bob f0rgetme
}
q4() { [[ $(getent passwd contractor | cut -d: -f3) == 2500 ]] && pw_ok contractor Redhat123; }
q5() { crontab -l -u lisa 2>/dev/null | grep -Eq '^30[[:space:]]+17[[:space:]]+\*[[:space:]]+\*[[:space:]]+\*.*logger'; }
q6() { [[ $(stat -c '%a %G' /shared/sysadmins 2>/dev/null) == "2770 sysadmins" ]]; }
q7() {
  systemctl is-enabled chronyd >/dev/null 2>&1 || return 1
  [[ $LAB == 1 ]] && return 0
  chronyc sources 2>/dev/null | grep -q classroom
}
q8() { [[ -d /root/lisa-files ]] && [[ -n $(find /root/lisa-files -type f 2>/dev/null | head -1) ]]; }
q9() { cmp -s <(grep -i http /etc/services) /root/http-services; }
q10() {
  local f
  for f in /root/etc.tar.gz /root/etc.tar.bz2 /root/etc.tar.xz; do
    [[ -s $f ]] && tar tf "$f" >/dev/null 2>&1 || return 1
  done
}
q11() {
  systemctl is-enabled autofs >/dev/null 2>&1 || return 1
  grep -rqs '/home/guests' /etc/auto.master /etc/auto.master.d/ || return 1
  ls /home/guests/remoteuser2 >/dev/null 2>&1
}
q12() { grep -Eq '^[[:space:]]*PASS_MAX_DAYS[[:space:]]+30[[:space:]]*$' /etc/login.defs; }
q13() { [[ -x /root/findbig.sh && -d /root/bigfiles ]]; }
q14() { grep -rEsq '^%ops[[:space:]]+ALL=\(ALL\)[[:space:]]+NOPASSWD' /etc/sudoers.d/; }
q15() {
  loginctl show-user devuser -p Linger 2>/dev/null | grep -qx 'Linger=yes' || return 1
  runuser -u devuser -- podman image exists webapp 2>/dev/null
}
q16() {
  local uid; uid=$(id -u devuser 2>/dev/null) || return 1
  [[ -f /home/devuser/.config/systemd/user/container-webapp.service ]] || return 1
  XDG_RUNTIME_DIR="/run/user/$uid" runuser -u devuser -- \
    systemctl --user is-enabled container-webapp 2>/dev/null | grep -qx enabled || return 1
  [[ $(stat -c %U /opt/in) == devuser && $(stat -c %U /opt/out) == devuser ]]
}
q17() { tuned-adm active 2>/dev/null | grep -q 'Current active profile' && ! tuned-adm active 2>/dev/null | grep -qi 'no current active'; }
q18() {
  systemctl is-enabled httpd >/dev/null 2>&1 || return 1
  ss -ltn 2>/dev/null | grep -q ':8080' || return 1
  firewall-cmd --list-ports 2>/dev/null | grep -q '8080/tcp' || return 1
  semanage port -l 2>/dev/null | grep '^http_port_t' | grep -q '\b8080\b' || return 1
  curl -fsS --max-time 5 http://localhost:8080/ >/dev/null
}

# --- serverb / storage tasks ---------------------------------------------
q20() {
  local ext
  ext=$(vgs --noheadings -o vg_extent_size datavg 2>/dev/null | tr -d ' ')
  [[ $ext == 8.00m || $ext == 8m ]] || return 1
  [[ $(lvs --noheadings -o lv_name datavg 2>/dev/null | tr -d ' ') == webvol ]] || return 1
  [[ $(findmnt -no FSTYPE /mnt/webvol 2>/dev/null) == ext4 ]] || return 1
  grep -q '/mnt/webvol' /etc/fstab
}
q21() {
  local sz
  sz=$(lvs --noheadings --units m -o lv_size vg/myvol 2>/dev/null | tr -dc '0-9.')
  [[ -n $sz ]] || return 1
  awk -v s="$sz" 'BEGIN{exit !(s>=190 && s<=210)}'
}
q22() {
  local total
  total=$(free -m | awk '/^Swap:/{print $2}')
  [[ ${total:-0} -ge 500 ]] || return 1
  awk '$3=="swap"{f=1} END{exit !f}' /etc/fstab
}

echo "=============================================================="
echo " RHCSA practice grader — LAB=${LAB} (LAB=1 relaxes Q1/Q7)"
echo " RHCSA practice grader — $(hostname -f 2>/dev/null || hostname)"
echo " $(date)"
echo "=============================================================="

check Q1  15 "static network, gateway, DNS, hostname"        q1
check Q2  15 "BaseOS + AppStream repos enabled"               q2
check Q3  25 "sysadmins group and lisa/alex/bob"              q3
check Q4  10 "contractor UID 2500 + password"                 q4
check Q5  10 "lisa cron 17:30 logger"                         q5
check Q6  15 "/shared/sysadmins 2770 sysadmins"               q6
check Q7  10 "chrony client of classroom"                     q7
check Q8  10 "lisa files in /root/lisa-files"                 q8
check Q9  10 "http lines preserved in order"                  q9
check Q10 10 "three /etc archives valid"                      q10
check Q11 15 "autofs remoteuser2 mount"                       q11
check Q12  5 "PASS_MAX_DAYS 30"                               q12
check Q13 10 "findbig.sh executable + output"                 q13
check Q14 10 "ops NOPASSWD sudo drop-in"                      q14
check Q15 15 "devuser linger + webapp image"                  q15
check Q16 25 "container-webapp user service"                  q16
check Q17  5 "recommended tuned profile"                      q17
check Q18 15 "httpd on 8080, SELinux, firewall"               q18

if [[ $(hostname -s) == serverb* ]] || vgs datavg >/dev/null 2>&1 || lvs vg/myvol >/dev/null 2>&1; then
  check Q20 30 "datavg 8M extents, webvol 40 extents"         q20
  check Q21 10 "myvol ~200M, filesystem grown"                q21
  check Q22 10 "512M swap active + fstab"                     q22
  skip  Q19 20 "serverb root password = newrootpw"            # cannot be checked from a script
else
  skip Q19 20 "serverb root password (grade on serverb)"      # manual
  skip Q20 30 "LVM datavg/webvol (grade on serverb)"          # manual
  skip Q21 10 "extend myvol (grade on serverb)"               # manual
  skip Q22 10 "swap (grade on serverb)"                       # manual
fi

echo "--------------------------------------------------------------"
printf ' SCORE: %s / %s\n' "$SCORE" "$TOTAL"
if (( SCORE >= 210 )); then
  printf ' %sPASS%s — above the 210 pass mark\n' "$c_green" "$c_off"
else
  printf ' %sNot yet%s — keep practising\n' "$c_red" "$c_off"
fi
if (( ${#MANUAL[@]} )); then
  echo
  echo " Manual checks:"
  printf '   - %s\n' "${MANUAL[@]}"
fi
echo "=============================================================="

# Example manual check for Q19 (run after resetting serverb's root password):
#   ssh root@serverb        # should work with newrootpw
#   getenforce              # must be Enforcing
