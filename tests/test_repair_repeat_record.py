"""Independent counts and cost reconstruction for the second quote sample."""

from collections import Counter
from hashlib import sha256
import json
import unittest

from repeat_lab import __main__ as repeat


class PublishedRepeatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = repeat.read(repeat.PUBLIC)
        cls.frozen = cls.data["frozen"]

    def test_registered_freeze_and_offline_grades(self):
        blob = json.dumps(self.frozen, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(blob.encode()).hexdigest(),
                         "6158849550f3b61c941e786eab6e8a37bafa4c646d437f3a99919c310ca5af01")
        self.assertEqual(self.data["result_sha256"],
                         "75618a6d00c35d14b8c8c3a8d8a8246ecaa0c8a819755f876f455e41e3a815bb")
        self.assertEqual(repeat.result(repeat.previous(), self.frozen), self.data)
        self.assertTrue(self.data["complete"])
        self.assertIsNone(self.frozen["stop"])

    def test_all_valid_plans_requested_probes_and_passed(self):
        events, grades = self.frozen["events"], self.data["grades"]
        self.assertEqual(sum(e["requested"] for e in events), 39)
        self.assertEqual(sum(e["plan"] is None for e in events), 6)
        counts = Counter()
        calls = []
        for pair in self.frozen["assignments"]:
            model = pair["model"]
            opt = pair["optional"]
            self.assertEqual(opt, pair["automatic"])
            self.assertIn(opt["stop"], ("passed", "repeat"))
            valid = []
            for step in opt["steps"]:
                calls.append(step["call"])
                event = events[step["call"] - 1]
                grade = grades[step["call"] - 1]
                self.assertEqual(event["plan"] is not None, grade["accepted"])
                self.assertFalse(step["informative"])
                if event["plan"]:
                    self.assertTrue(event["requested"] and step["ran"])
                    self.assertEqual((step["visible"], step["probes"]), (5, 8))
                    valid.append(step["call"])
            self.assertEqual(len(valid), opt["verification_suites"])
            self.assertLessEqual(len(valid), 1)
            self.assertEqual(opt["gated"], valid[0] if valid else None)
            counts[model, "assigned"] += 1
            counts[model, "first"] += grades[opt["steps"][0]["call"] - 1]["accepted"]
            counts[model, "last"] += grades[opt["steps"][-1]["call"] - 1]["accepted"]
            counts[model, "repeat"] += opt["stop"] == "repeat"
        self.assertEqual(calls, list(range(1, 41)))
        for model, expected in {"Luna": (12, 8, 10, 2), "Terra": (12, 12, 12, 0),
                                "Sol": (12, 12, 12, 0)}.items():
            totals = tuple(counts[model, k] for k in ("assigned", "first", "last", "repeat"))
            self.assertEqual(totals, expected)

    def test_first_attempts_and_repairs_counted_once(self):
        initial = {p["optional"]["steps"][0]["call"] for p in self.frozen["assignments"]}
        total = Counter()
        for event in self.frozen["events"]:
            bill = event["bill"]
            self.assertEqual(bill["status"], "returned")
            self.assertEqual(bill["cached_tokens"] + bill["cache_write_tokens"], 0)
            rate = {"Luna": 100, "Terra": 1000, "Sol": 2000}[bill["model"]]
            x, y = bill["input_tokens"], bill["output_tokens"]
            total["input"] += x
            total["output"] += y
            total["first" if bill["number"] in initial else "repair"] += rate * (x + 5*y)
            total["bound"] += rate * (275*x + 825*y) // 100
        self.assertEqual(total, dict(input=14921, output=6847, first=33_258_100, repair=756_300,
                                     bound=71_474_150))
        self.assertEqual(total["first"] + total["repair"], self.data["physical"]["cost_nanos"])
        self.assertEqual(5_842_795_750 + total["bound"], self.data["campaign_bound_nanos"])
        self.assertEqual(3_438_721_825 + self.data["campaign_bound_nanos"],
                         self.data["cumulative_bound_nanos"])
