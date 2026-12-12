"""Check the one-prompt example as a reader would receive it."""

from html import unescape
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from tools import package_database_example as sample
from tools.package_site import ASSETS


class DatabaseExampleTests(unittest.TestCase):
    def test_download_is_exactly_the_reviewed_sources_and_prompt(self):
        self.assertEqual([name for name in ASSETS if name.endswith(".zip")], ["database-reader.zip"])
        page = (sample.OUTPUT.parent / "workbench.html").read_text(encoding="utf-8")
        section = page.split('id="chapter-04"')[1].split('id="chapter-05"')[0]
        self.assertIn('href="database-reader.zip" download', section)
        self.assertIn("/tree/main/examples/database-reader", section)
        prompt = section.split('<code class="language-prompt">')[1].split("</code>")[0]
        data = sample.OUTPUT.read_bytes()
        self.assertEqual(data, sample.build())
        with ZipFile(BytesIO(data)) as archive:
            names = ("README.md", "orders.py", "test_orders.py", "test_export_harness.py", "database-prompt.txt")
            self.assertCountEqual(archive.namelist(), ["database-reader/" + name for name in names])
            for name in names:
                text = archive.read("database-reader/" + name).decode()
                self.assertEqual(text, (sample.SOURCE / name).read_text(encoding="utf-8"))
            self.assertEqual(archive.read("database-reader/database-prompt.txt").decode(), unescape(prompt))

    def test_six_tests_run_from_clean_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            with ZipFile(BytesIO(sample.build())) as archive:
                archive.extractall(tmp)
            run = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "-v"],
                cwd=Path(tmp) / "database-reader", capture_output=True, text=True, timeout=20,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("Ran 6 tests", run.stderr)
            for size in (3, 100):
                for reader, count in (("list_orders", 2), ("lookup_per_order", size + 1), ("inner_join", 1)):
                    self.assertIn(f"{reader} size={size} base=100 empty_row=1 reads={count}", run.stdout)
            self.assertEqual(run.stdout.count("Expected rejection: inner_join"), 4)
