"""Independent arithmetic checks for the public Chapter 03 totals, without live requests."""

from hashlib import sha256
import json
from pathlib import Path
import unittest


class PublicTriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "results" / "chapter-03-live.json"
        cls.data = json.loads(path.read_text(encoding="utf-8"))
        cls.accounts = cls.data["accounts"]

    def test_scope(self):
        payload = dict(self.data)
        expected = payload.pop("aggregate_sha256")
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
        self.assertEqual(sha256(canonical.encode()).hexdigest(), expected)
        self.assertEqual(payload["format"], "aggregate-only")
        self.assertEqual(payload["seal"]["sample_sha256"],
                         "24f92ab9dff854f0851d687de7742cf819d552369fcb648cc4a8374637bfe5ee")
        self.assertEqual(payload["seal"]["source_sha256"],
                         "b5b19499610259ea4842d6239e60531846826063b8f4fe2ca6c303b4d66d1eb0")
        self.assertEqual(payload["builds"], 48)
        self.assertEqual(payload["required_reviews"], 12)
        self.assertEqual(payload["settings"]["model"], "gpt-6-luna")
        self.assertIsNone(payload["total_engineering_cost_usd"])
        self.assertFalse(payload.keys() & {"answers", "messages", "prompts", "rows", "seed", "log"})

    def test_denominators(self):
        for arm, record in self.accounts.items():
            outcomes = ("diagnosed", "review", "guess", "wrong", "unnecessary", "failure")
            self.assertEqual(sum(record[k] for k in outcomes), 48)
            self.assertEqual(record["diagnosed"] + record["review"], record["exact"])
            self.assertLessEqual(record["diagnosed"], 36)
            for key in ("exact", "input_tokens", "standard_nanos"):
                self.assertEqual(sum(g[arm][key] for g in self.data["by_group"].values()), record[key])
            if arm == "D":
                self.assertEqual(record["calls"], 0)
            else:
                self.assertEqual(record["calls"], 48 + record["lookups"])
                self.assertEqual(sum(self.data["statuses"][arm].values()), record["calls"])

    def test_metering(self):
        bound, elapsed = 0, 0
        for row in self.accounts.values():
            inputs, outputs = row["input_tokens"], row["output_tokens"]
            reads, writes = row["cached_tokens"], row["cache_write_tokens"]
            self.assertEqual(row["unknown_usage"], 0)
            self.assertGreaterEqual(inputs - reads - writes, 0)
            self.assertEqual(100 * inputs + 500 * outputs, row["uncached_nanos"])
            self.assertEqual(row["uncached_nanos"] - 90 * reads + 25 * writes, row["standard_nanos"])
            self.assertEqual(275 * inputs + 825 * outputs, row["bound_nanos"])
            bound += row["bound_nanos"]
            elapsed += row["local_ns"] + row["provider_ns"]
        self.assertEqual(bound, self.data["bound_nanos"])
        self.assertLessEqual(bound, self.data["budget_nanos"])
        self.assertLessEqual(elapsed, self.data["elapsed_ns"])

    def test_comparison(self):
        result = self.data["comparison"]
        a, b = self.accounts["A"], self.accounts["B"]
        delta = b["exact"] - a["exact"]
        self.assertEqual(result["exact_B_only"] - result["exact_A_only"], delta)
        self.assertAlmostEqual(result["exact_delta_points"], 100 * delta / 48)
        for key in ("standard", "uncached"):
            ratio = (b[key + "_nanos"] / b["diagnosed"]) / (a[key + "_nanos"] / a["diagnosed"])
            self.assertAlmostEqual(result[key + "_reduction_pct"], 100 * (1 - ratio))
        # Individual observations are private. The intervals themselves cannot be reproduced here.
        self.assertIsNone(result["savings_interval"])
        self.assertEqual(result["reliability_advantage"], "B")
        self.assertGreater(result["exact_interval"][0], 10)
        passed = (self.data["stop"] is None and min(a["exact"], b["exact"]) >= 44
                  and a["guess"] + b["guess"] == 0 and delta >= 0
                  and result["savings_interval"] is not None and result["savings_interval"][0] > 20)
        self.assertEqual(result["lower_inference_spend_B"], passed)
