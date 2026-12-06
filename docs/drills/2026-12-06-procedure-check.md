# Drill record: 2026-12-06, documented procedure check

Purpose: confirm that [MANUAL-FILE-DRILL.md](MANUAL-FILE-DRILL.md) works as written. The bash blocks were extracted from the document and executed unchanged in a fresh temporary lab.

| Field | Value |
|---|---|
| Scope | File recovery, contract v1 |
| Environment | RHEL 10.3 (kernel 6.12.0-264.17.1.el10_3), `systemd-detect-virt` = `vmware`, `getenforce` = **Enforcing**, label `unconfined_t`, XFS, ordinary user |
| Tools | restic 0.20.0 |
| Snapshot | `8ece91ea` (throwaway lab, deleted after the run) |
| Executed by | AI agent |

## Finding and fix

On the first run the procedure's payload-root lookup assumed restic recreates the full original absolute path under `--target`. restic 0.20.0 restored to `<target>/fixture/` instead, so the lookup returned nothing. The checks then ran in the wrong directory and reported every file missing, a false failure rather than a false pass. The procedure now locates the payload by a known contract file and aborts if none is found. This confirms that FR-03 (payload-root identification) needs explicit handling and tests in M2.

## Results after the fix

| Case | Observed |
|---|---|
| Source fixture after `chmod` | 3× digest OK, modes match |
| Clean restore | 3× digest OK, modes OK |
| Missing file | `MISSING uploads/sample.txt`, sha256sum read failure |
| Changed content | sha256sum `FAILED` for that file; modes OK |
| Wrong mode (0600) | Digests OK; modes differ |
| Symlink | `MISSING uploads/sample.txt` (link rejected); modes differ |
| Source after tests | 3× digest OK |

Not covered: same items as the [2026-11-21 record](2026-11-21-file-drill.md).
