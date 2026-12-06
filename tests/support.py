"""Shared helpers for building synthetic fixtures in tests."""

import hashlib
import os
import tempfile
import unittest
from pathlib import Path

FIXTURE = {
    "config/app.conf": (b"service=documents\n", 0o640),
    "data/records.csv": (b"id,title\n1,Synthetic invoice\n", 0o644),
    "uploads/sample.txt": (b"Synthetic document for the recovery drill.\n", 0o644),
}

IS_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_tree(root: Path, files=FIXTURE) -> None:
    for rel, (data, mode) in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)


def manifest_dict(files=FIXTURE, fixture_version="test-v1") -> dict:
    return {
        "schema_version": 1,
        "fixture_version": fixture_version,
        "files": [
            {"path": rel, "sha256": digest(data), "mode": f"{mode:04o}"}
            for rel, (data, mode) in files.items()
        ],
    }


class TempDirTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name)
