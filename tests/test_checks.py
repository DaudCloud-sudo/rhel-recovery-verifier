import tempfile
import unittest
from pathlib import Path

from rhel_recovery_verifier.checks import required_file


class RequiredFileTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.uploads = self.root / "uploads"
        self.uploads.mkdir()
        self.document = self.uploads / "sample.txt"
        self.document.write_text("synthetic document\n", encoding="utf-8")

    def test_accepts_regular_file(self):
        self.assertEqual(required_file(self.root, "uploads/sample.txt"), self.document)

    def test_rejects_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            required_file(self.root, "uploads/missing.txt")

    def test_rejects_directory_as_file(self):
        with self.assertRaises(ValueError):
            required_file(self.root, "uploads")

    def test_rejects_unsafe_paths(self):
        for path in ("", "/etc/passwd", "uploads/../sample.txt", "uploads//sample.txt"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                required_file(self.root, path)

    def test_rejects_file_symlink(self):
        (self.uploads / "link.txt").symlink_to(self.document)
        with self.assertRaises(ValueError):
            required_file(self.root, "uploads/link.txt")

    def test_rejects_directory_symlink(self):
        (self.root / "alias").symlink_to(self.uploads, target_is_directory=True)
        with self.assertRaises(ValueError):
            required_file(self.root, "alias/sample.txt")
