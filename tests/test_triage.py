"""Development cases only. No calls, sample seed or evaluation outputs."""

from collections import Counter
import unittest

from harness_lab.triage.exercise import Case, EXAMPLE, GAP, grade
from harness_lab.triage.views import Ticket, decode, local_rules, lookup, prompt, starting_view
from harness_lab.triage.workload import GROUPS, sample, vocabulary


PAIR = Case("dev", Ticket("10", (
    "10 test@1 ERROR - type mismatch in result",
    "10 zip@1 ERROR - disk full",
    "10 report@1 ERROR test@1,zip@1 no file",
    "10 publish@1 ERROR report@1,test@1 no report",
)), ((1, "invalid"), (2, "capacity")))


class TriageTests(unittest.TestCase):
    def test_public_replication(self):
        cases = sample(303)
        self.assertEqual(cases, sample(303))
        self.assertEqual(len({c.ticket.log for _, c in cases}), 48)
        counts = Counter((c.group, order) for order, c in cases)
        self.assertEqual(counts, {(g, o): 6 for g in GROUPS for o in ("AB", "BA")})
        for _, case in cases:
            count = {"double": 2, "truncated": 0}.get(case.group, 1)
            self.assertEqual(len(case.expected or ()), count)
            self.assertIn(grade(case.expected, local_rules(case.ticket)), {"review", "diagnosed"})
        for bad in ("[]", "{}", '{"capacity":"none"}'):
            with self.assertRaises(ValueError):
                vocabulary(bad)

    def test_views(self):
        def ids(arm):
            return [int(line.split()[0]) for line in starting_view(EXAMPLE.ticket, arm).splitlines()
                    if not line.startswith("OK attempts")]

        self.assertEqual(ids("A"), [1, 4, 5, 6, 8])
        self.assertEqual(ids("B"), [3, 4, 6, 8])
        self.assertIn("cache@2 schema@2", starting_view(EXAMPLE.ticket, "A"))
        for extra in (None, "test"):
            self.assertEqual(prompt(EXAMPLE.ticket, "view", extra), prompt(GAP.ticket, "view", extra))

    def test_tools(self):
        ticket = EXAMPLE.ticket
        self.assertEqual(len(lookup(ticket, "all").splitlines()), 8)
        self.assertEqual(len(lookup(ticket, "build").splitlines()), 7)
        self.assertEqual(len(lookup(ticket, "schema@1").splitlines()), 3)
        self.assertEqual(lookup(ticket, ".*"), "")
        for invalid in ("", None, 0, "x" * 65):
            with self.assertRaises(ValueError):
                lookup(ticket, invalid)
        self.assertIsNone(decode('{"review":true,"review":false}'))

    def test_fixed_rules_and_grades(self):
        for case, expected in ((EXAMPLE, "diagnosed"), (GAP, "review"), (PAIR, "diagnosed")):
            self.assertEqual(grade(case.expected, local_rules(case.ticket)), expected)
        self.assertEqual(grade(PAIR.expected, {"causes": [[2, "capacity"], [1, "invalid"]]}), "diagnosed")
        for bad in ([[1, "invalid"]], [[1, "invalid"]] * 2, [[3, "missing"]], [[1, "missing"], [2, "capacity"]]):
            self.assertEqual(grade(PAIR.expected, {"causes": bad}), "wrong")
        self.assertEqual(grade(None, {"causes": [[3, "missing"]]}), "guess")
        self.assertEqual(grade(PAIR.expected, {"review": True}), "unnecessary")
        for malformed in ({"review": 1}, {"causes": [[True, "invalid"]]}, {"causes": []},
                          {"causes": [], "review": True}, {"lookup": "all"}, {}, None):
            self.assertEqual(grade(None, malformed), "failure")
