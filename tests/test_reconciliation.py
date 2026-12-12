import unittest

from harness_lab.reconciliation import EXPORTS, ORDERS, reconcile


class ReconciliationTests(unittest.TestCase):
    def test_balancing_duplicate_and_missing_order(self):
        export = EXPORTS["duplicate"]
        self.assertEqual(sum(v for _, v in export), sum(v for _, v in ORDERS))
        self.assertEqual(len(export), len(ORDERS))
        duplicate, missing = reconcile(ORDERS, export)
        self.assertEqual(duplicate[0], "B28")
        self.assertEqual(duplicate[3], [500, 500])
        self.assertEqual(missing[:2], ("C39", "missing settlement"))

    def test_equal_totals_do_not_hide_offsetting_amounts(self):
        issues = reconcile(ORDERS, EXPORTS["shifted"])
        self.assertEqual([row[0] for row in issues], ["A17", "B28"])
        self.assertEqual(reconcile(ORDERS, EXPORTS["corrected"]), [])

    def test_ambiguous_and_unexpected_rows(self):
        duplicated = ORDERS + (ORDERS[0],)
        self.assertIn("review", reconcile(duplicated, duplicated)[0][1])
        self.assertIn("unexpected", reconcile([], ORDERS)[0][1])
        for invalid in (1.5, -1, True):
            with self.assertRaises(ValueError):
                reconcile(ORDERS, [("A17", invalid)])
