# RHEL Recovery Verifier

[![CI](https://github.com/DaudCloud-sudo/rhel-recovery-verifier/actions/workflows/ci.yml/badge.svg)](https://github.com/DaudCloud-sudo/rhel-recovery-verifier/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

A command-line tool that restores a chosen backup into a separate, disposable location and **proves** whether the restored data meets a declared recovery contract: the required files exist, their contents match what was backed up, and their Linux permissions are correct. It reports what passed, what failed and what was **not** checked.

> **Status: pre-alpha (0.1.0.dev0). Not ready for use.** The package layout, CI and the first file check exist. The `verify` command, restic integration and reports are planned. See the [roadmap](docs/ROADMAP.md).

## Why

A backup job can report success while recovery still fails: a required directory was excluded, a file was silently changed, or the restored files have permissions the service can't use. You only find out during an incident. This tool runs that recovery as a rehearsal, before the incident, and gives an honest pass or fail with evidence.

It does **not** replace your backup tool. [restic](https://restic.net/) stores and restores the data. This tool defines what "recovered" must mean and checks it.

## Reliability principles

These are binding design rules. Each one gets automated tests as its feature lands.

- **Never touches the source or the backups.** Restores go only into a fresh, dedicated directory. No prune, forget, repair or delete operations.
- **No false passes.** Exit code `0` only when every required check ran and passed. An error, timeout or skipped required check can never produce success.
- **Expectations come from before the backup.** Digests and modes are recorded from the source, never computed from the restored files being tested.
- **Fails safely on bad input.** Absolute paths, `..` traversal and symlinks in required paths are rejected, not followed.
- **Bounded.** Backend calls get timeouts and capped output (planned).
- **Standard library only.** No third-party runtime dependencies to break or audit.
- **No secrets in output.** Credentials are passed by reference and never written to reports or logs.

Exit codes: `0` passed · `1` a required check failed · `2` the run could not complete ([ADR 0003](docs/decisions/0003-exit-code-contract.md)).

## Capability status

| Capability | Status |
|---|---|
| Manual restic file-recovery drill (clean restore; missing, changed, wrong-mode and symlink cases) | Done manually, [drill record](docs/drills/2026-11-21-file-drill.md) |
| Required-file check: regular file, no symlinks, safe paths (FR-04) | Implemented and unit-tested |
| SHA-256 content check (FR-05), mode check (FR-06), extra-file listing (FR-11) | Planned, next |
| JSON manifest and `verify` command with 0/1/2 exit codes | Planned |
| restic restore runner, timeouts, JSON report | Planned |
| systemd timer, application recovery profile | Later |

Tested environments: RHEL 10.3 (manual drill); CI on Red Hat UBI 9 (Python 3.9) and UBI 10 (Python 3.12) containers and Ubuntu (Python 3.12, 3.13). Nothing else is claimed.

## Development

```bash
git clone https://github.com/DaudCloud-sudo/rhel-recovery-verifier.git
cd rhel-recovery-verifier
python3 -m venv .venv && . .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
rhel-recovery-verifier --version
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for linting and the pull-request workflow.

## Repository layout

```text
src/rhel_recovery_verifier/   the package (cli.py entry point, checks.py file checks)
tests/                        unittest suite, synthetic data only
examples/fixture-v1/          synthetic three-file fixture + expected .sha256/.modes
docs/design/                  architecture, requirements, recovery contract
docs/decisions/               architecture decision records (ADRs)
docs/drills/                  drill procedure and dated evidence records
.github/workflows/ci.yml      lint, test matrix, package build
```

## Documentation

[Docs index](docs/README.md) · [Roadmap](docs/ROADMAP.md) · [Architecture](docs/design/ARCHITECTURE.md) · [Requirements](docs/design/REQUIREMENTS.md) · [Recovery contract](docs/design/RECOVERY-CONTRACT.md)

## Scope and limits

A passing file check proves **file recovery** for the stated contract and environment. It does not prove that an application starts, that a database is consistent, or that you can recover after losing the whole host. Those claims need separate profiles and evidence. Restoring from a repository on the same disk does not protect against losing that disk.

Related tools with overlapping features: [borgmatic consistency checks](https://torsion.org/borgmatic/reference/configuration/consistency-checks/), [resticprofile](https://creativeprojects.github.io/resticprofile/). This project focuses on an explicit, testable recovery contract with honest reporting on RHEL.

## License

[Apache License 2.0](LICENSE).
