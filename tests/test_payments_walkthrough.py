import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


BOOTSTRAP = """
import runpy, sys
def offline(event, args):
    if event.startswith("socket."):
        raise RuntimeError("demo tried to use the network")
sys.addaudithook(offline)
sys.path.insert(0, ".")
runpy.run_module("harness_lab.payments", run_name="__main__")
"""


class WalkthroughTest(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        package = Path("harness_lab/payments")
        shutil.copytree(Path(__file__).resolve().parents[1] / package, self.root / package,
                        ignore=shutil.ignore_patterns("__pycache__"))
        self.folder = self.root / ".payments-lab"

    def command(self, *args, expected=0):
        env = {key: os.environ[key] for key in ("SYSTEMROOT", "TEMP", "TMP") if key in os.environ}
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", BOOTSTRAP, *args],
            cwd=self.root, env=env, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_demo_is_disposable(self):
        demo = self.command()
        self.assertIn("charge count changed from 2 to 3", demo)
        self.assertEqual(demo.count("PASS supported edits"), 2)
        self.assertTrue(demo.strip().endswith("Empty diff."))
        self.assertFalse(self.folder.exists())

    def test_interactive_steps(self):
        initial = self.command("start")
        self.command("bad")
        self.assertIn("after/checkout.py", self.command("diff"))
        self.assertIn("UNSAFE", self.command("check", expected=1))
        self.assertEqual(self.command("reset"), initial)
        self.assertIn("REVIEW exceptions.py:13", self.command("migrate"))
        self.assertIn("PASS", self.command("check"))
        self.assertIn("Empty diff.", self.command("migrate"))
        path = self.folder / "checkout.py"
        correct = path.read_text(encoding="utf-8")
        path.write_text(correct.replace("0.05", "0.50"), encoding="utf-8")
        self.assertIn("charge 2 expected", self.command("check", expected=1))
        path.write_text(correct + "lookup()\n", encoding="utf-8")
        self.assertIn("lookups changed from 1 to 2", self.command("check", expected=1))
        path.write_text(correct, encoding="utf-8")
        self.command("late")
        self.assertIn("INCOMPLETE late.py", self.command("check", expected=1))
        migrated = self.command("migrate")
        self.assertIn('Decimal("0.01")', migrated)
        self.assertNotIn("after/checkout.py", migrated)
        self.assertIn("PASS", self.command("check"))
        self.assertIn("Empty diff.", self.command("migrate"))
        self.assertEqual(self.command("reset"), initial)
        self.assertFalse((self.folder / "late.py").exists())

    def test_refuse_to_overwrite_an_unmanaged_folder(self):
        self.folder.mkdir()
        source = self.folder / "checkout.py"
        source.write_text("other work", encoding="utf-8")
        self.command("start", expected=2)
        self.command("reset", expected=2)
        self.assertEqual(source.read_text(encoding="utf-8"), "other work")
