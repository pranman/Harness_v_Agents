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
