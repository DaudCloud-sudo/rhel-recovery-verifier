"""Command-line entry point.

Exit codes:
0 = every required check passed, 1 = a required check failed,
2 = the run could not complete (including invalid usage).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from rhel_recovery_verifier import __version__
from rhel_recovery_verifier.checks import list_extra_files, verify_entry
from rhel_recovery_verifier.drill import run_drill
from rhel_recovery_verifier.manifest import (
    ManifestError,
    create_manifest,
    load_manifest,
)
from rhel_recovery_verifier.report import (
    EXIT_ERROR,
    EXIT_FAILED,
    EXIT_PASSED,
    STATUS_ERROR,
    build_report,
    render_summary,
    write_json_atomic,
)
from rhel_recovery_verifier.restic import Restic

__all__ = ["EXIT_ERROR", "EXIT_FAILED", "EXIT_PASSED", "main"]

_SNAPSHOT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class UsageError(Exception):
    """Invalid arguments detected after parsing."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def _require_directory(path: Path, label: str) -> None:
    if not path.is_dir():
        raise UsageError(f"{label} is not a directory: {path}")


def _cmd_create_manifest(args: argparse.Namespace) -> int:
    source = Path(args.source)
    output = Path(args.output)
    _require_directory(source, "--source")
    if _is_within(output, source):
        raise UsageError("--output must be outside the source tree")
    if output.exists() and not args.force:
        raise UsageError(f"{output} exists; use --force to replace it")
    data = create_manifest(source, list(args.paths), args.fixture_version)
    write_json_atomic(output, data)
    print(f"Wrote manifest for {len(data['files'])} file(s) to {output}")
    return EXIT_PASSED


def _cmd_verify(args: argparse.Namespace) -> int:
    started_at = _now()
    start = time.monotonic()
    root = Path(args.root)
    manifest_path = Path(args.manifest)
    report_path = Path(args.report) if args.report else None

    _require_directory(root, "--root")
    if _is_within(manifest_path, root):
        raise UsageError(
            "--manifest must be outside --root: expectations stored in the "
            "restored tree cannot be trusted"
        )
    if report_path is not None and _is_within(report_path, root):
        raise UsageError("--report must be outside --root (never write there)")
    if args.snapshot_id is not None and not _SNAPSHOT_RE.match(args.snapshot_id):
        raise UsageError("--snapshot-id contains unsupported characters")

    manifest, manifest_sha256 = load_manifest(manifest_path)

    results = []
    for entry in manifest.entries:
        results.extend(verify_entry(root, entry))
    extras, warnings = list_extra_files(root, manifest.paths)

    report = build_report(
        manifest_path=manifest_path,
        manifest_sha256=manifest_sha256,
        fixture_version=manifest.fixture_version,
        payload_root=root,
        snapshot_id=args.snapshot_id,
        results=results,
        extra_files=extras,
        warnings=warnings,
        started_at=started_at,
        finished_at=_now(),
        duration_seconds=time.monotonic() - start,
    )

    return _emit(report, report_path, args.format)


def _emit(report: dict, report_path: Path | None, fmt: str) -> int:
    """Write the report (if requested), print it and return the exit code."""
    if report_path is not None:
        try:
            write_json_atomic(report_path, report)
        except OSError as exc:
            # The run is incomplete without its report. Make the
            # printed result say so instead of showing the checks' verdict.
            message = f"could not write report {report_path}: {exc}"
            report["status"] = STATUS_ERROR
            report["exit_code"] = EXIT_ERROR
            report["warnings"].append(message)
            print(f"rhel-recovery-verifier: error: {message}", file=sys.stderr)

    if fmt == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_summary(report))
    return report["exit_code"]


def _cmd_drill(args: argparse.Namespace) -> int:
    started_at = _now()
    start = time.monotonic()
    if not _SNAPSHOT_RE.match(args.snapshot):
        raise UsageError("--snapshot must be a snapshot ID, ID prefix or 'latest'")
    if args.timeout <= 0:
        raise UsageError("--timeout must be greater than 0")
    manifest_path = Path(args.manifest)
    manifest, manifest_sha256 = load_manifest(manifest_path)

    restic = Restic(args.restic, args.repo, args.password_file)
    outcome = run_drill(
        restic=restic,
        manifest=manifest,
        snapshot_ref=args.snapshot,
        workdir=Path(args.workdir),
        timeout=args.timeout,
        payload_subdir=args.payload_subdir,
        cleanup=args.cleanup,
    )
    report = build_report(
        manifest_path=manifest_path,
        manifest_sha256=manifest_sha256,
        fixture_version=manifest.fixture_version,
        payload_root=outcome.payload_root,
        snapshot_id=(outcome.snapshot or {}).get("id"),
        results=outcome.results,
        extra_files=outcome.extra_files,
        warnings=outcome.warnings,
        started_at=started_at,
        finished_at=_now(),
        duration_seconds=time.monotonic() - start,
        error=outcome.error,
        drill=outcome.drill_section(restic, args.snapshot),
    )
    if args.report:
        report_path = Path(args.report)
    elif outcome.run_dir is not None:
        report_path = outcome.run_dir / "report.json"
    else:
        report_path = None
    return _emit(report, report_path, args.format)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rhel-recovery-verifier",
        description="Verify that a restored backup meets a declared recovery contract.",
        epilog="Exit codes: 0 passed, 1 a required check failed, 2 run incomplete.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    create = sub.add_parser(
        "create-manifest",
        help="record expected digests and modes from the SOURCE before backup",
        description=(
            "Record expected SHA-256 digests and modes from the source tree. "
            "Run this before the backup, never against restored files."
        ),
    )
    create.add_argument("--source", required=True, help="source directory")
    create.add_argument(
        "--fixture-version", required=True, help="label for this dataset version"
    )
    create.add_argument("-o", "--output", required=True, help="manifest file to write")
    create.add_argument(
        "--force", action="store_true", help="replace an existing output file"
    )
    create.add_argument(
        "paths", nargs="+", metavar="PATH", help="required file, relative to source"
    )
    create.set_defaults(func=_cmd_create_manifest)

    verify = sub.add_parser(
        "verify",
        help="check a restored tree against a manifest",
        description="Check a restored tree against a manifest. Read-only.",
    )
    verify.add_argument("--manifest", required=True, help="manifest JSON file")
    verify.add_argument(
        "--root", required=True, help="restored payload root to check (read-only)"
    )
    verify.add_argument("--report", help="also write the JSON report to this file")
    verify.add_argument(
        "--snapshot-id", help="backup snapshot ID to record in the report"
    )
    verify.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="stdout format (default: text)",
    )
    verify.set_defaults(func=_cmd_verify)

    drill = sub.add_parser(
        "drill",
        help="restore a restic snapshot into a fresh directory and verify it",
        description=(
            "Resolve a restic snapshot, restore it into a new directory under "
            "--workdir (read-only towards the repository: --no-lock), then "
            "verify it against the manifest. The report defaults to "
            "<run dir>/report.json. Repository and password can also come from "
            "RESTIC_REPOSITORY / RESTIC_PASSWORD_FILE and related variables."
        ),
    )
    drill.add_argument("--manifest", required=True, help="manifest JSON file")
    drill.add_argument(
        "--snapshot", required=True, help="snapshot ID, ID prefix or 'latest'"
    )
    drill.add_argument(
        "--workdir",
        required=True,
        help="existing directory; each run gets a new subdirectory in it",
    )
    drill.add_argument("--repo", help="restic repository (else RESTIC_REPOSITORY)")
    drill.add_argument("--password-file", help="restic password file")
    drill.add_argument(
        "--payload-subdir",
        help="restored directory to verify, relative to the restore target "
        "(default: detected from the snapshot path)",
    )
    drill.add_argument(
        "--timeout",
        type=float,
        default=3600.0,
        help="restore timeout in seconds (default: 3600)",
    )
    drill.add_argument("--restic", default="restic", help="restic binary")
    drill.add_argument("--report", help="JSON report path")
    drill.add_argument(
        "--cleanup",
        action="store_true",
        help="delete the restored files after verification (keeps the report)",
    )
    drill.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="stdout format (default: text)",
    )
    drill.set_defaults(func=_cmd_drill)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        # Never report success for a run that checked nothing.
        parser.print_usage(sys.stderr)
        print(f"{parser.prog}: error: no command given", file=sys.stderr)
        return EXIT_ERROR
    try:
        return args.func(args)
    except (UsageError, ManifestError) as exc:
        print(f"{parser.prog}: error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except OSError as exc:
        print(f"{parser.prog}: error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except Exception as exc:  # never let an unexpected failure look like a pass
        print(
            f"{parser.prog}: internal error: {type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return EXIT_ERROR


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
