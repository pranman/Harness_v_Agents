"""Independent counts and pricing for the first, interrupted adapter sample."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unittest

from repair_lab.report import report


class PublishedRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "results" / "repair.json"
        cls.data = json.loads(path.read_text(encoding="utf-8"))
        cls.frozen = cls.data["frozen"]

    def test_freeze_and_scores(self):
        blob = json.dumps(self.frozen, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(blob.encode()).hexdigest(),
                         "36fe0540a897e3b44846ce72041ea09746a5707e282936be34d7500aaa9a47f7")
        self.assertEqual(report(self.frozen), self.data)
        self.assertFalse(self.data["complete"])
        self.assertEqual(self.frozen["stop"], "timeout")

    def test_missing_assignments_and_shared_repairs(self):
        events = self.frozen["events"]
        self.assertEqual(sum(e["requested"] for e in events), 27)
        self.assertEqual(sum(e["plan"] is not None for e in events), 25)
        expected = {"Luna": (7, 9, 0, 3), "Terra": (8, 8, 0, 4), "Sol": (8, 8, 1, 3)}
        for model, totals in expected.items():
            rows = [p for p in self.frozen["assignments"] if p["model"] == model]
            self.assertEqual(len(rows), 12)
            counts = Counter()
            for pair in rows:
                opt = pair["optional"]
                self.assertEqual(opt, pair["automatic"])
                if not opt["steps"]:
                    counts["missing"] += 1
                    continue
                first = opt["steps"][0]["call"]
                last = opt["steps"][-1]["call"]
                counts["first"] += self.data["grades"][first - 1]["accepted"]
                counts["last"] += self.data["grades"][last - 1]["accepted"]
                counts["timeout"] += events[last - 1]["bill"]["status"] == "timeout"
                self.assertEqual(opt["gated"], last if events[last - 1]["plan"] else None)
                self.assertFalse(any(s["informative"] for s in opt["steps"]))
            self.assertEqual(tuple(counts[k] for k in ("first", "last", "timeout", "missing")), totals)

    def test_estimates_separate_the_unmetered_attempt(self):
        ordinary = {"Luna": 100, "Terra": 1000, "Sol": 2000}
        total = reserve = 0
        bills = [e["bill"] for e in self.frozen["events"]]
        self.assertEqual(len(bills), 28)
        self.assertEqual(bills[-1]["status"], "timeout")
        self.assertNotIn("cost_nanos", bills[-1])
        self.assertEqual(bills[-1]["bound_nanos"], 5_791_896_000)
        for entry in bills[:-1] + self.frozen["practice"]:
            self.assertEqual(entry["cached_tokens"] + entry["cache_write_tokens"], 0)
            rate = ordinary[entry["model"]]
            x, y = entry["input_tokens"], entry["output_tokens"]
            total += rate * (x + 5*y)
            reserve += rate * (275*x + 825*y) // 100
        self.assertEqual(total, 23_832_200)
        self.assertIsNone(self.data["physical"]["cost_nanos"])
        self.assertEqual(reserve + bills[-1]["bound_nanos"], 5_842_795_750)
