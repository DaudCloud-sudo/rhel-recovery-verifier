# ADR 0001: Use restic as the first and only backend

- Status: Accepted
- Date: 2026-12-06

## Context

Backup storage, deduplication, encryption and restore are mature, hard problems. This project's value is defining and checking what a successful recovery must establish, not storing data.

## Decision

Call an installed `restic` binary (tested with 0.20.0) as a subprocess. Support one backend until the verifier is stable. Never call destructive repository commands (`forget`, `prune`, `repair`, key changes).

## Consequences

- The verifier and its file checks stay independent of restic, so they can be unit-tested without it.
- Other backends (borg, tar) would need a new ADR. A generic plugin system is not built ahead of need.
- restic's own `check` and restore verification remain useful and complementary. This tool adds the workload contract on top.
