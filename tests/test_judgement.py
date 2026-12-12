from contextlib import redirect_stdout
from io import StringIO
import unittest

from harness_lab.judgement import EXAMPLE, assess, main


class JudgementTests(unittest.TestCase):
    def test_different_reasons_for_different_tasks(self):
        for changes, expected in [
            ({}, "Run a controlled trial"),
            (dict(rule="exact"), "Try a conventional script"),
            (dict(recurrence="once"), "Solve this ticket"),
            (dict(recurrence="rare"), "Keep a checklist"),
            (dict(check="ambiguous", rule="exact"), "Resolve disagreement"),
            (dict(impact="irreversible", rule="exact"), "Keep human approval"),
            (dict(impact="unknown"), "Gather evidence"),
        ]:
            title, reason, next_step = assess(**(EXAMPLE | changes))
            self.assertEqual(title, expected)
            self.assertTrue(reason and next_step)

    def test_custom_task_does_not_inherit_example_assumptions(self):
        with redirect_stdout(StringIO()) as output:
            main(["--task", "Issue refunds", "--recurrence", "recurring"])
        self.assertIn("Gather evidence", output.getvalue())
        self.assertIn("impact=unknown", output.getvalue())
        self.assertNotIn("Run a controlled trial", output.getvalue())

    def test_invalid_answers_are_rejected(self):
        with self.assertRaises(ValueError):
            assess(**(EXAMPLE | dict(check="seems fine")))
