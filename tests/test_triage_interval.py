"""Check the accuracy interval without the study runner or any private observations."""

import json
import unittest

from tools.check_build_interval import REPORT, check


class BuildIntervalTest(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_every_possible_overlap(self):
        results = check(self.report)
        self.assertEqual(set(results), {(0, 0, 0, 5), (1, 0, 0, 4), (0, 1, 0, 4), (1, 1, 0, 3)})
        for bounds in results.values():
            self.assertEqual(bounds, [100 * 16 / 48, 100 * 32 / 48])

    def test_inconsistent_pairs(self):
        self.report["comparison"]["exact_A_only"] += 1
        with self.assertRaisesRegex(ValueError, "No overlap"):
            check(self.report)

    def test_wrong_endpoint(self):
        self.report["comparison"]["exact_interval"][0] = 25
        with self.assertRaisesRegex(ValueError, "different from the report"):
            check(self.report)
