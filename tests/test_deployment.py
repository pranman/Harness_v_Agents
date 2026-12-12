from dataclasses import replace
import unittest

from harness_lab.deployment import CANDIDATE, PREVIOUS, rollout


class RolloutTests(unittest.TestCase):
    def test_green_health_and_one_item_hide_regression(self):
        result, (old, new, restored) = rollout(CANDIDATE)
        self.assertTrue(new.release.healthy)
        self.assertEqual(new.totals, (1100, 2200))
        self.assertEqual(old.totals, (1100, 1900))
        self.assertFalse(new.passed)
        self.assertEqual(old, restored)
        self.assertIn("RECOVERED", result)

    def test_old_version_with_stale_configuration_is_not_recovery(self):
        result, (old, _, restored) = rollout(CANDIDATE, restore_config=False)
        self.assertEqual(old.release.version, restored.release.version)
        self.assertFalse(restored.passed)
        self.assertIn("HALT", result)

    def test_retain_correct_candidate_only_after_healthy_baseline(self):
        good = replace(PREVIOUS, version="v2")
        result, history = rollout(good)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[-1].release, good)
        self.assertIn("PASS", result)
        result, history = rollout(good, previous=replace(PREVIOUS, healthy=False))
        self.assertEqual(len(history), 1)
        self.assertIn("HALT", result)
