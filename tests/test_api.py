import unittest

from harness_lab.api import CALLERS, additive, quote, reordered, replay, required


class CompatibilityTest(unittest.TestCase):
    def test_reference_and_addition(self):
        for caller in CALLERS:
            for candidate in (quote, additive):
                self.assertEqual(replay(candidate, caller), ("MATCH", "305p"))
        self.assertEqual(additive(2, 3, tracked=True), 405)

    def test_same_arity_different_results(self):
        self.assertEqual(replay(reordered, CALLERS[0]), ("CHANGED", "expected 305, got 270"))
        self.assertEqual(replay(reordered, CALLERS[1]), ("MATCH", "305p"))
        self.assertEqual(replay(reordered, CALLERS[2])[0], "REJECTED")
        self.assertTrue(all(replay(required, caller)[0] == "REJECTED" for caller in CALLERS))

    def test_runtime_exception_and_result_type(self):
        def broken(weight, zone):
            raise TypeError("internal failure")

        self.assertEqual(replay(broken, CALLERS[0]), ("RAISED", "TypeError"))
        self.assertEqual(replay(lambda weight, zone: 305.0, CALLERS[0])[0], "CHANGED")
