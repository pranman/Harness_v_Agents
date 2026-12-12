"""Check the fixed development audit without any model answers or grading calls."""

from collections import Counter
import json
import unittest
from unittest.mock import patch

from repair_lab import compat
from tools import audit_quote_checks as audit


class QuoteAuditTests(unittest.TestCase):
    def test_one_occurrence_including_repeated_inputs(self):
        expr = ["if", "enabled", ["+", "x", "x"], 1]
        self.assertEqual(list(audit.edits(expr, ("x", "y"))), [
            ["if", "enabled", 1, ["+", "x", "x"]],
            ["if", "enabled", ["-", "x", "x"], 1],
            ["if", "enabled", ["+", "y", "x"], 1],
            ["if", "enabled", ["+", "x", "y"], 1],
            ["if", "enabled", ["+", "x", "x"], 0],
            ["if", "enabled", ["+", "x", "x"], 2],
        ])
        self.assertEqual(list(audit.edits(0, ("x", "y"))), [])

    def test_exclusions_compare_behaviour_instead_of_syntax(self):
        ticket = compat.PRACTICE
        reference = json.loads(compat.demo(ticket))["price"]
        # On integer inputs, >= 11 is the same deliberate defect as > 10.
        strict = json.loads(compat.demo(ticket).replace('">=","weight",10',
                                                        '">=","weight",11'))["price"]
        choices = [["+", reference, 0], strict, ["+", reference, 1], ["+", 1, reference]]
        with patch.object(audit, "edits", return_value=choices):
            counts, example = audit.audit_ticket(ticket)
        self.assertEqual(counts, Counter(generated=4, equivalent=1, known=1,
                                         original=1, duplicate=1))
        self.assertIsNone(example)

    def test_registered_population_and_first_missed_fault(self):
        self.assertEqual((audit.SEED, audit.COUNT, len(set(audit.INPUTS))),
                         (64102948537, 48, 3200))
        with patch.object(compat, "_scoring", side_effect=AssertionError("grading call")):
            rows, (ticket, plan, call, expected, actual) = audit.audit()
        for family, counts in rows.items():
            self.assertEqual(counts["generated"], sum(counts.values()) - counts["generated"])
        self.assertEqual([rows[key]["missed"] for key in ("tier", "cap", "rebate", "excess")],
                         [0, 16, 1, 0])
        self.assertEqual(rows["total"], Counter(generated=1080, known=48, duplicate=12,
                                                original=348, extra=655, missed=17))
        self.assertEqual((ticket.index, ticket.family), (1, "cap"))
        self.assertEqual(plan, compat.demo(ticket).replace('8,"area"', '7,"area"'))
        self.assertTrue(compat.assess(ticket, plan).passed)
        self.assertEqual((str(call), expected, actual), ("quote(10, 6, express=True)", 1198, 1192))
        reference, _ = compat._adapter(ticket, compat.demo(ticket))
        self.assertEqual(reference(call), expected)
