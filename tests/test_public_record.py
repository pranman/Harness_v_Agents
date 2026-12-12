"""Recount the Click decisions and costs without importing any study module."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class PublishedClickTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "results/public-click.json").read_bytes())
        cls.frozen = cls.data["frozen"]
        cls.events = cls.frozen["events"]

    def test_registration_and_freeze(self):
        reg = json.loads((ROOT / "public_lab/registration.json").read_bytes())
        self.assertEqual(digest(reg), "f31eac7127a88fe7403bc7a85742d63e72f435118db95227aca3ab4dc16971b0")
        self.assertEqual(digest(reg), self.frozen["registration_sha256"])
        self.assertEqual(digest(self.frozen), "f8d75cd435b68aacab60353e8f68718e12d1681e8689b2de6e52bb755be587fa")
        result = {k: v for k, v in self.data.items() if k != "result_sha256"}
        self.assertEqual(digest(result), "0a4cc119cef89b1153b82dfd0860b0617fae081fe1838085f813656124010b01")
        self.assertEqual(self.data["result_sha256"], digest(result))
        self.assertEqual(len({(p["model"], p["task"]) for p in self.frozen["pairs"]}), 24)
        self.assertEqual(reg["schedule"], [{k: p[k] for k in ("model", "task", "order")}
                                           for p in self.frozen["pairs"]])

    def test_recount_branches_from_patch_bits(self):
        def solved(task, patch):
            checks = self.data["masks"][digest([task, patch])]
            self.assertEqual(set(checks), {"repro", "neighbors", "preserve", "correction", "preservation"})
            return all(bits and all(bits) for bits in checks.values())

        scores, calls = Counter(), Counter()
        differences = []
        for pair in self.frozen["pairs"]:
            model, task = pair["model"], pair["task"]
            self.assertFalse(solved(task, []))
            first = pair["agent"]["steps"][0]
            self.assertEqual(first["call"], pair["harness"]["steps"][0]["call"])
            scores[model, "first"] += solved(task, first["candidate"])
            accepted = {}
            for name in ("agent", "harness"):
                branch = pair[name]
                passing, chosen = None, None
                for turn, step in enumerate(branch["steps"], 1):
                    calls[step["call"]] += 1
                    event = self.events[step["call"] - 1]
                    if step["candidate"] is None:
                        self.assertIsNone(event["action"])
                        continue
                    self.assertEqual(event["action"]["checks"], ["repro", "neighbors", "preserve"])
                    outcomes = pair["tests"][step["test"]]["rows"]
                    now = {r["id"] for r in outcomes if r["passed"]}
                    if name == "agent" or passing is None or passing < now:
                        chosen, passing = turn, now
                self.assertEqual(chosen, branch["selected"])
                accepted[name] = solved(task, branch["steps"][chosen - 1]["candidate"])
                scores[model, name] += accepted[name]
            if accepted["agent"] != accepted["harness"]:
                differences.append((model, task, accepted["agent"]))
        self.assertEqual(differences, [("Luna", "wrapping", True)])
        self.assertEqual(Counter(calls.values()), {2: 24, 1: 26})
        for model, totals in {"Luna": (3, 7, 6), "Terra": (7, 8, 8), "Sol": (5, 7, 7)}.items():
            self.assertEqual(tuple(scores[model, x] for x in ("first", "agent", "harness")), totals)

    def test_estimated_cost_once_per_request(self):
        costs, bound = Counter(), 0
        for stage, events in (("evaluation", self.events), ("practice", self.frozen["practice"]["events"])):
            for event in events:
                bill = event["bill"]
                self.assertEqual(bill["status"], "returned")
                self.assertEqual(bill["cached_tokens"], 0)
                inputs, outputs = bill["input_tokens"], bill["output_tokens"]
                writes = bill["cache_write_tokens"]
                rate = {"Luna": 100, "Terra": 1000, "Sol": 2000}[bill["model"]]
                estimated = rate * (inputs + 5 * outputs) + writes * rate // 4
                self.assertEqual(estimated, bill["cost_nanos"])
                costs[stage] += estimated
                bound += rate * (275 * inputs + 825 * outputs) // 100
        self.assertEqual(costs, {"evaluation": 439_549_550, "practice": 12_180_675})
        self.assertEqual(sum(costs.values()), self.data["physical"]["cost_nanos"])
        self.assertEqual(bound, 891_507_925)
        self.assertEqual(bound + 9_352_991_725, self.data["cumulative_bound_nanos"])


if __name__ == "__main__":
    unittest.main()
