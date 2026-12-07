<p align="center">
  <img src="docs/assets/banner.svg" alt="rhel-recovery-verifier: your backup says success. Prove you can restore." width="100%">
</p>

<p align="center">
  <a href="https://github.com/DaudCloud-sudo/rhel-recovery-verifier/actions/workflows/ci.yml"><img src="https://github.com/DaudCloud-sudo/rhel-recovery-verifier/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/RHEL-9%20%7C%2010-ee0000?logo=redhat&logoColor=white" alt="RHEL 9 | 10">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab?logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-0-3ddc84" alt="Zero dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="Apache-2.0"></a>
</p>

**A backup that was never test-restored is a hope, not a plan.** A required folder was excluded, a file changed silently, or the restored data has permissions the service can't read. The backup log said *success* every night.

**rhel-recovery-verifier** checks a test restore before you need the real one. It compares every required file against a manifest recorded **before** the backup (exact SHA-256 content and exact Linux permissions) and returns one answer that your scripts, your on-call team and your auditors can rely on.

- **For engineers:** one command restores a restic snapshot into a fresh folder, verifies it and exits `0` `1` `2` with a JSON report. Nothing to install beyond Python.
- **For leaders:** "we have backups" becomes dated evidence, every day, that a restore was checked file by file, with an alert the day it stops being true.

<p align="center"><img src="docs/assets/terminal.svg" alt="A good backup passes, a backup missing a folder fails, a wrong password is reported as an error" width="92%"></p>

## Why teams choose it

| | Backup job says "OK" | **rhel-recovery-verifier** |
|---|:---:|:---:|
| The files *your service needs* are in the restore | ❌ not checked | ✅ every required file |
| Content matches what existed before the backup | ❌ | ✅ SHA-256 per file |
| Permissions are exactly what the service expects | ❌ | ✅ exact mode bits |
| Damage reported with file, check, expected and actual | ❌ | ✅ |
| Automation-ready result | backup exit code only | ✅ `0` pass · `1` fail · `2` error + JSON |
| Proven again every day, alert when it breaks | ❌ | ✅ systemd timer + Prometheus metrics |

**Built to never lie**

- **No false passes.** `0` only when every check ran and passed. Unreadable files, bad input or a failed report write return `2`, never success.
- **Read-only and isolated.** It never writes into the restore and refuses a manifest or report stored inside it. It doesn't follow symlinks, and it rejects `..` and absolute paths.
- **Expectations are independent.** They come from the source before the backup, never from the files under test.
- **Honest scope.** Every report lists what was *not* checked (owner, ACLs, xattrs, SELinux labels, application start), so a pass is never over-read.
- **Zero dependencies.** Python standard library only. Runs on the stock Python of RHEL 9 (3.9) and RHEL 10 (3.12).

## How it works

<p align="center"><img src="docs/assets/how-it-works.svg" alt="Record expectations, back up, restore to a fresh directory, verify" width="100%"></p>

## Quick start

Needs `python3` and `restic` (RHEL: `sudo dnf install restic`, from EPEL). Nothing else to install.

```bash
git clone https://github.com/DaudCloud-sudo/rhel-recovery-verifier.git && cd rhel-recovery-verifier
./examples/demo.sh
```

In a throwaway folder, the demo backs up sample data and runs three drills. A good backup **passes** (exit 0). A backup that silently left out a folder **fails** (exit 1). A wrong password is reported as an **error** (exit 2). It ends with `OK: good backup passed (0), bad backup caught (1), broken access reported (2).`

To use the tool on your own data, install it: `python3 -m pip install --user .`

## Use it on your data

```bash
# 1. Once, before backups: record what a good restore must contain
rhel-recovery-verifier create-manifest --source /srv/app --fixture-version 2026-12-06 \
  -o /etc/recovery/app.manifest.json  config/app.conf data/records.csv uploads/invoice.pdf

# 2. Any time (or from cron): restore the latest snapshot into a fresh folder and verify it
export RESTIC_REPOSITORY=/backup/restic RESTIC_PASSWORD_FILE=/etc/restic/password
rhel-recovery-verifier drill --manifest /etc/recovery/app.manifest.json \
  --snapshot latest --workdir /var/lib/recovery-drills --cleanup
```

`drill` resolves `latest` to an exact snapshot ID and records it. It restores into a new folder under `--workdir`, calling restic with `--no-lock` so your repository is never written to. It kills restic if it exceeds `--timeout` (default 1 hour), and writes `report.json` next to the restore. Already restored the files yourself? Use `verify --manifest … --root <restored dir>` instead.

| Exit | Meaning |
|:---:|---|
| `0` | Every required check ran and passed |
| `1` | A required file is missing, changed, not a regular file or has the wrong mode |
| `2` | The run could not complete: restic failed or timed out, wrong password, bad input, unreadable file, report not written |

Manifest and report formats are in [docs/REFERENCE.md](docs/REFERENCE.md).

## Run it every day

```bash
sudo ./systemd/install.sh     # user recovery-drill, venv in /opt, units, /etc/rhel-recovery-verifier
cd /etc/rhel-recovery-verifier
sudo /opt/rhel-recovery-verifier/bin/rhel-recovery-verifier create-manifest --source /srv/app \
  --fixture-version "$(date +%F)" -o app.manifest.json  config/app.conf data/records.csv
sudo cp example.env app.env   # set MANIFEST, RESTIC_REPOSITORY, RESTIC_PASSWORD_FILE
# the drill user must read the manifest, the restic password and a local repository (incl. its parent dirs)
sudo chgrp recovery-drill app.manifest.json /etc/restic/password && sudo chmod 0640 app.manifest.json /etc/restic/password
sudo systemctl start recovery-drill@app.service          # first drill now
sudo systemctl enable --now recovery-drill@app.timer     # then daily
```

- **One instance per system:** `recovery-drill@<name>` reads `/etc/rhel-recovery-verifier/<name>.env`.
- **Least privilege:** it runs as the unprivileged `recovery-drill` user in a systemd sandbox where the whole OS, including your backups, is read-only. It runs at low CPU and I/O priority.
- **A bad backup is a failed unit:** exit `1` or `2` marks `recovery-drill@app.service` failed, so your existing systemd monitoring sees it. Details are in `journalctl -u recovery-drill@app`.
- **Bounded disk use:** restored files are deleted after each drill. The newest 14 reports are kept (`KEEP`).
- **Alert on silence, not only on failure:** `/var/lib/recovery-drill/<name>/recovery_drill.prom` feeds the node_exporter textfile collector. Alert on `time() - recovery_drill_last_success_timestamp_seconds > 2*86400`.

## Proven on

- **RHEL 10.3** VMware guest, SELinux **enforcing**, restic 0.20.0: a good backup passed; restores with a missing, changed, wrong-mode or symlinked file were each caught, as was a backup that excluded a folder; a wrong password returned exit 2. The repository was left byte-for-byte unchanged.
- **systemd on RHEL 10 (UBI init container):** `install.sh`, then scheduled drills as `recovery-drill` with the full sandbox. A good backup passed. A backup missing a folder failed the unit (exit 1). Metrics kept the last success time. The repository was byte-identical afterwards.
- **CI on every change:** Red Hat UBI 9 (Python 3.9) and UBI 10 (Python 3.12), Ubuntu (Python 3.12, 3.13), lint, package build, real-restic integration tests and the full demo.

## Roadmap

- [x] **v0.1:** file verification: presence, SHA-256, mode, extra files, JSON report
- [x] **v0.2:** `drill`: restic restore into a fresh folder, timeouts, read-only repository access, stage-by-stage report
- [x] **v0.3:** scheduled drills: hardened systemd timer, retention, Prometheus metrics
- [ ] **Application profile:** start the restored service and fetch a real document under SELinux

## License

[Apache-2.0](LICENSE). Issues and pull requests are welcome. Please use synthetic data only.
