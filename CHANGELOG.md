# Changelog

All notable changes are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Installable Python package `rhel_recovery_verifier` (src layout, `pyproject.toml`) with a `rhel-recovery-verifier` console command. Only `--version` exists so far; any other invocation exits 2.
- `checks.required_file`: requires a regular file at a safe relative path and rejects absolute paths, `..`, empty components and symlinks at any level (FR-04).
- Synthetic example fixture `examples/fixture-v1` with expected SHA-256 digests and modes.
- CI: ruff lint and format check; unittest on Python 3.12 and 3.13 (Ubuntu) and in Red Hat UBI 9 (Python 3.9) and UBI 10 (Python 3.12) containers; package build.
- Apache-2.0 license, contributing guide, security policy, ADRs 0001–0003.
- Design docs: architecture, requirements (FR/NFR with status), recovery contract, roadmap.
- Drill record for the 21 November 2026 manual restic file-recovery rehearsal.
