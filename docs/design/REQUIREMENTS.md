# Requirements

Status column: **Implemented** (code and tests on `main`), **Planned**, **Later**.

A functional requirement (FR) says what the tool does. A non-functional requirement (NFR) says how safely, predictably or efficiently it must do it. Each has an observable acceptance check.

## Functional: file recovery profile

| ID | Behaviour | Acceptance check | Status |
|---|---|---|---|
| FR-01 | Read a versioned manifest/profile; reject invalid or unsupported input | Malformed input or an unsupported required check exits 2 before any restore | Planned (M1) |
| FR-02 | Restore an explicit, recorded snapshot through restic | With two snapshots, the selected one is restored and its ID is in the report | Planned (M2) |
| FR-03 | Restore into a fresh allowed destination; identify the payload root | An existing or unsafe destination is rejected; contract paths resolve under the recorded payload root | Planned (M2) |
| FR-04 | Every required path exists and is a regular file; no symlinks | Missing file, directory-instead-of-file and symlink at any level are rejected; unsafe paths are rejected | **Implemented** (`checks.required_file`) |
| FR-05 | SHA-256 matches the pre-backup expectation | Changing one restored file gives a digest mismatch naming that path | Planned (M1) |
| FR-06 | Linux permission bits match the contract | Correct contents with a wrong mode still fail | Planned (M1) |
| FR-07 | Aggregate honestly | Any required mismatch → 1; any required check that could not run → never 0 | Planned (M1) |
| FR-08 | Structured and readable results | JSON parses and contains run, snapshot and contract identity, scope, outcomes, durations and diagnostics; the summary agrees | Planned (M1) |
| FR-09 | Separate verification failure from execution failure | Backend error, timeout or report-write failure exits 2; backend return code kept separately | Planned (M2) |
| FR-10 | Record unsupported and unexecuted coverage | File profile reports application recovery as `not_run`; owner/ACL/SELinux not described as verified | Planned (M1) |
| FR-11 | Extra-file policy | Extra files are listed; they do not by themselves fail the required-file contract | Planned (M1) |

## Functional: later profiles

| ID | Behaviour | Status |
|---|---|---|
| APP-01 | Recreate one supported service from its retained image/definition and restored data in an isolated test environment | Later (M4) |
| APP-02 | Perform a representative operation (retrieve a known document and check its contents); startup alone is not enough | Later (M4) |
| APP-03 | Check access under the service identity, ownership/modes and SELinux policy, including container user mapping | Later (M4) |
| APP-04 | Keep startup/request diagnostics and cleanup outcome; no pass if a required application check did not run | Later (M4) |
| OPS-01 | Run on a systemd timer, make failures visible, apply a retention policy | Later (M3) |

## Non-functional

| ID | Requirement | Verification | Status |
|---|---|---|---|
| NFR-01 Safety | Restore only into the assigned fresh area; never modify source or prune/repair/delete backups | Invalid destinations rejected; source compared before and after; no destructive backend command exists in code | Planned (M2) |
| NFR-02 Correctness | Never pass on partial execution or a failed required check | Failure matrix in CI | Partly: FR-04 cases tested |
| NFR-03 Privacy | Credentials and real data never in tracked files or output | Synthetic fixtures; credentials passed by reference; tests assert they are absent from reports | Planned (M2) |
| NFR-04 Least privilege | File profile runs as an ordinary user with SELinux enforcing | Report records identity and enforcing state | Planned (M2) |
| NFR-05 Reproducibility | Same snapshot and expectations give the same outcomes | Repeat into different fresh workspaces | Planned (M2) |
| NFR-06 Bounded resources | Stage timeouts, capped diagnostic output, one run at a time | Timeout and output-cap tests | Planned (M2) |
| NFR-07 Useful diagnostics | Each failure names its stage and observed evidence, without guessing a cause | Review reports from injected failures | Planned (M1) |
| NFR-08 Report durability | Report is written atomically; a write failure is visible | Injected write failure → exit 2 and a stderr message | Planned (M2) |
| NFR-09 Maintainability | Checks independent of restic; standard library only | Unit tests run without restic; ADR 0002 | **In place** |
| NFR-10 Supported environments | Claim only versions actually tested | README lists tested environments | **In place** |
