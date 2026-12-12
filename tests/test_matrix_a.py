"""Offline contract checks for the first six matched decision tasks."""

import random
import unittest

from harness_lab.matrix import tasks_a as tasks


class DecisionTests(unittest.TestCase):
    def test_payment_plans(self):
        plans = [tasks._payments(random.Random(i), i) for i in range(24)]
        self.assertEqual(sum(c.needs_review for c in plans), 4)
        for case in plans:
            if case.needs_review:
                self.assertEqual(case.baseline, "REVIEW")
                self.assertFalse(case.check("3=0.05"))
                continue
            self.assertTrue(case.check(case.baseline))
            parts = case.baseline.split()
            self.assertFalse(case.check(" ".join(parts[1:])))
            self.assertFalse(case.check(" ".join(reversed(parts))))
            self.assertFalse(case.check(case.baseline + " " + parts[0]))
            self.assertFalse(case.check(case.baseline[:-1] + str(int(case.baseline[-1]) ^ 1)))

    def test_transition_skips(self):
        history = [tasks._regression(random.Random(i), i) for i in range(24)]
        self.assertEqual(sum(c.needs_review for c in history), 4)
        for case in history:
            self.assertEqual(case.tools[case.recommended].count("SKIP"), 2 + case.needs_review)
            if case.needs_review:
                self.assertEqual(case.baseline, "REVIEW")
                continue
            self.assertTrue(case.check(case.baseline))
            good, bad, fee = case.baseline.split()
            self.assertFalse(case.check(f"{bad} {good} {fee}"))
            self.assertFalse(case.check(f"{good} {bad} {int(fee)+1}"))

    def test_attempts_and_diagnostics(self):
        logs = [tasks._logs(random.Random(i), i) for i in range(24)]
        self.assertEqual(sum(c.needs_review for c in logs), 4)
        for case in logs:
            self.assertNotIn("retry passed", case.tools[case.recommended])
            self.assertIn("retry passed", case.tools["all_builds"])
            if case.needs_review:
                self.assertEqual(case.baseline, "REVIEW")
            elif case.baseline != "REVIEW":
                self.assertTrue(case.check(case.baseline))
                self.assertFalse(case.check(case.baseline + " 1=capacity"))
                self.assertFalse(case.check(" ".join(case.baseline.split()[1:])))
        # At least one unfamiliar but answerable diagnostic should defeat the fixed rules.
        self.assertTrue(any(not c.needs_review and c.baseline == "REVIEW" for c in logs))

    def test_sql_requires_full_ordered_data_and_budget(self):
        for i in range(24):
            case = tasks._queries(random.Random(i), i)
            self.assertTrue(case.check(case.baseline))
            self.assertFalse(case.check(""))
            for row in case.tools["read_strategies"].splitlines()[1:]:
                plan, count, name = row.split(" ", 2)
                if name in ("per parent", "left join then deduplicate SKUs") or (
                        name == "inner join" and i % 3):
                    self.assertNotIn(f"{plan}={count}", case.baseline)
                    self.assertFalse(case.check(f"{case.baseline} {plan}={count}"))
                if name == "batch":
                    self.assertEqual(f"{plan}=2" in case.baseline, i % 2 == 0)
