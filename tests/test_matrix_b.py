import random
import unittest

from harness_lab import deployment, intermittent, recurrence
from harness_lab.matrix import tasks_b as tasks


class MatrixCases(unittest.TestCase):
    def test_click_history(self):
        files, flags = tasks._click()
        self.assertTrue(files.check("80efdf6/262bdf0"))
        self.assertTrue(flags.check("4fd2fea/884af5c"))
        self.assertFalse(files.check("262bdf0/fd183b2"))
        self.assertFalse(flags.check("884af5c/4fd2fea"))
        self.assertEqual([c.index for c in tasks.cases(1, 6) if c.chapter == "15"], [0, 1])

    def test_only_queued_events_count(self):
        first, resend = recurrence.FIRST, recurrence.RESEND
        trace = [resend, first, resend, resend, recurrence.Event(first.key, "B10"),
                 recurrence.Event("new", "A17"), first]
        case = tasks._deliveries(0, trace)
        self.assertTrue(case.check("RQQSRRS"))
        self.assertFalse(case.check("RQRSRRS"))

    def test_restore_drills(self):
        old = deployment.PREVIOUS
        bad = deployment.CANDIDATE
        good = deployment.Release("v2", False)
        partial = deployment.Release("v1", True)
        for stages, verdict in [([old, good, bad], "K"), ([old, bad, old], "R"),
                                ([bad, good, old], "B"), ([old, bad, partial], "H"),
                                ([old, bad, good], "H")]:
            self.assertEqual(tasks._gate([[100], [100, 150]], stages), verdict)

    def test_all_discrepancies(self):
        orders = [("A", 1), ("A", 1), ("B", 2), ("C", 3), ("D", 5)]
        export = [("A", 1), ("B", 3), ("A", 1), ("C", 2), ("E", 0)]
        case = tasks._settlements(0, orders, export)
        self.assertTrue(case.check("A,B,C,D,E"))
        self.assertFalse(case.check("B,C,D,E"))
        self.assertTrue(tasks._settlements(1, orders[2:], orders[:1:-1]).check("OK"))

    def test_checkpoint_durability(self):
        source = [(2, 0), (5, 7), (14, 7), (17, 901), (32, 2)]
        self.assertEqual(tasks._restart(source, 2, 3, True)[2], "0/32")
        self.assertEqual(tasks._restart(source, 2, 2, True)[2], "1/14,17")
        self.assertEqual(tasks._restart(source, 2, 2, False)[2], "3/NONE")

    def test_optimization(self):
        reference = [[3, 1, 3]]
        outputs = {"A": [[3, 1]], "B": reference, "C": reference, "D": [[1, 3, 3]]}
        fast = [[(0, 1)] * 3] * 2
        times = {"A": fast, "D": fast, "B": [[(0, 3)] * 3, [(0, 28)] * 3],
                 "C": [[(6, 2)] * 3, [(6, 5), (6, 4), (6, 80)]]}
        self.assertEqual(tasks._winner(reference, outputs, times, [5, 1]), "B:43")
        self.assertEqual(tasks._winner(reference, outputs, times, [1, 4]), "C:52")
        times["C"] = times["B"]
        self.assertEqual(tasks._winner(reference, outputs, times, [1, 4]), "B:115")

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
