import unittest
from unittest.mock import patch

from harness_lab.performance import compare, indexed, scan, shortcut, workloads


class PerformanceTest(unittest.TestCase):
    def test_preserve_order_repeats_and_inputs(self):
        self.assertEqual(indexed([3, 1, 3, 9], [1, 2, 3]), [3, 1, 3])
        for label, lines, allowed in (*workloads(), ("empty", [], [1]), ("none eligible", [1], [])):
            with self.subTest(label=label):
                copies = (lines.copy(), allowed.copy())
                self.assertEqual(indexed(lines, allowed), scan(lines, allowed))
                self.assertEqual((lines, allowed), copies)

    def test_reject_wrong_answer_before_timing(self):
        with patch("harness_lab.performance.Timer") as timer, self.assertRaises(ValueError):
            compare([3, 1, 3, 9], [1, 2, 3], candidate=shortcut)
        timer.assert_not_called()

    def test_record_repeated_measurements_without_a_speed_threshold(self):
        baseline, proposed = compare([1, 2, 1], [2], samples=5, calls=2)
        self.assertEqual((len(baseline), len(proposed)), (5, 5))
        self.assertTrue(all(value >= 0 for value in baseline + proposed))
