# ADR 0003: Exit-code contract

- Status: Accepted
- Date: 2026-12-06

## Context

Scripts, systemd units and CI pipelines act on the exit code alone. An ambiguous code, or a success code after a partial run, is the most dangerous failure this tool could have.

## Decision

| Code | Meaning |
|---|---|
| 0 | Every required check ran and passed |
| 1 | All required checks ran; at least one failed (recovery problem found) |
| 2 | The run could not complete: invalid usage or input, backend failure, timeout, unreadable file, report-write failure |

- 2 takes precedence over 1. If anything prevented a complete run, the result is 2 even when some checks also failed.
- A required check that did not run can never yield 0.
- These are the verifier's codes. restic's exit code is recorded separately in the report and never passed through.
- Invoking the tool with nothing to check is a usage error (2), not a pass.

## Consequences

Every new feature must state which code each of its failure modes maps to, with tests.
