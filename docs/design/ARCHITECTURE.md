# Architecture

Status: target design. Implemented so far: the file verifier's required-file check (FR-04). See the [roadmap](../ROADMAP.md).

## Execution environment

The recovery workflow runs inside a RHEL guest, normally accessed over SSH. Repository editing on Windows is possible, but POSIX modes, SELinux and recovery behavior require Linux evidence.

The first drill uses a static synthetic dataset, a backup repository and a separate restore directory on the same VM. This validates file recovery; an off-machine recovery design is a later requirement.

```mermaid
flowchart LR
    Fixture[Static synthetic fixture] --> Backend[restic backup]
    Backend --> Repo[Backup repository]
    Contract[Versioned recovery contract] --> Runner[Proposed Python runner]
    Repo --> Restore[restic restore: explicit snapshot]
    Runner --> Restore
    Restore --> Workspace[Fresh restore workspace]
    Workspace --> Verifier[Required file / digest / mode checks]
    Contract --> Verifier
    Verifier --> Report[Structured result and verifier exit status]
    Runner --> Report
    Timer[Later: systemd timer] -.-> Runner
```

## Responsibilities

| Component | Responsibility |
|---|---|
| Fixture and manifest | Define known input and expectations before backup; retain a fixture version |
| Backend adapter | Invoke an installed restic binary and preserve its result |
| Workspace manager | Allocate a new bounded run directory; keep source, repository and restore target distinct |
| File verifier | Check the first recovery contract against an explicitly selected restored payload root |
| Reporter | Record check outcomes, identity/version information, stage durations and overall outcome |
| Runner | Sequence operations, enforce limits and prevent an incomplete run from reporting success |

## Important boundaries

- Resolve and record an explicit snapshot ID. Do not silently test a different snapshot after a failure.
- Inspect the restored tree: restic may reconstruct the original path beneath the restore target. A target directory and the restored payload root are not necessarily the same directory.
- Compare against expectations created before the backup. Hashing restored files and using those hashes as the expected result would be circular.
- Use relative contract paths and reject absolute paths, parent traversal and symlink substitutions. The first contract permits regular files only.
- Pass subprocess arguments as an argument list, capture bounded diagnostics and apply a timeout. Define how secrets are supplied without writing them into reports.
- Treat warnings, partial outcomes, timeouts and checks that could not run explicitly. Required checks that were not run cannot yield an overall pass.
- Preserve the backend return code separately from the verifier's own exit code.
- Record POSIX mode checks from Linux. Owner/group, ACL, xattr and SELinux checks require separate later contracts and permission-aware validation.
- Operate on the assigned disposable workspace. Storage formatting, snapshot merges and raw block copying belong in separate storage profiles.

## Proposed result semantics

| Verifier exit code | Overall result |
|---|---|
| 0 | Every required check passed |
| 1 | Verification completed and at least one required recovery check failed |
| 2 | The run could not complete, such as invalid input, backend failure, timeout or report-write failure |

These codes are fixed by [ADR 0003](../decisions/0003-exit-code-contract.md). They are the verifier's codes, not restic's. A report should retain the failing stage and reason. Application recovery remains `not_run` in the first profile.

## Why existing tools

Restic supplies backup storage and restore operations. The project focuses on a defined workload's recovery procedure and evidence. Existing automation such as borgmatic already supplies related checks; compare those capabilities before generalizing this lab into a framework.

References: [restic restore](https://restic.readthedocs.io/en/stable/050_restore.html), [restic repository checks](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency), [borgmatic consistency checks](https://torsion.org/borgmatic/reference/configuration/consistency-checks/).
