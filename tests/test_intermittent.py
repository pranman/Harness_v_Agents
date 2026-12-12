import unittest

from harness_lab.intermittent import SCHEDULES, replay


class IntermittentTest(unittest.TestCase):
    def test_all_six_interleavings(self):
        self.assertEqual(len(SCHEDULES), 6)
        for sequence in SCHEDULES:
            self.assertEqual(replay(sequence, guarded=False).correct, sequence in ("AABB", "BBAA"))
            fixed = replay(sequence, guarded=True)
            self.assertTrue(fixed.correct)
            first_write = min("AB", key=lambda actor: sequence.rindex(actor))
            self.assertEqual(fixed.winners, (first_write,))

    def test_reproduce_exact_trace_and_hidden_oversell(self):
        failure = replay("ABBA", guarded=False)
        self.assertEqual(failure, replay("ABBA", guarded=False))
        self.assertEqual(failure.remaining, 0)
        self.assertEqual(failure.events, ("A saw 1", "B saw 1", "B reserved", "A reserved"))
        self.assertEqual(failure.winners, ("B", "A"))

    def test_reject_incomplete_or_extra_turns(self):
        for schedule in ("ABB", "ABCC", "AAAB", "ABBAA"):
            with self.assertRaises(ValueError):
                replay(schedule, guarded=False)
