"""A continuation cannot replace failed or unfinished assignments."""

import unittest

from harness_lab.matrix import Case
from tools.matrix_resume import RejectionGuard, merge, partition


class Continuation(unittest.TestCase):
    def test_disjoint(self):
        case = Case("03", 0, "test", {}, "", bool)
        jobs = [(case, [("Sol", "agent"), ("Sol", "harness")])]
        failed = dict(chapter="03", index=0, model="Sol", arm="agent", calls=[1], decision=None)
        untouched = dict(failed, calls=[], arm="harness")
        original = [failed, untouched]
        ledger = {1: dict(model="Sol")}
        self.assertEqual(partition(jobs, iter(original), ledger), [(case, [("Sol", "harness")])])
        with self.assertRaises(ValueError):
            partition(jobs, iter([failed, dict(untouched, calls=[1])]), ledger)
        with self.assertRaises(ValueError):
            list(merge(original, iter([failed]), 1))
        fresh = dict(untouched, calls=[1, 2])
        self.assertEqual(list(merge(original, iter([fresh]), 1)),
                         [failed, dict(untouched, calls=[2, 3])])

    def test_rejection_stop(self):
        guard = RejectionGuard(lambda p: (p["status"], None))
        error = dict(model="Luna", status=400)
        self.assertEqual(guard(error)[0], "400_isolated")
        self.assertEqual(guard(dict(error, status=401))[0], 401)
        self.assertEqual(guard(error)[0], 400)
        for _ in range(20):
            guard(dict(error, status=200))
        self.assertEqual(guard(error)[0], "400_isolated")
        guard.rejections = 7
        self.assertEqual(guard(dict(error, model="Terra"))[0], 400)
