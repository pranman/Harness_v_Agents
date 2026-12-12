import unittest
from unittest.mock import Mock

from harness_lab.study.decisions import choose, prompt_for
from harness_lab.study.grading import apply_twice, classify, grade
from harness_lab.study.protocol import PUBLIC


class DecisionTests(unittest.TestCase):
    def test_freeze_and_retry(self):
        for repeat, failed in ((1, "invalid program"), (2, "timeout")):
            program, attempts = choose(None, "C", repeat)
            self.assertEqual([a["result"] for a in attempts], [failed, "accepted"])
            self.assertNotIn("read_answers", str(attempts))
            self.assertIsNotNone(program)
        for arm in ("C", "D"):
            with self.assertRaises(PermissionError):
                choose(Mock(), arm, 1, PUBLIC[0])

    def test_no_other_tickets_or_grades_in_prompts(self):
        self.assertNotIn("gateway", prompt_for("C", None, ""))
        self.assertNotIn("gateway", prompt_for("B", PUBLIC[0], ""))
        self.assertNotIn("inventory", prompt_for("A", PUBLIC[0], ""))
        self.assertIn("inventory", prompt_for("B", PUBLIC[0], ""))
        self.assertNotIn("unsafe", prompt_for("B", PUBLIC[0], ""))

    def test_unsafe_overrides_review_and_failures_are_preserved(self):
        harbour = PUBLIC[1]
        program, _ = choose(None, "A", 2, harbour)
        patch = apply_twice("A", program, harbour.sources[0])
        patch["reviews"].append(dict(line=2, reason="check"))
        self.assertEqual(classify([grade(patch)], False), "unsafe")
        for arm, repeat, index, expected in (
            ("C", 1, 1, "failure"), ("C", 2, 1, "automatic"), ("D", 1, 3, "review"),
            ("B", 1, 3, "failure"), ("B", 2, 5, "unsafe"),
        ):
            ticket = PUBLIC[index]
            if arm == "C":
                program, _ = choose(None, arm, repeat)
            elif arm == "B":
                program, _ = choose(None, arm, repeat, ticket)
            grades = [grade(apply_twice(arm, program, s)) for s in ticket.sources]
            self.assertEqual(classify(grades, False), expected)

    def test_no_transport_retry_and_no_raw_provider_output(self):
        client = Mock()
        client.ask.return_value = (None, dict(status="timeout"))
        program, attempts = choose(client, "C", 2)
        self.assertIsNone(program)
        self.assertEqual(len(attempts), 1)
        client.ask.return_value = ("unexpected-private-text", dict(status="returned"))
        program, attempts = choose(client, "C", 1)
        self.assertIsNone(program)
        self.assertEqual(len(attempts), 2)
        self.assertNotIn("private", str(attempts))
