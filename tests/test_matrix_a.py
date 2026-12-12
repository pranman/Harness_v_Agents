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

    def test_minimum_suite_with_ties_and_correct_expectations(self):
        sizes = set()
        for i in range(24):
            case = tasks._mutations(random.Random(i), i)
            tests = case.baseline.split()
            sizes.add(len(tests))
            self.assertTrue(case.check(" ".join(reversed(tests))))
            self.assertFalse(case.check(" ".join(tests[1:])))
            self.assertFalse(case.check(case.baseline + " " + tests[0]))
            self.assertFalse(case.check(case.baseline.replace("=0", "=1")))
            if i == 0:
                # Both just-above-threshold baskets catch double deduction here.
                ids = [s.split()[0] for s in case.tools["offered_baskets"].splitlines()[1:]]
                self.assertTrue(any(case.check(case.baseline.replace(test, f"{key}=0"))
                                    for test in tests for key in ids if not test.startswith(key)))
        self.assertEqual(sizes, {2, 3, 4})

    def test_api_replays_and_different_failure_modes(self):
        for i in range(24):
            case = tasks._api(random.Random(i), i)
            self.assertTrue(case.check(case.baseline))
            self.assertIn(".0", case.tools["caller_replays"])
            self.assertIn("ValueError", case.tools["caller_replays"])
            for label in ("bind", "raise", "change"):
                self.assertIn("=" + label, case.baseline)
                self.assertFalse(case.check(case.baseline.replace(label, "ok")))

    def test_six_matched_decision_families(self):
        def evidence(cases):
            return [(c.task, c.tools, c.recommended, c.baseline, c.needs_review) for c in cases]

        first = tasks.cases(117, 24)
        self.assertEqual(len(first), 144)
        self.assertEqual(len({(c.task, c.tools[c.recommended]) for c in first}), 144)
        self.assertEqual(evidence(first), evidence(tasks.cases(117, 24)))
        self.assertEqual(evidence([c for c in first if c.index < 6]), evidence(tasks.cases(117, 6)))
        for c in first:
            self.assertFalse(c.check(""))
            self.assertFalse(c.check(c.baseline + " EXTRA"))
            self.assertTrue(1 < len(c.tools) <= 3)
            for name, observation in c.tools.items():
                self.assertRegex(name, r"^[a-z0-9_]+$")
                self.assertTrue(observation)
                self.assertLess(len(c.task + observation), 2400)
