"""Independent arithmetic checks for the public file. No runner or API access."""

from collections import Counter
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "results" / "matrix.json"
PRICES = {
    "Luna": (100, 10, 125, 500),
    "Terra": (1000, 50, 1250, 5000),
    "Sol": (2000, 100, 2500, 10000),
}
OUTCOMES = {"solved", "wrong", "extra_reviews", "correct_reviews", "guesses", "failed"}


def paired_limits(a, h, n):
    """Enumerate multinomial counts for agent-only, harness-only and tied pairs."""
    weights = Counter()
    for i in range(n + 1):
        for j in range(n - i + 1):
            k = n - i - j
            count = comb(n, i) * comb(n - i, j)
            weights[j - i] += count * a**i * h**j * (n - a - h)**k
    if weights.total() != n**n:
        raise ValueError("Incomplete distribution")
    cdf = 0
    limits = []
    for delta, weight in sorted(weights.items()):
        cdf += weight
        for target in (1, 39):
            if 40 * (cdf - weight) < target * n**n <= 40 * cdf:
                limits.append(round(delta * 100 / n, 6))
    return limits


class PublishedMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(PATH.read_text(encoding="utf-8"))

    def test_registered_sample(self):
        data = self.data.copy()
        checksum = data.pop("aggregate_sha256")
        self.assertEqual(checksum, sha256(json.dumps(
            data, sort_keys=True, separators=(",", ":")).encode()).hexdigest())
        self.assertEqual(data["protocol"], 1)
        seal = data["seal"]
        self.assertEqual(seal["seed"], 227642379478188)
        self.assertEqual(seal["source_sha256"],
                         "c553337da07e8007ca088c8767549d9e669052d46f541305869dc0a325bd4863")
        self.assertEqual(seal["sample_sha256"],
                         "1cc566fb9fc9d4ed60a8eff8354e92d2e5692d41c9ef92f48661faaeb531c713")
        self.assertEqual(seal["cases"], 290)
        self.assertEqual(data["models"], {"Luna": "gpt-6-luna", "Terra": "gpt-6.1-terra",
                                          "Sol": "gpt-6.2-sol"})
        self.assertEqual(data["models"], seal["models"])
        self.assertEqual(seal["turns"], 3)
        self.assertEqual(seal["settings"], dict(store=False, service_tier="default", tools=[],
                                                reasoning={"effort": "low"}, max_output_tokens=1024))
        self.assertEqual(len(data["rows"]), 39)
        self.assertEqual({(r["chapter"], r["model"]) for r in data["rows"]},
                         {(f"{i:02d}", m) for i in [*range(1, 13), 15] for m in PRICES})
        self.assertIsNone(data["stop"])

    def test_preserved_interruption(self):
        pause = self.data["interruption"]
        self.assertEqual((pause["started"], pause["remaining"], pause["requests"]), (300, 1440, 469))
        self.assertEqual(pause["started"] + pause["remaining"], 6 * self.data["seal"]["cases"])
        self.assertEqual(pause["stop"], "http_400")
        self.assertEqual(pause["order_sha256"],
                         "6ea379a2fe756771ac4b2831a6986d6ae17ea29c499978c20ae9b7b59661401d")
        self.assertEqual(pause["source_sha256"],
                         "d91e31430671a1dd980b38a83d32572e5fb7125abd32d3ee1b9d81c3f2098f93")
        self.assertEqual(pause["bound_nanos"], 698794525)
        self.assertEqual(pause["prior_bound_nanos"], pause["bound_nanos"])
        self.assertLess(pause["bound_nanos"], self.data["bound_nanos"])
        self.assertLess(pause["wall_ms"], self.data["wall_ms"])
        arm = next(r["agent"] for r in self.data["rows"]
                   if r["chapter"] == "05" and r["model"] == "Luna")
        self.assertGreaterEqual(arm["statuses"]["http_400"], 1)
        self.assertGreaterEqual(arm["unknown_calls"], 1)
        self.assertIsNone(arm["cost_nanos"])

    def test_decisions(self):
        baselines = {}
        for row in self.data["rows"]:
            chapter, n = row["chapter"], row["n"]
            self.assertEqual(n, 2 if chapter == "15" else 24)
            self.assertEqual(row["needs_review"], 4 if int(chapter) <= 3 else 0)
            self.assertEqual(row["baseline"] is not None, int(chapter) in (1, 2, 3, 4, 5, 6, 10, 12))
            self.assertEqual(baselines.setdefault(chapter, row["baseline"]), row["baseline"])
            for arm in ("agent", "harness", "baseline"):
                obj = row[arm]
                if obj is None:
                    continue
                self.assertTrue(all(type(obj[k]) is int and 0 <= obj[k] <= n for k in OUTCOMES))
                self.assertEqual(sum(obj[k] for k in OUTCOMES), n)
                self.assertEqual(obj["exact"], obj["solved"] + obj["correct_reviews"])
                missed = row["needs_review"] - obj["correct_reviews"] - obj["guesses"]
                self.assertTrue(0 <= missed <= obj["failed"])
            table = row["paired"]
            a, h = table["agent_only"], table["harness_only"]
            self.assertEqual(a + h + table["both"] + table["neither"], n)
            self.assertEqual(table["both"] + a, row["agent"]["exact"])
            self.assertEqual(table["both"] + h, row["harness"]["exact"])
            self.assertEqual(table["ci_pp"], None if chapter == "15" else paired_limits(a, h, n))

    def test_spend(self):
        practice = self.data["practice"]
        self.assertEqual((practice["calls"], practice["cost_nanos"], practice["bound_nanos"]),
                         (3, 161200, 358050))
        total = practice["bound_nanos"]
        for row in self.data["rows"]:
            model = row["model"]
            ordinary, read, write, output = PRICES[model]
            self.assertEqual(self.data["rates_nanos"][model],
                             dict(ordinary=ordinary, read=read, write=write, output=output))
            for arm in ("agent", "harness"):
                r = row[arm]
                self.assertEqual(sum(r["statuses"].values()), r["calls"])
                self.assertTrue(row["n"] <= r["calls"] <= 3 * row["n"])
                self.assertTrue(0 <= r["recommended"] <= row["n"])
                self.assertLessEqual(r["recommended"], r["inspections"])
                if arm == "harness":
                    self.assertEqual(row["n"], r["recommended"])
                missing = r["unknown_calls"]
                inputs, outputs = r["input_tokens"], r["output_tokens"]
                cached, writes = r["cached_tokens"], r["cache_write_tokens"]
                self.assertTrue(0 <= cached + writes <= inputs <= 272000)
                self.assertTrue(0 <= r["reasoning_tokens"] <= outputs <= 1024 * (r["calls"] - missing))
                cost = (inputs - cached - writes) * ordinary + cached * read + writes * write + outputs * output
                self.assertEqual(r["metered_nanos"], cost)
                self.assertEqual(r["cost_nanos"], None if missing else cost)
                ceiling = (inputs + missing * 1050000) * write * 220 + (outputs + missing * 1024) * output * 165
                self.assertEqual(r["bound_nanos"] * 100, ceiling)
                total += r["bound_nanos"]
        self.assertEqual(total, self.data["bound_nanos"])
        self.assertLessEqual(total, self.data["budget_nanos"])
        self.assertEqual(self.data["budget_nanos"], 75_000_000_000)

    def test_reported_comparisons(self):
        rows = self.data["rows"]
        synthetic = [r for r in rows if r["chapter"] != "15"]
        priced = [r for r in rows if all(r[arm]["cost_nanos"] is not None
                                         for arm in ("agent", "harness"))]
        self.assertEqual(len(priced), 38)
        self.assertTrue(all(r["agent"]["cost_nanos"] > r["harness"]["cost_nanos"] for r in priced))
        self.assertEqual(sum(r["chapter"] != "15" for r in priced), 35)
        signs = Counter((r["agent"]["exact"] > r["harness"]["exact"])
                        - (r["agent"]["exact"] < r["harness"]["exact"]) for r in synthetic)
        self.assertEqual(signs, {1: 2, 0: 23, -1: 11})
        for arm, expected in (("agent", [812, 1802, 10, 777, 35, 846]),
                              ("harness", [830, 955, 4, 794, 36, 864])):
            keys = ("exact", "calls", "failed", "solved", "correct_reviews", "recommended")
            self.assertEqual([sum(r[arm][key] for r in synthetic) for key in keys], expected)
        self.assertEqual(sum(r[arm]["metered_nanos"] for r in rows
                             for arm in ("agent", "harness")), 1_057_540_100)
        scripts = {r["chapter"]: r["baseline"] for r in synthetic if r["baseline"]}
        self.assertEqual(Counter(base["exact"] for base in scripts.values()), {24: 7, 16: 1})
        self.assertEqual(scripts["03"]["extra_reviews"], 8)
