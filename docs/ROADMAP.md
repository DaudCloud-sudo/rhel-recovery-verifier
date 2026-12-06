# Roadmap

Each milestone is a set of small pull requests. A milestone is done when its exit criteria have passed in CI and, where stated, in a recorded RHEL drill. Writing the instructions does not complete a milestone.

## M0: Foundation ✅ (this restructure)

Package layout, CLI entry point, CI (lint, UBI 9/UBI 10 + Ubuntu tests, build), license, contributing rules, ADRs, synthetic fixture, first file check (FR-04).

## M1: File verifier, `0.1.0` (next)

Goal: `rhel-recovery-verifier verify --manifest M --root DIR` checks an already-restored tree.

| Step | Requirement |
|---|---|
| SHA-256 content check | FR-05 |
| Linux mode check | FR-06 |
| Extra files listed, not failed | FR-11 |
| Versioned JSON manifest + validation; tool to generate a manifest from the *source* before backup | FR-01 |
| Honest aggregation and 0/1/2 exit codes | FR-07, ADR 0003 |
| JSON + human-readable report, `not_run` for unsupported scope | FR-08, FR-10 |

Exit criteria: failure-matrix tests (missing, changed, wrong mode, symlink, invalid manifest, unreadable file) pass in CI. The manual drill is repeated with the tool on RHEL and recorded in docs/drills/. Release `0.1.0` is tagged by the maintainer.

## M2: Restore runner, `0.2.0`

restic adapter: explicit snapshot ID, fresh restore destination, payload-root detection, timeouts, capped diagnostics, backend exit code kept separate, atomic report write (FR-02, FR-03, FR-09, NFR-01, NFR-06, NFR-08). CI job with real restic against a throwaway repository.

Exit criteria: end-to-end pass, plus demonstrated backend-failure, timeout and unwritable-report cases. Each returns 2 and never 0.

## M3: Unattended operation, `0.3.0`

systemd oneshot service and timer, journald logging, report retention policy (OPS-01). RPM or pip install instructions for RHEL 9/10.

## M4: Application recovery profile (later)

Start one restored test service (Podman, decided by a later ADR) and perform a real document retrieval under SELinux enforcing, with the service's own identity (APP-01..04).

## Out of scope for now

Kubernetes, cloud infrastructure, other backup backends, a web UI, multi-host orchestration.
