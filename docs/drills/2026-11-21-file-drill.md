# Drill record: 2026-11-21, manual file recovery (restic)

| Field | Value |
|---|---|
| Scope | File recovery, contract v1 (three files, SHA-256, modes) |
| Environment | RHEL 10.3 VMware guest, XFS, ordinary user. Ran inside a sandboxed agent shell where `getenforce` showed *Disabled*, although the kernel flag `/sys/fs/selinux/enforce` read `1` before and after. Process label `unconfined_t`. |
| Tools | restic 0.20.0, Python 3.12.16, coreutils `sha256sum`/`stat` |
| Fixture | `examples/fixture-v1` (same bytes; digests in `examples/fixture-v1.sha256`) |
| Snapshot | `ce214f1742ac7f4d6c2a8e94365a8cf2341211c503ff75a630ad680a52f800b7` |
| Executed by | AI agent, reviewed by the maintainer |

## Procedure

Expected digests and modes were recorded from the source before backup. The repository was initialised, the source backed up, and the explicit snapshot restored into a fresh directory. Checks were run with a regular-file and symlink test, `sha256sum -c`, and `stat` compared with `diff`. Failure cases were applied only to copies of the restore.

Finding during the run: the first backup failed because restic's default cache directory was not writable in the sandbox. Fixed by setting `RESTIC_CACHE_DIR` inside the lab.

## Results

| Case | Expected | Observed |
|---|---|---|
| Clean restore | All three files present, digests and modes match | Pass |
| `uploads/sample.txt` removed | Missing-file failure naming the path | Detected |
| `uploads/sample.txt` content changed | Digest mismatch for that path | Detected |
| `uploads/sample.txt` mode 0600 (expected 0644) | Mode failure; digests still match | Detected |
| `uploads/sample.txt` replaced by a symlink | Rejected | Detected |
| Source after all tests | Unchanged | Matched both manifests |

## Not covered

Backend failure, timeout, owner/group, ACLs, xattrs, SELinux labels, application recovery and host loss. The repository was on the same disk as the source.
