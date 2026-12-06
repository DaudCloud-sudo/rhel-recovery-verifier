import contextlib
import io
import subprocess
import sys
import unittest

from rhel_recovery_verifier import __version__
from rhel_recovery_verifier.cli import EXIT_ERROR, main


class CliTests(unittest.TestCase):
    def test_version(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as ctx:
            main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn(__version__, out.getvalue())

    def test_no_command_is_an_error_not_a_pass(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(main([]), EXIT_ERROR)
        self.assertIn("no command given", err.getvalue())

    def test_unknown_option_exits_2(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            main(["--no-such-option"])
        self.assertEqual(ctx.exception.code, EXIT_ERROR)

    def test_module_entry_point(self):
        result = subprocess.run(
            [sys.executable, "-m", "rhel_recovery_verifier", "--version"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(__version__, result.stdout)


if __name__ == "__main__":
    unittest.main()
