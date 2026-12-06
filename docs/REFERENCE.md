# Reference

## Commands

```text
rhel-recovery-verifier create-manifest --source DIR --fixture-version LABEL -o FILE [--force] PATH...
rhel-recovery-verifier verify --manifest FILE --root DIR [--report FILE] [--snapshot-id ID] [--format text|json]
```

- `create-manifest` reads the **source** tree. Run it before the backup, never on restored files. It refuses to overwrite an existing file without `--force` and refuses an output path inside the source.
- `verify` is read-only. `--manifest` and `--report` must be outside `--root`. `--report` is written atomically (temp file + rename).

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

Top-level fields: `status`, `exit_code`, `scope`, `tool`, `run` (UTC start/finish, duration), `environment` (Python, platform), `snapshot_id`, `manifest` (path, its SHA-256, fixture version), `payload_root`, `summary` (counts), `checks`, `extra_files`, `warnings` and `not_covered`.

`not_covered` always lists `owner_group`, `acl`, `xattr`, `selinux_label` and `application_recovery` as `not_run`. A file-level pass proves file recovery only. It doesn't prove application recovery or survival of host loss.
