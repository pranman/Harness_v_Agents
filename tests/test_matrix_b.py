import random
import unittest

from harness_lab import intermittent
from harness_lab.matrix import tasks_b as tasks


class MatrixCases(unittest.TestCase):
    def test_interleavings(self):
        for order in intermittent.SCHEDULES:
            for guard in (False, True):
                original = intermittent.replay(order, guarded=guard)
                self.assertEqual(tasks._reserve(1, {"A": 1, "B": 1}, order, guard),
                                 f"{''.join(original.winners)}:{original.remaining}")
        requests = {"A": 3, "B": 2, "C": 1}
        self.assertEqual(tasks._reserve(4, requests, "ABBCAC", False), "BAC:1")
        self.assertEqual(tasks._reserve(4, requests, "ABBCAC", True), "BC:1")
        self.assertEqual(tasks._reserve(4, requests, "AABBCC", False), "AC:0")
        case = tasks._race(random.Random(1), 0)
        self.assertFalse(case.check("A:0/A:0 extra"))

    def test_stable_tickets(self):
        batch = tasks.cases(735, 24)
        again = tasks.cases(735, 24)
        self.assertEqual(len({(c.task, c.tools[c.recommended]) for c in batch}), len(batch))
        self.assertEqual([(c.task, c.tools) for c in batch], [(c.task, c.tools) for c in again])
        for case in batch:
            self.assertLessEqual(len(case.task) + max(map(len, case.tools.values())), 2400)
            if case.baseline is not None:
                self.assertTrue(case.check(case.baseline))
