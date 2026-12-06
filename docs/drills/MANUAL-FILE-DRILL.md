# Manual file-recovery drill (restic)

Reproduces the first recovery contract by hand using the synthetic fixture in `examples/fixture-v1`. It takes about five minutes and needs no root. Run it on the RHEL machine you want evidence for, as an ordinary user, with SELinux enforcing.

Prerequisites: `restic`, `sha256sum`, `stat`, `diff`. Record versions with `restic version; python3 --version; cat /etc/redhat-release; getenforce`.

## 1. Prepare a disposable lab outside the repository

```bash
REPO_DIR=$PWD                                   # run from the repository root
LAB=$(mktemp -d "$HOME/recovery-drill.XXXXXX")  # never inside the Git checkout
cp -r "$REPO_DIR/examples/fixture-v1" "$LAB/fixture"
cd "$LAB/fixture"
# Git does not store these modes, so set them explicitly:
chmod 0640 config/app.conf; chmod 0644 data/records.csv uploads/sample.txt
sha256sum -c "$REPO_DIR/examples/fixture-v1.sha256"                      # expect 3x OK
stat -c '%a %n' config/app.conf data/records.csv uploads/sample.txt | diff "$REPO_DIR/examples/fixture-v1.modes" -   # expect no output
```

The expected digests and modes are recorded before the backup. Never generate them from restored files.

## 2. Back up and record the snapshot

```bash
cd "$LAB"
head -c 32 /dev/urandom | base64 > password && chmod 0600 password    # lab-only secret
export RESTIC_REPOSITORY="$LAB/repository" RESTIC_PASSWORD_FILE="$LAB/password" RESTIC_CACHE_DIR="$LAB/cache"
restic init
restic backup --json fixture > backup.jsonl
SNAP=$(restic snapshots --json --latest 1 | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["id"])')
echo "$SNAP"
```

## 3. Restore the explicit snapshot into a fresh directory

```bash
restic restore "$SNAP" --target "$LAB/restore"
find "$LAB/restore" -type f        # inspect the layout before choosing the payload root
# restic 0.20.0 restored to restore/fixture/; other versions or backup paths can
# recreate more of the original path. Locate the payload by a known contract file:
PAYLOAD=$(dirname "$(dirname "$(find "$LAB/restore" -type f -path '*/config/app.conf')")")
[ -f "$PAYLOAD/config/app.conf" ] || { echo "payload root not found" >&2; exit 1; }
```

## 4. Verify the clean restore (expect pass)

```bash
cd "$PAYLOAD"
for f in config/app.conf data/records.csv uploads/sample.txt; do [ -f "$f" ] && [ ! -L "$f" ] || echo "MISSING $f"; done
sha256sum -c "$REPO_DIR/examples/fixture-v1.sha256"
stat -c '%a %n' config/app.conf data/records.csv uploads/sample.txt | diff "$REPO_DIR/examples/fixture-v1.modes" - && echo "modes OK"
```

## 5. Prove each failure is detected (use copies only)

```bash
for c in missing content mode symlink; do cp -a "$PAYLOAD" "$LAB/case-$c"; done
rm "$LAB/case-missing/uploads/sample.txt"
echo tampered >> "$LAB/case-content/uploads/sample.txt"
chmod 0600 "$LAB/case-mode/uploads/sample.txt"
mv "$LAB/case-symlink/uploads/sample.txt" "$LAB/elsewhere.txt" && ln -s "$LAB/elsewhere.txt" "$LAB/case-symlink/uploads/sample.txt"
```

Re-run the step 4 checks inside each `case-*` directory. Expected results: `missing` reports MISSING and sha256sum fails to open the file. `content` fails sha256sum for that file. `mode` passes sha256sum but the diff shows `600` versus `644`. `symlink` reports MISSING, because `-L` detects the link.

## 6. Confirm the source was untouched, then record evidence

```bash
cd "$LAB/fixture" && sha256sum -c "$REPO_DIR/examples/fixture-v1.sha256"
```

Write a dated record in `docs/drills/` using the format of the existing records. Keep the lab directory (repository, password) out of Git. Delete it with `rm -rf "$LAB"` when it is no longer needed.

This drill establishes **file recovery** for this contract on the recorded machine only. It does not show application or host-loss recovery.
