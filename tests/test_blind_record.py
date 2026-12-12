"""Recount the published Click trial using only the standard library and saved observations."""

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from math import comb
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
ARMS = ("agent", "harness")
OUTCOMES = ("clean", "solved", "joint", "partial", "regression")
REGISTRATION = "030306045dd70b967e687bbc8e6c5f8562b7af54767eb1bb1a862617c3c01954"
PRACTICE = "9cc501a3b5d7e85c6c95961d7407376016579ce58bd977d97c8aabc8e3767a1a"
FREEZE = "939ecc3cb8c19067cb539a67e56dbcae54239fabfeeab206899533cf0601ae28"
RESULT = "5c9bf16b1382d17ce1d327890852455b6539f5cdb8e14e9b3983904e52807b7c"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def interval(losses, wins):
    """Count all 8**8 resamples by the number of wins, losses and ties drawn."""
    weights = Counter()
    for w in range(9):
        for l in range(9 - w):
            choices = comb(8, w) * comb(8 - w, l)
            weights[w - l] += choices * wins**w * losses**l * (8 - wins - losses)**(8 - w - l)
    bounds = []
    for tail in (1, 39):
        count = 0
        for difference, weight in sorted(weights.items()):
            count += weight
            if 40 * count >= tail * 8**8:
                bounds.append(12.5 * difference)
                break
    return bounds


class PublishedBlindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = json.loads((ROOT / "blind_lab/registration.json").read_bytes())
        cls.data = json.loads((ROOT / "results/blind-click.json").read_bytes())
        cls.frozen = cls.data["frozen"]
        cls.practice = cls.frozen["practice"]

    def test_original_registration_practice_and_decisions(self):
        self.assertEqual(digest(self.reg), REGISTRATION)
        self.assertEqual(digest(self.practice), PRACTICE)
        self.assertEqual(digest(self.frozen), FREEZE)
        self.assertEqual(self.data["freeze_sha256"], FREEZE)
        self.assertEqual(digest({k: v for k, v in self.data.items() if k != "result_sha256"}), RESULT)
        self.assertEqual(self.data["result_sha256"], RESULT)
        tasks = set(self.reg["brief_sha256"]) - {"hint"}
        self.assertEqual(len(tasks), 8)
        self.assertCountEqual(((b["model"], b["arm"], b["task"]) for b in self.frozen["branches"]),
                              product(self.reg["models"], ARMS, tasks))
        for stage, jobs, limit in ((self.practice, "practice", 5), (self.frozen, "schedule", 10)):
            self.assertEqual(stage["registration_sha256"], digest(self.reg))
            calls = []
            for branch, job in zip(stage["branches"], self.reg[jobs], strict=True):
                self.assertEqual({k: branch[k] for k in job}, job)
                self.assertLessEqual(len(branch["steps"]), limit)
                for turn, step in enumerate(branch["steps"], 1):
                    calls.append(step["call"])
                    event = stage["events"][step["call"] - 1]
                    self.assertEqual(set(event), {"task", "arm", "turn", "bill", "elapsed_ns",
                                                  "action", "prompt_sha256"})
                    self.assertEqual((event["task"], event["arm"], event["turn"],
                                      event["bill"]["model"]),
                                     (job["task"], job["arm"], turn, job["model"]))
                    self.assertLessEqual(set(event["action"] or {}),
                                         {"inspect", "tests", "patch", "run", "submit"})
                if branch["selected"]:
                    step = branch["steps"][branch["selected"] - 1]
                    self.assertEqual((step["test_sha256"], step["patch_sha256"]),
                                     (digest(branch["tests"]), digest(branch["patch"])))
                else:
                    self.assertEqual((branch["tests"], branch["patch"]), ("", []))
            self.assertCountEqual(calls, range(1, len(stage["events"]) + 1))
        complete = not self.frozen["stop"] and all(e["bill"]["status"] == "returned"
                                                  for e in self.frozen["events"])
        self.assertIs(self.data["complete"], complete)
        self.assertEqual(Counter(e["bill"]["status"] for e in self.frozen["events"]),
                         {"returned": 252, "incomplete": 2, "provider_error": 6})
        self.assertEqual(Counter((bool(b["tests"]), bool(b["patch"])) for b in self.frozen["branches"]),
                         {(True, True): 39, (True, False): 3, (False, False): 6})

    def recount_suite(self, grade, branch, solved):
        runs = {}
        for version, tests in grade["tests"].items():
            self.assertTrue(tests and all(set(t) == {"name", "status"} for t in tests))
            runs[version] = {t["name"]: t["status"] for t in tests}
            self.assertEqual(len(runs[version]), len(tests))
        original, upstream = runs["base"], runs["fixed"]
        self.assertEqual(set(runs), {"base", "fixed", "submission", "partial", "regression"})
        statuses = set(original.values()) | set(upstream.values())
        valid = set(original.values()) <= {"pass", "assertion"}
        accepts = bool(branch["tests"]) and set(upstream.values()) == {"pass"}
        clean = (valid and accepts and list(original) == list(upstream)
                 and "assertion" in original.values())
        own = (bool(branch["tests"] and branch["patch"])
               and set(runs["submission"].values()) == {"pass"})
        accepted = {name for name in original if upstream.get(name) == "pass"}
        outcomes = dict(clean=clean, solved=solved, joint=clean and solved and own,
                        own_pass=own, accepts_fixed=accepts, invalid="invalid" in statuses,
                        false_failure="assertion" in upstream.values(), errors="error" in statuses,
                        detects=any(original[name] == "assertion" for name in accepted),
                        guard=any(original[name] == "pass" for name in accepted))
        for flaw in ("partial", "regression"):
            caught = {name for name, status in runs[flaw].items() if status == "assertion"}
            outcomes[flaw] = clean and bool(accepted & caught)
        return outcomes

    def test_independent_grades_and_matched_outcomes(self):
        # The first study used the same checks. Take just their names and counts.
        masks = json.loads((ROOT / "results/public-click.json").read_bytes())["masks"]
        totals, cells = defaultdict(Counter), {}
        records = zip(self.frozen["branches"], self.data["grades"], self.data["scores"], strict=True)
        for branch, grade, recorded in records:
            task, model, arm = (branch[k] for k in ("task", "model", "arm"))
            self.assertEqual((recorded["task"], recorded["model"], recorded["arm"]),
                             (task, model, arm))
            groups = masks[digest([task, []])]
            expected = [(suite, f"{task}/{suite}/{i + 1}")
                        for suite, bits in groups.items() for i in range(len(bits))]
            checks = grade["checks"]
            self.assertEqual([(c["suite"], c["id"]) for c in checks], expected)
            self.assertTrue(all(set(c) == {"id", "suite", "passed"} and type(c["passed"]) is bool
                                for c in checks))
            passed = sum(c["passed"] for c in checks)
            self.assertEqual(recorded["checks_passed"], passed)
            self.assertEqual(recorded["checks"], len(expected))
            solved = bool(branch["patch"]) and passed == len(expected)
            outcomes = self.recount_suite(grade, branch, solved)
            for key, value in outcomes.items():
                self.assertIs(recorded[key], value, (model, task, arm, key))
            totals[model, arm].update(outcomes)
            cells[model, task, arm] = outcomes
        self.assertEqual(sum(row["checks"] for row in self.data["scores"]), 6 * 143)
        self.assertCountEqual([r["model"] for r in self.data["rows"]], self.reg["models"].keys())
        for arm, expected in (("agent", (15, 10, 5, 5, 4)), ("harness", (17, 8, 7, 5, 1))):
            self.assertEqual(tuple(sum(totals[m, arm][k] for m in self.reg["models"])
                                   for k in OUTCOMES), expected)
        for row in self.data["rows"]:
            model = row["model"]
            for arm in ARMS:
                self.assertEqual(row[arm]["n"], 8)
                for key, count in totals[model, arm].items():
                    self.assertEqual(row[arm][key], count)
            for key in OUTCOMES:
                counts = Counter(tuple(cells[model, t, arm][key] for arm in ARMS)
                                 for t in self.reg["brief_sha256"] if t != "hint")
                a, h = counts[True, False], counts[False, True]
                expected = dict(agent_only=a, harness_only=h, both=counts[True, True],
                                neither=counts[False, False], ci_pp=interval(a, h))
                self.assertEqual(row["paired"][key], expected)

    def test_physical_billing_and_peak_exposure(self):
        self.assertEqual(self.practice["events"][0]["bill"],
                         dict(model="Terra", number=1, status="provider_error", bound_nanos=2_938_188_000))
        self.assertEqual(self.practice["bound_nanos"], 2_999_605_125)
        exposure, combined = 0, []
        for name, stage in (("practice", self.practice), ("evaluation", self.frozen)):
            bills = [e["bill"] for e in stage["events"]]
            pending, reservations = {}, 0
            for entry in stage["journal"]:
                number, model = entry["number"], entry["model"]
                rate = self.reg["rates_nanos"][model]
                if "reserve" in entry:
                    self.assertEqual(entry["reserve"], self.reg["reserve_nanos"][model])
                    reservations += 1
                    self.assertEqual(number, reservations)
                    self.assertEqual(model, bills[number - 1]["model"])
                    pending[number] = entry["reserve"]
                    exposure += entry["reserve"]
                    self.assertLessEqual(exposure, 45_000_000_000)
                    continue
                self.assertEqual(entry, bills[number - 1])
                self.assertLessEqual(set(entry), {
                    "model", "number", "status", "cost_nanos", "bound_nanos", "input_tokens",
                    "output_tokens", "cached_tokens", "cache_write_tokens", "reasoning_tokens",
                })
                reserved = pending.pop(number)
                if "cost_nanos" in entry:
                    inputs, outputs = entry["input_tokens"], entry["output_tokens"]
                    read, write = entry["cached_tokens"], entry["cache_write_tokens"]
                    ordinary = inputs - read - write
                    charge = (ordinary * rate["ordinary"] + read * rate["read"]
                              + write * rate["write"])
                    output = outputs * rate["output"]
                    cost = charge + output if inputs <= 272_000 else 2 * charge + 3 * output // 2
                    self.assertEqual(entry["cost_nanos"], cost)
                    bound = (220 * inputs * rate["write"] + 165 * output) // 100
                else:
                    self.assertNotEqual(entry["status"], "returned")
                    bound = reserved
                self.assertEqual(entry["bound_nanos"], bound)
                exposure += bound - reserved
            self.assertFalse(pending)
            self.assertEqual(reservations, len(bills))
            self.assertEqual(stage["bound_nanos"], exposure)
            self.check_charges(self.data[name], bills)
            combined.extend(bills)
        self.check_charges(self.data["physical"], combined)
        self.assertEqual(self.data["evaluation"]["metered_nanos"], 1_298_789_250)
        self.assertEqual(self.data["physical"]["unknown_calls"], 7)
        self.assertEqual(exposure, 18_027_817_500)
        self.assertEqual(exposure + 10_244_499_650, self.data["cumulative_bound_nanos"])
        for row in self.data["rows"]:
            for arm in ARMS:
                events = [e for e in self.frozen["events"]
                          if e["arm"] == arm and e["bill"]["model"] == row["model"]]
                self.check_charges(row[arm], [e["bill"] for e in events])
                self.assertEqual(row[arm]["request_ns"], sum(e["elapsed_ns"] for e in events))
                guests = [r for b in self.frozen["branches"]
                          if b["arm"] == arm and b["model"] == row["model"] for r in b["runs"].values()]
                self.assertEqual(row[arm]["guest_runs"], len(guests))
                self.assertEqual(row[arm]["test_ns"], sum(r["elapsed_ns"] for r in guests))

    def check_charges(self, summary, bills):
        self.assertEqual(summary["calls"], len(bills))
        self.assertEqual(summary["statuses"], Counter(e["status"] for e in bills))
        unknown = sum("cost_nanos" not in e for e in bills)
        metered = sum(e.get("cost_nanos", 0) for e in bills)
        self.assertEqual(summary["unknown_calls"], unknown)
        self.assertEqual(summary["metered_nanos"], metered)
        self.assertEqual(summary["cost_nanos"], None if unknown else metered)
        for key in ("input_tokens", "output_tokens", "cached_tokens", "cache_write_tokens",
                    "reasoning_tokens", "bound_nanos"):
            self.assertEqual(summary[key], sum(e.get(key, 0) for e in bills))


if __name__ == "__main__":
    unittest.main()
