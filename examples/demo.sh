#!/usr/bin/env bash
# End-to-end demo: manifest -> restic backup -> restore -> verify (pass),
# then tamper with the restored copy -> verify (fail).
# Runs in a throwaway temp directory as an ordinary user. Needs: restic,
# and rhel-recovery-verifier on PATH (pip install .).
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
command -v restic >/dev/null || { echo "demo: restic not found" >&2; exit 2; }
command -v rhel-recovery-verifier >/dev/null || {
  echo "demo: rhel-recovery-verifier not found; run 'pip install .'" >&2; exit 2; }

lab=$(mktemp -d)
trap 'rm -rf "$lab"' EXIT
export RESTIC_REPOSITORY="$lab/repo" RESTIC_PASSWORD_FILE="$lab/password" \
       RESTIC_CACHE_DIR="$lab/cache"

step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

step "1. Source data (Git does not keep modes, so set them)"
cp -r "$here/fixture-v1" "$lab/source"
chmod 0640 "$lab/source/config/app.conf"
chmod 0644 "$lab/source/data/records.csv" "$lab/source/uploads/sample.txt"

step "2. Record expectations BEFORE the backup"
rhel-recovery-verifier create-manifest --source "$lab/source" \
  --fixture-version fixture-v1 -o "$lab/manifest.json" \
  config/app.conf data/records.csv uploads/sample.txt

step "3. Back up with restic"
head -c 32 /dev/urandom | base64 > "$lab/password"
restic init --quiet
restic backup --quiet "$lab/source"
snapshot=$(restic snapshots --json --latest 1 |
  python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["short_id"])')
echo "snapshot $snapshot"

step "4. Restore into a fresh directory"
restic restore --quiet "$snapshot" --target "$lab/restore"
# restic versions differ in how much of the original path they recreate.
payload=$(dirname "$(dirname "$(find "$lab/restore" -type f -path '*/config/app.conf')")")

step "5. Verify the restore (expect PASS, exit 0)"
set +e
rhel-recovery-verifier verify --manifest "$lab/manifest.json" --root "$payload" \
  --snapshot-id "$snapshot" --report "$lab/report.json"
clean=$?
set -e

step "6. Simulate silent damage: change a file, loosen a permission"
echo "tampered" >> "$payload/data/records.csv"
chmod 0644 "$payload/config/app.conf"

step "7. Verify again (expect FAIL, exit 1)"
set +e
rhel-recovery-verifier verify --manifest "$lab/manifest.json" --root "$payload" \
  --snapshot-id "$snapshot"
damaged=$?
set -e

step "Result"
if [ "$clean" -eq 0 ] && [ "$damaged" -eq 1 ]; then
  echo "OK: clean restore passed (0), damaged restore caught (1)."
else
  echo "UNEXPECTED: clean=$clean damaged=$damaged" >&2
  exit 1
fi
