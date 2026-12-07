# Reference

## Commands

```text
rhel-recovery-verifier create-manifest --source DIR --fixture-version LABEL -o FILE [--force] PATH...
rhel-recovery-verifier verify --manifest FILE --root DIR [--report FILE] [--snapshot-id ID] [--format text|json]
rhel-recovery-verifier drill  --manifest FILE --snapshot ID|latest --workdir DIR [--repo REPO] [--password-file F]
                              [--payload-subdir REL] [--timeout SEC] [--restic BIN] [--report FILE] [--cleanup] [--format text|json]
                              [--keep N] [--name NAME] [--metrics-file FILE]
```

- `create-manifest` reads the **source** tree. Run it before the backup, never on restored files. It refuses to overwrite an existing file without `--force` and refuses an output path inside the source.
- `verify` is read-only. `--manifest` and `--report` must be outside `--root`. `--report` is written atomically (temp file + rename).
- `drill` runs five stages and stops at the first execution error; later stages are marked `skipped`:

  | Stage | Does | Error (exit 2) when |
  |---|---|---|
  | `preflight` | Checks `--workdir`, runs `restic version`, creates a fresh `drill-<time>-<random>/` run directory | restic missing or failing, workdir missing |
  | `resolve_snapshot` | `restic snapshots --json <ref>` → exactly one snapshot; its full ID is recorded and used from here on | wrong password, no or several matches, invalid output |
  | `restore` | `restic restore <id> --target <run>/restore` | non-zero exit, or `--timeout` exceeded (process group killed) |
  | `locate_payload` | Finds the restored copy of the backed-up path (full path or last component) | not found, ambiguous, symlink, or several backup paths without `--payload-subdir` |
  | `verify` | Same checks as `verify` | — (problems found are exit 1) |

  Every restic call uses `--no-lock`, has no terminal (it never prompts) and keeps the last 8 KiB of stderr. Repository and password come from `--repo`/`--password-file` or restic's own environment variables. User:password in repository URLs is redacted in reports. Exit codes 10, 11, 12 and 130 are labelled using restic's documentation. `--cleanup` removes the restored files after verification and keeps the report; a failed cleanup is exit 2.

  Scheduling options:
  - `--keep N` keeps only the newest N run directories in `--workdir`; the current run is always kept. Only real directories named like `drill-YYYYMMDDTHHMMSS-xxxxxxxx` (UTC, so ordering survives daylight-saving changes) are removed. Anything else in the work directory, including symlinks, is never touched. A run that cannot be removed is a warning, not an error.
  - `--name` (default `default`; letters, digits, `.`, `_`, `-`) labels the metrics and is recorded as `drill.name`.
  - `--metrics-file` writes the metrics below, atomically, mode 0644. Its directory must exist. A failed write is exit 2, and the saved report says so.

## Manifest (`schema_version` 1)

```json
{
  "schema_version": 1,
  "fixture_version": "fixture-v1",
  "files": [
    {"path": "config/app.conf", "sha256": "ea86c443…", "mode": "0640"}
  ]
}
```

| Field | Rule |
|---|---|
| `path` | Relative, `/`-separated; no empty, `.` or `..` components |
| `sha256` | 64 lowercase hex digits |
| `mode` | 4 octal digits, compared exactly (including setuid, setgid and sticky) |

Unknown keys, duplicate keys, duplicate paths and files over 10 MiB are rejected (exit 2). See [`examples/fixture-v1.manifest.json`](../examples/fixture-v1.manifest.json).

## Checks

Each manifest entry gets three checks:

| Check | Fails when |
|---|---|
| `required_file` | Missing, a directory, a FIFO or other non-regular file, or a symlink anywhere in its path |
| `sha256` | Content differs from the manifest |
| `mode` | Permission bits differ from the manifest |

Each check ends as `passed`, `failed`, `error` (could not be performed, such as permission denied) or `not_run` (skipped because `required_file` failed). Files not named in the manifest are listed as `extra_files`; they never fail a run.

**Result:** any `error` → `2`; otherwise any `failed` → `1`; otherwise `0`.

## Report (`schema_version` 1)

Top-level fields: `status`, `exit_code`, `scope`, `tool`, `run` (UTC start/finish, duration), `environment` (Python, platform), `snapshot_id`, `manifest` (path, its SHA-256, fixture version), `payload_root`, `error` (execution error, or `null`), `summary` (counts), `checks`, `extra_files`, `warnings` and `not_covered`.

`drill` adds a `drill` object: `repository` (redacted), `requested_snapshot`, `snapshot` (id, short_id, time, hostname, paths), `restic` (binary, version), `run_dir`, `cleanup` and `stages`. Each stage has `name`, `status` (`passed`, `error` or `skipped`), `duration_seconds`, an optional `detail`, and on restic errors `restic` (command, exit_code, timed_out, stderr_tail).

`not_covered` always lists `owner_group`, `acl`, `xattr`, `selinux_label` and `application_recovery` as `not_run`. A file-level pass proves file recovery only. It doesn't prove application recovery or survival of host loss.

## Metrics (Prometheus textfile)

All gauges carry `drill="<name>"`.

| Metric | Meaning |
|---|---|
| `recovery_drill_last_run_timestamp_seconds` | Unix time the last drill finished |
| `recovery_drill_last_success_timestamp_seconds` | Unix time of the last drill that passed; carried over while later drills fail, absent until the first pass |
| `recovery_drill_exit_code` | `0` passed, `1` failed, `2` error |
| `recovery_drill_duration_seconds` | Duration of the last drill |
| `recovery_drill_checks{status=...}` | Checks in the last drill by status (`passed`, `failed`, `error`, `not_run`) |

Example alerts:

```yaml
- alert: RecoveryDrillFailing
  expr: recovery_drill_exit_code != 0
- alert: NoSuccessfulRecoveryDrill
  expr: time() - recovery_drill_last_success_timestamp_seconds > 2 * 86400
```

Point the node_exporter textfile collector at `/var/lib/recovery-drill/<name>/`, or symlink the file into its directory.

## systemd

| File | Installed to | Purpose |
|---|---|---|
| `systemd/install.sh` | | creates user `recovery-drill`, venv `/opt/rhel-recovery-verifier`, config dir `/etc/rhel-recovery-verifier` (0750 root:recovery-drill), installs the units; safe to re-run to upgrade |
| `recovery-drill@.service` | `/etc/systemd/system/` | one drill: `--snapshot ${SNAPSHOT} --keep ${KEEP} --cleanup --metrics-file`, work dir `/var/lib/recovery-drill/<name>` |
| `recovery-drill@.timer` | `/etc/systemd/system/` | `OnCalendar=daily`, `RandomizedDelaySec=1h`, `Persistent=true` |
| `example.env` | `/etc/rhel-recovery-verifier/` | template for `<name>.env`: `MANIFEST`, `RESTIC_REPOSITORY`, `RESTIC_PASSWORD_FILE`, optional `SNAPSHOT`, `TIMEOUT`, `KEEP` |

- **Access the drill user needs:** read access to the manifest, the env file and the restic password file (group `recovery-drill`, mode 0640). For a local repository it also needs read access to the repository and search (`x`) access to every parent directory. `restic init` creates a missing parent as 0700. Remote repositories need only the credentials. It never needs write access to the repository.
- **Sandbox:** `ProtectSystem=strict` (everything read-only except `/var/lib/recovery-drill/<name>` and `/var/cache/recovery-drill/<name>`), `ProtectHome=read-only`, `PrivateTmp`, `NoNewPrivileges`, an empty capability set, kernel and namespace protections, and `UMask=0077`. `systemd-analyze security` rates it 3.7 OK.
- **Priority:** `Nice=10` and `IOSchedulingClass=idle`. A `TimeoutStartSec=6h` backstop sits above the drill's own `TIMEOUT`.
- **Change the schedule:** `systemctl edit recovery-drill@<name>.timer`, then add `[Timer]`, `OnCalendar=` (empty, to reset) and your schedule.
