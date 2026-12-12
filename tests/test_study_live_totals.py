"""Check public pilot arithmetic without access to individual live decisions."""

from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import unittest


class PublicPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "results" / "chapter-01-live.json"
        cls.report = json.loads(path.read_text(encoding="utf-8"))
        cls.arms = cls.report["summary"]["arms"]
        cls.accounts = cls.report["analysis"]["accounts"]

    def test_integrity_and_scope(self):
        fields = dict(self.report)
        expected = fields.pop("aggregate_sha256")
        canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), allow_nan=False)
        self.assertEqual(sha256(canonical.encode()).hexdigest(), expected)
        self.assertEqual(fields["format"], "aggregate-only")
        self.assertEqual(fields["summary"]["decision"], "inconclusive")
        self.assertIsNone(fields["total_cost_usd"])
        self.assertIsNone(fields["cost_per_automatic_usd"])
        self.assertFalse({"patches", "rows", "builds", "recipes"} & fields.keys())
        self.assertEqual(fields["analysis"]["assigned_services"], 24)
        self.assertEqual(fields["analysis"]["actionable_services"], 24)
        self.assertEqual(fields["analysis"]["eligible_services"], 21)
        self.assertEqual(fields["analysis"]["requires_review_count"], 3)

    def test_denominators_repeats_and_paired_differences(self):
        total = 0
        for name in "ABCD":
            counts = self.arms[name]
            account = self.accounts[name]
            repeats = account["by_repeat"]
            self.assertEqual(len(repeats), 2)
            self.assertEqual([sum(row.values()) for row in repeats], [24, 24])
            self.assertEqual(counts["assigned"], 48)
            for grade in ("automatic", "review", "failure", "unsafe"):
                self.assertEqual(sum(row[grade] for row in repeats), counts[grade])
            self.assertEqual(account["automatic_by_repeat"], [r["automatic"] for r in repeats])
            self.assertEqual(counts["automatic"], account["automatic_migrations"])
            self.assertEqual(account["meets_bar"], counts["automatic"] / 48 >= .8
                             and counts["unsafe"] == 0)
            total += counts["assigned"]
        self.assertEqual(total, 192)
        pairs = self.report["analysis"]["comparisons"]["all"]["paired"]
        for a, b in combinations("ABCD", 2):
            delta = self.arms[a]["automatic"] - self.arms[b]["automatic"]
            self.assertEqual(pairs[a + "-" + b]["automatic_delta_points"], round(100 * delta / 48, 2))

    def test_model_usage_and_time_totals(self):
        rates = self.report["rates_usd_nanos"]
        elapsed = 0
        for name, account in self.accounts.items():
            calls = account["build_calls"] + account["ticket_calls"]
            self.assertEqual(calls, self.arms[name]["model_calls"])
            self.assertEqual(calls, account["attempts"])
            if name in "CD":
                self.assertEqual(account["ticket_calls"], 0)
                self.assertEqual(account["tickets_without_model"], 48)
            cached = account["cached_tokens"]
            writes = account["cache_write_tokens"]
            ordinary = account["input_tokens"] - cached - writes
            self.assertGreaterEqual(ordinary, 0)
            estimate = (ordinary * rates["input"] + cached * rates["cached"]
                        + writes * rates["cache_write"] + account["output_tokens"] * rates["output"])
            self.assertEqual(estimate, account["standard_estimate_nanos"])
            self.assertEqual(account["model_bound_nanos"],
                             account["input_tokens"] * 275 + account["output_tokens"] * 825)
            elapsed += sum(account[k] for k in ("build_ns", "ticket_decision_ns",
                                               "execution_ns", "grading_ns"))
        self.assertLessEqual(elapsed, self.report["elapsed_ns"])
        totals = [sum(a[key] for a in self.accounts.values())
                  for key in ("attempts", "standard_estimate_nanos", "model_bound_nanos")]
        self.assertEqual(totals, [70, 6_766_340, 16_603_125])
