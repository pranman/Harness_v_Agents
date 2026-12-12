"""Check the second Click comparison against the saved submissions and grades."""

from decimal import Decimal, ROUND_HALF_UP
from html import unescape
import json
import re
import unittest

from tools.render_blind_comparison import PAGE, PINS, REPORT, REVISION, interrupted, render


def cells(table, label):
    row = table.split(f'<th scope="row">{label}</th>')[1].split('</tr>')[0]
    return re.findall('<td>(.*?)</td>', row)


class BlindComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(REPORT.read_bytes())
        cls.pins = json.loads(PINS.read_bytes())
        cls.page = PAGE.read_text(encoding="utf-8")
        cls.study = cls.page.split('<section id="self-tests"')[1].split("</section>")[0]
        cls.essay = (PAGE.parent / "index.html").read_text(encoding="utf-8")

    def test_published_study_rebuilds_and_keeps_the_first_comparison(self):
        self.assertEqual(render(self.page, self.report, self.pins), self.page)
        self.assertIn('href="compare.html#click-repairs"', self.essay)
        self.assertIn('href="compare.html#self-tests"', self.essay)
        self.assertIn('href="#self-tests"', self.page.split('id="explorer"')[0])
        self.assertIn('href="guide/replicate.html#self-tests"', self.study)
        self.assertRegex(REVISION, r"^[0-9a-f]{40}$")
        for source in ("results/blind-click.json", "blind_lab/PROTOCOL.md", "docs/BLIND_CLICK.md",
                       "blind_lab/VARIANTS.md", "blind_lab/registration.json", "docs/BLIND_PRACTICE.md"):
            self.assertIn(f'/blob/{REVISION}/{source}', self.study)
        for key in ("grades", "scores", "rows"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                render(self.page, {**self.report, key: self.report[key][:-1]}, self.pins)

    def test_totals_and_paired_comparisons(self):
        labels = {
            "clean": "Tests reproduced the bug",
            "solved": "Patch passed my checks",
            "joint": "Both, plus the model’s own tests",
            "partial": "Caught the incomplete fix",
            "regression": "Caught the regression",
        }
        outcomes = {(s["model"], s["task"], s["arm"]): s for s in self.report["scores"]}
        self.assertEqual(len(outcomes), 48)
        totals = self.study.split('class="self-totals"')[1].split("</table>")[0]
        subset = self.study.split('class="self-subset"')[1].split("</table>")[0]
        frozen = self.report["frozen"]
        dropped = {(e["bill"]["model"], e["task"]) for e in frozen["events"]
                   if e["bill"]["status"] not in ("returned", "incomplete", "invalid_text")}
        dropped.update((b["model"], b["task"]) for b in frozen["branches"]
                       if not b["steps"] or b["stop"] == "controller_stop")
        self.assertGreater(len(dropped), 0)
        intervals = self.study.split('class="self-differences"')[1].split("</table>")[0]
        for key, label in labels.items():
            counts = [sum(s[key] for s in outcomes.values() if s["arm"] == a)
                      for a in ("agent", "harness")]
            self.assertEqual(cells(totals, label), [f"{v}/24" for v in counts])
            kept = [sum(s[key] for (m, t, a), s in outcomes.items()
                        if a == arm and (m, t) not in dropped) for arm in ("agent", "harness")]
            self.assertEqual(cells(subset, label), [f"{v}/{24-len(dropped)}" for v in kept])
            differences = []
            for row in self.report["rows"]:
                model = row["model"]
                pairs = [(s[key], outcomes[m, t, "harness"][key])
                         for (m, t, a), s in outcomes.items() if m == model and a == "agent"]
                self.assertEqual(len(pairs), 8)
                table = self.study.split(f'<caption>{model} · Eight pairs')[1].split("</table>")[0]
                self.assertEqual(cells(table, label), [
                    str(pairs.count(pair)) for pair in [(1, 1), (1, 0), (0, 1), (0, 0)]
                ])
                delta = 12.5 * sum(h - a for a, h in pairs)
                low, high = row["paired"][key]["ci_pp"]
                differences.append(f'{delta:g}<small>{low:g} to {high:g}</small>')
            self.assertEqual(cells(intervals, label), differences)

    def test_unusable_model_answers_still_count_as_attempts(self):
        branch = {"stop": "failed_call", "steps": [{"call": 1}]}
        for status in ("incomplete", "invalid_text", "provider_error", "http_429", "timeout"):
            event = {"bill": {"status": status, "cost_nanos": 1}}
            self.assertEqual(interrupted(branch, [event]), status not in ("incomplete", "invalid_text"))
        self.assertFalse(interrupted({"stop": "limit", "steps": branch["steps"]},
                                     [{"bill": {"status": "returned", "cost_nanos": 1}, "action": None}]))
        self.assertTrue(interrupted({"steps": [], "stop": "controller_stop"}, []))

    def test_explanations_follow_the_actual_disagreements(self):
        frozen = self.report["frozen"]
        scores = {(s["model"], s["task"], s["arm"]): s for s in self.report["scores"]}
        self.assertEqual(self.report["evaluation"]["statuses"],
                         {"returned": 252, "provider_error": 6, "incomplete": 2})
        failed = [e["arm"] for e in frozen["events"] if e["bill"]["status"] == "provider_error"]
        self.assertEqual(failed.count("harness"), 5)
        self.assertEqual(sum(e["action"] is None and e["bill"]["status"] == "returned"
                             for e in frozen["events"]), 31)
        self.assertIn("Six requests failed, five", self.essay)
        self.assertIn("31 of those", self.study)
        self.assertIn("5 with the agent and 7 with the harness", self.essay)
        self.assertTrue(all(s["own_pass"] for s in scores.values() if s["solved"]))
        failed_checks = [s["arm"] for s in scores.values() if s["own_pass"] and not s["solved"]]
        self.assertEqual((len(failed_checks), failed_checks.count("agent")), (15, 9))
        self.assertIn("15 of them failed my checks", self.study)
        successes = [{(m, t) for (m, t, a), s in scores.items() if s["joint"] and a == arm}
                     for arm in ("agent", "harness")]
        agent, harness = successes
        self.assertEqual(len(agent & harness), 4)
        self.assertEqual(agent - harness, {("Luna", "source")})
        self.assertEqual(harness - agent, {("Luna", "maps"), ("Terra", "cleanup"), ("Sol", "cleanup")})
        for model in ("Terra", "Sol"):
            cleanup = scores[model, "cleanup", "agent"]
            self.assertTrue(cleanup["solved"] and cleanup["false_failure"])
        for arm, passed in (("agent", 14), ("harness", 19)):
            maps = scores["Luna", "maps", arm]
            self.assertTrue(maps["own_pass"] and maps["clean"])
            self.assertEqual((maps["checks_passed"], maps["checks"]), (passed, 19))
            self.assertFalse(maps["partial"])
            self.assertEqual(maps["regression"], arm == "harness")
            files = scores["Sol", "variadic", arm]
            self.assertEqual((files["joint"], files["checks_passed"]), (True, 19))
            self.assertEqual((files["partial"], files["regression"]), (arm == "agent",) * 2)
        self.assertEqual({m for (m, t, a), s in scores.items() if a == "agent" and s["regression"]},
                         {"Sol"})

    def test_model_scores_cost_and_time_for_each_workflow(self):
        spend = self.study.split('class="click-spend"')[1].split("</table>")[0]
        models = self.study.split('class="self-models"')[1].split("</table>")[0]
        for row in self.report["rows"]:
            for arm in ("agent", "harness"):
                data = row[arm]
                label = f'{row["model"]} <span>{arm.title()}</span>'
                nanos = data["cost_nanos"]
                self.assertEqual(cells(spend, label), [
                    str(data["calls"]), f'{data["request_ns"]/1e9:.2f}',
                    f'{data["test_ns"]/1e9:.2f}', "Unknown" if nanos is None else f'${nanos/1e9:.6f}',
                ])
                price = "Unknown"
                if row["agent"]["cost_nanos"] and row["harness"]["cost_nanos"] is not None:
                    scaled = Decimal(10) * nanos / row["agent"]["cost_nanos"]
                    price = f'${scaled.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)}'
                values = [f'{data[k]}/8' for k in ("clean", "solved", "joint")]
                self.assertEqual(cells(models, label), [*values, price])
        self.assertIn(f'{self.report["frozen"]["elapsed_ns"]/1e9:.2f} seconds', self.study)
        for field in ("input_tokens", "output_tokens"):
            self.assertIn(f'{self.report["evaluation"][field]:,}', self.study)
        practice = self.report["practice"]
        self.assertIsNone(practice["cost_nanos"])
        self.assertIn(f'${practice["bound_nanos"]/1e9:.9f} against my budget', self.study)

    def test_all_authored_tests_and_independent_checks(self):
        self.assertIn('id="self-filter" hidden', self.study)
        self.assertEqual(self.study.count('data-self-task='), 8)
        self.assertEqual(self.study.count('data-self-model='), 24)
        statuses = {"pass": "Pass", "assertion": "Fail", "error": "Error", "invalid": "Invalid"}
        for branch, grade in zip(self.report["frozen"]["branches"], self.report["grades"], strict=True):
            task, model, arm = (branch[k] for k in ("task", "model", "arm"))
            panel = self.study.split(f'data-self-task="{task}"')[1].split('</div></div></details>')[0]
            self.assertIn(f'/pallets/click/pull/{self.pins[task]["pr"]}"', panel)
            section = panel.split(f'data-self-model="{model}"')[1].split('</details>')[0]
            index = 0 if arm == "agent" else 1
            for label, suites in [("Failing calls fixed", ("repro", "neighbors", "correction")),
                                  ("Working calls preserved", ("preserve", "preservation"))]:
                checks = [c["passed"] for c in grade["checks"] if c["suite"] in suites]
                expected = f'{sum(checks)}/{len(checks)}' if branch["patch"] else "No patch"
                self.assertEqual(cells(section, label)[index], expected)
            tests = section.split(f'<p class="{arm}"><strong>')[1].split('</table>')[0]
            if not branch["tests"]:
                self.assertIn('No tests submitted.', tests)
                continue
            display = re.findall(r'scope="rowgroup">(.+?)</th></tr><tr>(.+?)</tr>', tests)
            actual = {unescape(name): re.findall('<td>(.*?)</td>', row) for name, row in display}
            expected = {}
            for i, target in enumerate(("base", "fixed", "submission", "partial", "regression")):
                if target == "submission" and not branch["patch"]:
                    continue
                for test in grade["tests"][target]:
                    name = "Test suite" if test["name"] == "<suite>" else test["name"]
                    expected.setdefault(name, ["–"] * 5)[i] = statuses[test["status"]]
            self.assertEqual(actual, expected, (task, model, arm))
