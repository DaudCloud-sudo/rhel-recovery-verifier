"""Aggregate check results and write reports."""

from __future__ import annotations

import contextlib
import json
import os
import platform
import tempfile
from collections.abc import Iterable
from pathlib import Path

from rhel_recovery_verifier import __version__
from rhel_recovery_verifier.checks import ERROR, FAILED, NOT_RUN, PASSED, CheckResult

REPORT_SCHEMA_VERSION = 1

EXIT_PASSED = 0
EXIT_FAILED = 1
EXIT_ERROR = 2

STATUS_PASSED = "passed"
STATUS_FAILED = "failed"
STATUS_ERROR = "error"

# The file profile never checks these. They are reported so that a pass is
# never read as covering them.
NOT_COVERED = {
    "owner_group": NOT_RUN,
    "acl": NOT_RUN,
    "xattr": NOT_RUN,
    "selinux_label": NOT_RUN,
    "application_recovery": NOT_RUN,
}


def overall(results: Iterable[CheckResult]) -> tuple[str, int]:
    """Return (status, exit code): 0 passed, 1 failed, 2 error.

    error beats failed; a required check that did not run without an
    accompanying failure is an error; no checks at all is an error.
    """
    statuses = [result.status for result in results]
    if not statuses or ERROR in statuses:
        return STATUS_ERROR, EXIT_ERROR
    if FAILED in statuses:
        return STATUS_FAILED, EXIT_FAILED
    if NOT_RUN in statuses or any(s != PASSED for s in statuses):
        return STATUS_ERROR, EXIT_ERROR
    return STATUS_PASSED, EXIT_PASSED


def build_report(
    *,
    manifest_path: Path,
    manifest_sha256: str,
    fixture_version: str,
    payload_root: Path,
    snapshot_id: str | None,
    results: list[CheckResult],
    extra_files: list[dict],
    warnings: list[str],
    started_at: str,
    finished_at: str,
    duration_seconds: float,
) -> dict:
    status, exit_code = overall(results)
    counts = {
        key: sum(1 for r in results if r.status == key)
        for key in (PASSED, FAILED, ERROR, NOT_RUN)
    }
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "tool": {"name": "rhel-recovery-verifier", "version": __version__},
        "scope": "file_recovery",
        "status": status,
        "exit_code": exit_code,
        "run": {
            "started_at": started_at,
            "finished_at": finished_at,
            "duration_seconds": round(duration_seconds, 6),
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "snapshot_id": snapshot_id,
        "manifest": {
            "path": str(manifest_path),
            "sha256": manifest_sha256,
            "fixture_version": fixture_version,
        },
        "payload_root": str(payload_root),
        "summary": counts,
        "checks": [result.to_dict() for result in results],
        "extra_files": extra_files,
        "warnings": warnings,
        "not_covered": dict(NOT_COVERED),
    }


def write_json_atomic(path: Path, data: dict) -> None:
    """Write JSON so readers see either the old file or the complete new one."""
    directory = path.parent
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=directory
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp_name)
        raise


def render_summary(report: dict) -> str:
    """Human-readable summary that agrees with the JSON report."""
    lines = []
    for check in report["checks"]:
        if check["status"] == PASSED:
            continue
        line = f"{check['status'].upper():8} {check['path']} [{check['check']}]"
        if check["expected"] is not None or check["actual"] is not None:
            line += f" expected={check['expected']} actual={check['actual']}"
        if check["detail"]:
            line += f" ({check['detail']})"
        lines.append(line)
    for extra in report["extra_files"]:
        lines.append(f"EXTRA    {extra['path']} ({extra['type']}, not a failure)")
    for warning in report["warnings"]:
        lines.append(f"WARNING  {warning}")
    counts = report["summary"]
    lines.append(
        f"Checks: {counts[PASSED]} passed, {counts[FAILED]} failed, "
        f"{counts[ERROR]} error, {counts[NOT_RUN]} not run"
    )
    lines.append("Not covered by the file profile: " + ", ".join(report["not_covered"]))
    lines.append(
        f"RESULT: {report['status'].upper()} (exit {report['exit_code']}) "
        f"fixture={report['manifest']['fixture_version']}"
        + (f" snapshot={report['snapshot_id']}" if report["snapshot_id"] else "")
    )
    return "\n".join(lines)
