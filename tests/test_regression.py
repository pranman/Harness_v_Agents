import contextlib
import io
import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from harness_lab.regression.__main__ import PROBE, checkout, investigate


class RegressionTest(unittest.TestCase):
    def test_bisect_handles_unavailable_revisions(self):
        for gap, suspects in [(False, [6]), (True, [5, 6])]:
            with self.subTest(gap=gap), TemporaryDirectory(prefix="shop lab ") as tmp:
                root = Path(tmp)
                with contextlib.redirect_stdout(io.StringIO()) as output, patch.dict(
                        os.environ, {"GIT_DIR": str(root / "outside")}):
                    self.assertEqual(investigate(root, gap=gap), suspects)
                self.assertFalse((root / "outside").exists())
                self.assertTrue((root / "shop" / ".git").is_dir())
                self.assertIn("SKIP", output.getvalue())
                self.assertIn("INCONCLUSIVE" if gap else "First bad revision v6", output.getvalue())

    def test_probe_distinguishes_four_exit_statuses(self):
        with TemporaryDirectory() as tmp:
            for code, source in [(0, checkout(1, 4)), (1, checkout(7, 4)),
                                 (125, checkout(4, 4)), (128, "raise RuntimeError()")]:
                with self.subTest(expected=code):
                    Path(tmp, "checkout.py").write_text(source, encoding="utf-8")
                    result = subprocess.run(PROBE, cwd=tmp, capture_output=True, timeout=15)
                    self.assertEqual(result.returncode, code, result.stderr)
