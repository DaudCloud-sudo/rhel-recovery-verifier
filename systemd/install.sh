#!/usr/bin/env bash
# Install rhel-recovery-verifier for scheduled drills (run as root, idempotent).
#   - system user/group 'recovery-drill' (no login)
#   - Python venv in /opt/rhel-recovery-verifier
#   - systemd units recovery-drill@.service / .timer
#   - config directory /etc/rhel-recovery-verifier (root:recovery-drill, 0750)
# Usage: sudo ./systemd/install.sh [PACKAGE]
#   PACKAGE defaults to the repository this script lives in; a wheel path or URL also works.
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "install.sh: run as root (sudo)" >&2; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
package=${1:-"$here/.."}
prefix=/opt/rhel-recovery-verifier
confdir=/etc/rhel-recovery-verifier

command -v restic >/dev/null || echo "warning: restic not found on PATH; install it before running drills" >&2

if ! getent group recovery-drill >/dev/null; then
  groupadd --system recovery-drill
fi
if ! getent passwd recovery-drill >/dev/null; then
  useradd --system --gid recovery-drill --home-dir /var/lib/recovery-drill \
    --no-create-home --shell /sbin/nologin --comment "Recovery drills" recovery-drill
fi

[ -x "$prefix/bin/python" ] || python3 -m venv "$prefix"
"$prefix/bin/python" -m pip install --quiet --upgrade "$package"

install -d -m 0750 -o root -g recovery-drill "$confdir"
install -m 0644 "$here/recovery-drill@.service" "$here/recovery-drill@.timer" /etc/systemd/system/
[ -e "$confdir/example.env" ] || install -m 0640 -o root -g recovery-drill "$here/example.env" "$confdir/example.env"

if [ -d /run/systemd/system ]; then
  systemctl daemon-reload
fi

cat <<EOF
Installed $("$prefix/bin/rhel-recovery-verifier" --version).

Next, for each system to protect (example name: app):
  1. $prefix/bin/rhel-recovery-verifier create-manifest --source /srv/app \\
       --fixture-version \$(date +%F) -o $confdir/app.manifest.json <required files...>
  2. cp $confdir/example.env $confdir/app.env   # then edit; keep it 0640 root:recovery-drill
  3. chgrp recovery-drill $confdir/app.manifest.json <restic password file>
     chmod 0640 $confdir/app.manifest.json <restic password file>
     A local repository also needs group read access (chgrp -R recovery-drill + chmod -R g+rX)
     and every parent directory must be searchable: restic init creates its parent as 0700.
  4. systemctl start recovery-drill@app.service    # first drill now; check: journalctl -u recovery-drill@app
  5. systemctl enable --now recovery-drill@app.timer
EOF
