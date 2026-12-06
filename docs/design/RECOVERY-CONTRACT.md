# First recovery contract

Status: contract v1. The synthetic fixture is in `examples/fixture-v1` with expected digests (`.sha256`) and modes (`.modes`). Checked manually ([drill records](../drills/)); automated checks are in progress (see [roadmap](../ROADMAP.md)).

## Defined input

Use a versioned static dataset containing three regular text files:

| Relative path | Purpose | Expected Linux mode |
|---|---|---|
| `config/app.conf` | Synthetic, non-secret application configuration | `0640` |
| `data/records.csv` | A few known synthetic records | `0644` |
| `uploads/sample.txt` | A required synthetic upload | `0644` |

Set the modes explicitly in RHEL. Compute SHA-256 values after finalizing contents and before taking the backup. Record the manifest with its fixture version and selected snapshot. Keep the expected manifest outside the restored tree.

The first contract checks required-file presence, regular-file type, content digest and the specified permission bits. It records unexpected files without treating them as a required-file failure; strict tree equality is a separate policy. Symlinks in required paths are unsupported and must cause rejection, not traversal.

Owner/group mapping, ACLs, extended attributes, SELinux labels and application startup are outside this first contract. Their report state is not run or unsupported, as appropriate; none may be described as verified by a file-only pass.

## Required scenarios

| Scenario | Expected result |
|---|---|
| All required files, digests and modes match | File-recovery verification passes |
| A required file is missing from the disposable restore copy | Verification fails and identifies the path |
| A restored file's contents are changed | Verification fails the digest check |
| Contents match but a required file's mode is wrong | Verification fails the mode check |
| A required path is replaced by a symlink | Reject the required path |
| Backend fails or the run times out | Run reports an execution error; no overall pass |

The wrong-mode case directly demonstrates that correct file contents alone do not establish successful recovery.

## Evidence to retain

Record the RHEL/Python/restic versions, fixture version, expected manifest, exact snapshot, restored payload root, checks executed, durations and relevant diagnostic output. Share only synthetic examples. A backup/recovery failure during a drill is a finding to explain, not a reason to rewrite the expected result.
