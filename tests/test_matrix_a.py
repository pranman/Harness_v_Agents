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
