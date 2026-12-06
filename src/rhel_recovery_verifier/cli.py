"""Command-line entry point.

Exit codes follow docs/decisions/0003-exit-code-contract.md:
0 = every required check passed, 1 = a required check failed,
2 = the run could not complete (including invalid usage).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from rhel_recovery_verifier import __version__

EXIT_PASSED = 0
EXIT_FAILED = 1
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rhel-recovery-verifier",
        description=(
            "Verify that a restored backup meets a declared recovery contract. "
            "No verification command is available yet; see docs/ROADMAP.md."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(argv)
    # No subcommands exist yet. Never report success for a run that checked
    # nothing: an empty invocation is a usage error.
    parser.print_usage(sys.stderr)
    print(
        f"{parser.prog}: error: no command given (none are implemented yet)",
        file=sys.stderr,
    )
    return EXIT_ERROR


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
