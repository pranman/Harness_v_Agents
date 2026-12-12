import unittest

from harness_lab.mutation import (
    BOUNDARY, CROSSING, ORIGINAL, Case, failures, ignore_discount, postage, report, strict_boundary,
)


class MutationTest(unittest.TestCase):
    def test_weak_examples_let_both_changes_survive(self):
        for rule in [postage, strict_boundary, ignore_discount]:
            self.assertEqual(failures(rule, ORIGINAL), [])

    def test_new_examples_isolate_different_defects(self):
        suite = ORIGINAL + (BOUNDARY, CROSSING)
        self.assertEqual(failures(postage, suite), [])
        self.assertEqual(failures(strict_boundary, suite), [(BOUNDARY, 399)])
        self.assertEqual(failures(ignore_discount, suite), [(CROSSING, 0)])

    def test_disputed_reference_stops_the_comparison(self):
        with self.assertRaises(ValueError):
            report("wrong expectation", (Case(5000, 0, 399),))
