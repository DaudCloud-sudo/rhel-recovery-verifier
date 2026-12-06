"""File checks for the recovery contract (FR-04 so far)."""

import stat
from pathlib import Path


def required_file(payload_root: Path, relative_path: str) -> Path:
    """Return a required regular file, rejecting unsafe paths and links.

    Raise FileNotFoundError for a missing component and ValueError for an
    invalid path or unsupported file type. Other filesystem errors propagate.
    The payload root is trusted, and the restore tree must stay unchanged
    during verification.
    """
    parts = relative_path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"Invalid contract path: {relative_path!r}")

    path = payload_root
    for component in parts[:-1]:
        path = path / component
        if not stat.S_ISDIR(path.lstat().st_mode):
            raise ValueError(f"Expected a directory without following links: {path}")

    path = path / parts[-1]
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"Expected a regular file without following links: {path}")
    return path
