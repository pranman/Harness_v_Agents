"""Offline checks for both practice attempts and the single subsequent confirmation."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unittest


def load(name):
    path = Path(__file__).resolve().parents[1] / "results" / f"chapter-03-{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


class ConfirmationTotalsTests(unittest.TestCase):
    def test_exact_bootstrap(self):
        # Multiplicities are counts of builds. The three bins are A2-only, tied
        # correctness and B2-only. Neither the private ordering nor model text is needed.
        data = load("confirmation")
        table = {"short": (0, 11, 1), "wide": (0, 10, 2), "joined": (0, 11, 1),
                 "double": (0, 11, 1), "missing": (0, 12, 0)}
        distribution = Counter({0: 1})
        for group, bins in table.items():
            self.assertEqual(sum(bins), 12)
            exact = data["exact_by_group"][group]
            self.assertEqual(bins[2] - bins[0], exact["B2"] - exact["A2"])
            # Convolve twelve draws from this group's empirical distribution.
            for _ in range(12):
                updated = Counter()
                for step, count in enumerate(bins, -1):
                    for delta, weight in distribution.items():
                        updated[delta + step] += weight * count
                distribution = updated
        for i, key in enumerate(("A2_only", "equal", "B2_only")):
            self.assertEqual(sum(v[i] for v in table.values()), data["pairs"][key])
        self.assertEqual(sum(distribution.values()), 12**60)

        def percentile(numerator):
            cumulative = 0
            for delta in sorted(distribution):
                cumulative += distribution[delta]
                if cumulative * 40 >= numerator * 12**60:
                    return delta

        self.assertEqual([percentile(1), percentile(39)], [1, 9])

    def test_versions(self):
        first, second, final = map(load, ("practice-1", "practice-2", "confirmation"))
        for dev in (first, second):
            self.assertTrue(dev["development"])
            self.assertEqual(dev["builds"], 10)
            self.assertIsNone(dev["superiority"])
        self.assertEqual(first["stop"], "unmetered_stop")
        self.assertEqual(first["seal"]["sample_sha256"], second["seal"]["sample_sha256"])
        self.assertEqual(second["accounts"]["A2"]["trace"], 10)
        self.assertFalse(final["development"])
        self.assertEqual(final["builds"], 60)
        self.assertEqual(final["seal"]["sample_sha256"],
                         "6120130ffc2e0bbe73f368d1f4c33a07185e7832f7b25f9c295433d6931f561a")
        self.assertEqual(final["seal"]["source_sha256"],
                         "b6ab79209930fd25c59f9e353aed993ea02044085be20ba97a31a09a99ae37eb")
        self.assertLessEqual(first["bound_nanos"] + second["bound_nanos"], 10**9)

    def test_all_requests_and_outcomes(self):
        for name in ("practice-1", "practice-2", "confirmation"):
            data = load(name)
            expected = data.pop("aggregate_sha256")
            canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
            self.assertEqual(sha256(canonical.encode()).hexdigest(), expected)
            self.assertEqual(data["format"], "aggregate-only")
            self.assertFalse(data.keys() & {"rows", "answers", "prompts", "seed", "messages"})
            self.assertIsNone(data["total_cost_usd"])
            calls = bound = elapsed = 0
            for arm, values in data["accounts"].items():
                groups = data["exact_by_group"].values()
                self.assertEqual(sum(g[arm] for g in groups), values["exact"])
                self.assertEqual(values["exact"], values["diagnosed"] + values["review"])
                outcomes = ("diagnosed", "review", "wrong", "unnecessary", "failure", "guess")
                self.assertEqual(sum(values[k] for k in outcomes), data["builds"])
                maximum = {"B1": 2, "D2": 0, "A2": 4, "B2": 4}[arm]
                self.assertLessEqual(values["calls"], data["builds"] * maximum)
                inputs, outputs = values["input_tokens"], values["output_tokens"]
                cached, written = values["cached_tokens"], values["cache_write_tokens"]
                self.assertGreaterEqual(inputs, cached + written)
                self.assertEqual(values["uncached_nanos"], inputs * 100 + outputs * 500)
                self.assertEqual(values["standard_nanos"], values["uncached_nanos"] - cached * 90 + written * 25)
                self.assertEqual(values["bound_nanos"],
                                 inputs * 275 + outputs * 825 + values["unknown_usage"] * 289594800)
                bound += values["bound_nanos"]
                calls += values["calls"]
                elapsed += values["provider_ns"] + values["local_ns"]
            if "reply_shapes" in data:
                self.assertEqual(sum(data["reply_shapes"].values()), calls)
            self.assertLessEqual(elapsed, data["elapsed_ns"])
            self.assertEqual(bound, data["bound_nanos"])
            self.assertLessEqual(bound, data["budget_nanos"])
            self.assertEqual(sum(data["pairs"].values()), data["builds"])

    def test_both_decision_rules(self):
        # Public aggregates cannot reproduce the hidden paired bootstrap samples.
        data = load("confirmation")
        a, b = data["accounts"]["A2"], data["accounts"]["B2"]
        delta = b["exact"] - a["exact"]
        self.assertEqual(delta, data["pairs"]["B2_only"] - data["pairs"]["A2_only"])
        self.assertAlmostEqual(100 * delta / 60, data["delta_points"])
        metered = not data["stop"] and all(row["unknown_usage"] == 0 for row in data["accounts"].values())
        primary = metered and b["exact"] >= 54 and b["guess"] == 0 and data["interval"][0] > 10
        self.assertEqual(primary, data["superiority"])
        secondary = data["secondary"]
        interval = secondary["savings_interval"]
        passed = (metered and b["exact"] >= a["exact"] >= 54 and b["guess"] == 0
                  and interval is not None and interval[0] > 20)
        self.assertEqual(passed, secondary["passed"])
        for rate in ("standard", "uncached"):
            key = rate + "_nanos"
            if metered and a[key] and a["diagnosed"] and b["diagnosed"]:
                ratio = (b[key] / b["diagnosed"]) / (a[key] / a["diagnosed"])
                self.assertAlmostEqual(secondary[rate + "_reduction_pct"], 100 * (1 - ratio))
            else:
                self.assertIsNone(secondary[rate + "_reduction_pct"])
