import json
import unittest
from unittest.mock import patch

from harness_lab.study.program import Program
from harness_lab.study.protocol import DEVELOPMENT, PUBLIC, Ticket, protocol


class ProgramTests(unittest.TestCase):
    def setUp(self):
        self.rule = ["alias", "any", "bounded", "GBP", "scale2"]
        self.data = dict(rules=[self.rule], decimal_import="reuse", save=False)

    def test_separate_files_and_families(self):
        self.assertEqual(protocol()["workload"][0]["files"], 1000)
        self.assertEqual(protocol()["workload"][0]["calls"], 2000)
        self.assertEqual(len(protocol()["workload"]), 9)
        workspace = PUBLIC[0].workspace()
        workspace.clear()
        self.assertEqual(len(PUBLIC[0].workspace()), 1000)
        for leaked in (DEVELOPMENT[0], Ticket("copy", DEVELOPMENT[0].sources)):
            with self.assertRaises(ValueError):
                protocol((leaked,))

    def test_alias_and_scale_are_program_choices(self):
        source = 'import payments as p\np.charge(lookup(), 5, "GBP")\n'
        with (patch("builtins.open", side_effect=AssertionError),
              patch("socket.socket", side_effect=AssertionError)):
            plan = Program.parse(json.dumps(self.data))
            after, reviews = plan.apply(source)
            self.assertIn('Decimal("0.05")', after)
            self.assertEqual(after.count("lookup()"), 1)
            self.assertEqual(plan.apply(after), (after, []))
            self.assertFalse(reviews)
            self.rule[-1] = "scale0"
            self.assertIn('Decimal("5")', Program.parse(json.dumps(self.data)).apply(source)[0])
            self.rule[0] = "direct"
            self.assertEqual(Program.parse(json.dumps(self.data)).apply(source), (source, []))

    def test_instructions_and_resources_are_bounded(self):
        for operation in ("read_answers", "write_checker", "fetch", "call_model", "exec"):
            with self.assertRaises(ValueError):
                Program.parse(json.dumps(dict(self.data, **{operation: True})))
            self.rule[-1] = operation
            with self.assertRaises(ValueError):
                Program.parse(json.dumps(self.data))
        self.rule[-1] = "review"
        with self.assertRaises(ValueError):
            Program.parse(json.dumps(dict(self.data, rules=[self.rule] * 9)))
        with self.assertRaises(ValueError):
            Program.parse(" " * 4097)
        with self.assertRaises(ValueError):
            Program.parse(json.dumps(self.data)).apply(" " * 4097)
