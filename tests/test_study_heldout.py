import json
import unittest

from harness_lab.study.heldout import decode
from harness_lab.study.protocol import protocol


class HeldOutTests(unittest.TestCase):
    def setUp(self):
        self.recipes = [
            [["payments", "variable", ["lookup", 10], "battery"]],
            [["api", ["gateway", 30], "existing", ["call", 20]]],
        ]

    def test_bounded_recipes_round_trip(self):
        tickets = decode(self.recipes)
        self.assertEqual(protocol(tickets), protocol(decode(json.loads(json.dumps(self.recipes)))))
        self.assertEqual(tickets[0].describe()["calls"], 3)
        self.assertIn("lookup()", tickets[0].sources[0])

    def test_rejects_text_resources_and_near_copies(self):
        for files in ([["card", ["call", 88], "battery"]],
                      [["sdk", ["eu", 200]]], [["api", "untrusted text"]],
                      [["api", ["lookup", "private"]]], [["api", "battery"] * 10],
                      [["sdk", ["gateway", 77], "existing", ["call", 1]]]):
            with self.assertRaises(ValueError):
                decode([files, self.recipes[1]])
        with self.assertRaises(ValueError):
            decode(self.recipes * 17)
