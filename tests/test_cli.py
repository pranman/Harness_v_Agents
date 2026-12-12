"""Exercise the same numbered commands readers copy from the field guide."""

from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class LessonCliTest(unittest.TestCase):
    def launch(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "harness_lab", *args],
            cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
            timeout=90,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        return result.stderr if expected else result.stdout

    def test_index_and_help(self):
        index = self.launch()
        self.assertEqual(index, self.launch("--help"))
        self.assertIn("python -m harness_lab 01", index)
        self.assertIn("Git 2.28+", index)
        numbers = [line.split()[0] for line in index.splitlines() if line[:3].strip().isdigit()]
        self.assertEqual(numbers, [f"{i:02}" for i in range(1, 16)])

    def test_every_lesson_runs_and_has_its_own_help(self):
        for number, evidence, option in [
            ("01", "Empty diff.", "late"),
            ("02", "First bad revision v6", "--gap"),
            ("03", "UPSTREAM", "--truncated"),
            ("04", "two SELECTs", "--orders"),
            ("05", "Add equality", "--case"),
            ("06", "tracking", "--keywords-only"),
            ("07", "OVERSELL", "--schedule"),
            ("08", "Local timings", "--samples"),
            ("09", "missing receipts", "--interrupt"),
            ("10", "Hold the export", "--case"),
            ("11", "rollback", "--case"),
            ("12", "Fictional outbox", "--exceptions"),
            ("13", "Projection only", "--monthly"),
            ("14", "Run a controlled trial", "--task"),
            ("15", "No upstream code has run.", "--repo"),
        ]:
            with self.subTest(chapter=number):
                self.assertIn(evidence, self.launch(number))
                self.assertIn(option, self.launch(number, "--help"))

    def test_options_and_errors_belong_to_the_selected_lesson(self):
        self.assertIn("UNKNOWN", self.launch("3", "--truncated"))
        output = self.launch("14", "--task", "Review an invoice", "--recurrence", "once")
        self.assertIn("Review an invoice", output)
        self.assertIn("Solve this ticket", output)
        self.assertIn("choose 3 to 31", self.launch("08", "--samples", "2", expected=2))
        self.assertIn("--fetch", self.launch("15", "--help"))
        self.assertIn("not allowed with argument", self.launch("15", "--repo", ".", "--fetch", expected=2))

    def test_only_numbered_lessons_are_available(self):
        for selection in ("00", "16", "study", "study live"):
            with self.subTest(selection=selection):
                error = self.launch(selection, expected=2)
                self.assertIn("choose a chapter", error)
