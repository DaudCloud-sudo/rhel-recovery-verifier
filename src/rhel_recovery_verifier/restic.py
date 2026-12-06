"""Read-only restic adapter: version, snapshot lookup and restore.

Every call passes --no-lock, so a drill never writes to the repository.
Calls run without a terminal (no password prompts), in their own process
group, with a hard timeout and a bounded tail of captured output.
Credentials are passed through restic's own options/environment and are
never logged.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass, field

OUTPUT_TAIL_BYTES = 8 * 1024
KILL_GRACE_SECONDS = 5

# restic's documented exit codes (restic >= 0.17, "Scripting" docs).
EXIT_MEANINGS = {
    10: "repository does not exist",
    11: "failed to lock repository",
    12: "wrong password or no key found",
    130: "interrupted",
}


class ResticError(Exception):
    """A restic call failed, timed out or returned unusable output."""

    def __init__(self, message: str, result: CommandResult | None = None):
        super().__init__(message)
        self.result = result


@dataclass
class CommandResult:
    args: list[str]
    returncode: int | None
    duration_seconds: float
    timed_out: bool = False
    stdout: str = ""
    stderr_tail: str = ""

    @property
    def ok(self) -> bool:
        return not self.timed_out and self.returncode == 0

    def describe(self) -> str:
        if self.timed_out:
            return f"timed out after {self.duration_seconds:.1f}s"
        meaning = EXIT_MEANINGS.get(self.returncode or 0)
        text = f"restic exit {self.returncode}"
        if meaning:
            text += f" ({meaning})"
        last = _last_line(self.stderr_tail)
        return f"{text}: {last}" if last else text

    def to_dict(self) -> dict:
        return {
            "command": self.args,
            "exit_code": self.returncode,
            "timed_out": self.timed_out,
            "duration_seconds": round(self.duration_seconds, 3),
            "stderr_tail": self.stderr_tail,
        }


@dataclass
class Snapshot:
    id: str
    short_id: str
    time: str
    hostname: str
    paths: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "short_id": self.short_id,
            "time": self.time,
            "hostname": self.hostname,
            "paths": self.paths,
        }


def _last_line(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return ""
    last = lines[-1]
    try:  # restic --json reports errors as JSON objects
        message = json.loads(last).get("message")
    except (ValueError, AttributeError):
        return last
    return str(message) if message else last


def redact_repository(repository: str | None) -> str | None:
    """Hide user:password@ in repository URLs (rest:, s3:, sftp: ...)."""
    if repository is None:
        return None
    return re.sub(r"(?<=://)[^/@\s]+@", "***@", repository)


def _read_tail(handle, limit: int) -> str:
    handle.seek(0, os.SEEK_END)
    size = handle.tell()
    handle.seek(max(0, size - limit))
    data = handle.read()
    text = data.decode("utf-8", errors="replace")
    return ("…" + text) if size > limit else text


class Restic:
    def __init__(
        self,
        binary: str = "restic",
        repository: str | None = None,
        password_file: str | None = None,
    ):
        self.binary = binary
        self.repository = repository
        self.password_file = password_file

    def _base_args(self) -> list[str]:
        args = [self.binary, "--no-lock"]
        if self.repository is not None:
            args += ["--repo", self.repository]
        if self.password_file is not None:
            args += ["--password-file", self.password_file]
        return args

    def _public_args(self, args: list[str]) -> list[str]:
        """Command as recorded in reports: repository URL redacted."""
        shown = list(args)
        if "--repo" in shown:
            index = shown.index("--repo") + 1
            shown[index] = redact_repository(shown[index]) or ""
        return shown

    def run(
        self, extra: list[str], timeout: float, capture_stdout: bool = False
    ) -> CommandResult:
        args = self._base_args() + extra
        start = time.monotonic()
        with tempfile.TemporaryFile() as err, tempfile.TemporaryFile() as out:
            try:
                process = subprocess.Popen(
                    args,
                    stdin=subprocess.DEVNULL,
                    stdout=out,
                    stderr=err,
                    start_new_session=True,
                )
            except OSError as exc:
                raise ResticError(f"cannot run {self.binary}: {exc}") from None
            timed_out = False
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                _terminate_group(process)
            except BaseException:
                # restic runs in its own session, so Ctrl+C or a signal only
                # reaches us: stop restic too instead of leaving it running.
                _terminate_group(process)
                raise
            duration = time.monotonic() - start
            stdout = ""
            if capture_stdout and not timed_out:
                out.seek(0)
                stdout = out.read().decode("utf-8", errors="replace")
            return CommandResult(
                args=self._public_args(args),
                returncode=None if timed_out else process.returncode,
                duration_seconds=duration,
                timed_out=timed_out,
                stdout=stdout,
                stderr_tail=_read_tail(err, OUTPUT_TAIL_BYTES),
            )

    def version(self, timeout: float) -> str:
        result = self.run(["version"], timeout, capture_stdout=True)
        if not result.ok:
            raise ResticError(f"restic version: {result.describe()}", result)
        return result.stdout.strip().splitlines()[0] if result.stdout.strip() else ""

    def snapshot(self, ref: str, timeout: float) -> tuple[Snapshot, CommandResult]:
        """Resolve a snapshot ID, prefix or 'latest' to exactly one snapshot."""
        result = self.run(["snapshots", "--json", ref], timeout, capture_stdout=True)
        if not result.ok:
            raise ResticError(f"snapshot lookup: {result.describe()}", result)
        try:
            data = json.loads(result.stdout)
        except ValueError:
            raise ResticError(
                "snapshot lookup: restic returned invalid JSON", result
            ) from None
        if not isinstance(data, list) or len(data) != 1:
            count = len(data) if isinstance(data, list) else "unexpected"
            raise ResticError(
                f"snapshot lookup: expected exactly one snapshot for {ref!r}, "
                f"got {count}",
                result,
            )
        item = data[0]
        try:
            snap = Snapshot(
                id=str(item["id"]),
                short_id=str(item.get("short_id") or item["id"][:8]),
                time=str(item.get("time", "")),
                hostname=str(item.get("hostname", "")),
                paths=[str(p) for p in item.get("paths", [])],
            )
        except (KeyError, TypeError):
            raise ResticError(
                "snapshot lookup: unexpected JSON structure", result
            ) from None
        return snap, result

    def restore(self, snapshot_id: str, target: str, timeout: float) -> CommandResult:
        result = self.run(
            ["restore", "--quiet", snapshot_id, "--target", target], timeout
        )
        if not result.ok:
            raise ResticError(f"restore: {result.describe()}", result)
        return result


def _terminate_group(process: subprocess.Popen) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            return
        try:
            process.wait(timeout=KILL_GRACE_SECONDS)
            return
        except subprocess.TimeoutExpired:
            continue
