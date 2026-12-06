# ADR 0002: Python, standard library only at runtime

- Status: Accepted
- Date: 2026-12-06

## Context

The tool runs on RHEL servers, sometimes unattended. Every runtime dependency can break an install, needs security review and may not be packaged for RHEL.

## Decision

Python ≥ 3.9 (RHEL 9 ships 3.9; RHEL 10 ships 3.12), using only the standard library: `argparse`, `json`, `hashlib`, `pathlib`/`os`/`stat`, `subprocess`, `logging`. Configuration and reports use JSON, not YAML, so no parser is needed. Tests use `unittest`. Development tools (ruff, build) are not runtime dependencies.

## Consequences

- `pip install` pulls nothing else, and a future RPM is simple.
- Some conveniences (schema validation libraries, rich CLI output) are written by hand and must be tested.
- Python 3.9 compatibility is enforced in CI using the Red Hat UBI 9 image.
