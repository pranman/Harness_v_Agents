"""Check the Click story against the frozen choices and post-review grades."""

from decimal import Decimal, ROUND_HALF_UP
import json
import re
import unittest

from public_lab.checks import HELD, PUBLIC
from tools.render_public_comparison import PAGE, PINS, REPORT, REVISION, render


class ClickComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(REPORT.read_bytes())
        cls.pins = json.loads(PINS.read_bytes())
        cls.page = PAGE.read_text(encoding="utf-8")
        cls.study = cls.page.split('<section id="click-repairs"')[1].split("</section>")[0]
        cls.essay = (PAGE.parent / "index.html").read_text(encoding="utf-8")

    def test_frozen_report_rebuilds_the_complete_section(self):
        self.assertEqual(self.page, render(self.page, self.report, self.pins))
        self.assertIn('href="compare.html#click-repairs"', self.essay)
        self.assertIn('href="#click-repairs"', self.page.split('id="explorer"')[0])
        self.assertIn(f'/blob/{REVISION}/results/public-click.json', self.study)
        self.assertIn('href="guide/replicate.html#click-repairs"', self.study)
        self.assertEqual(self.study.count('data-click-model='), 24)
        for changes in (dict(complete=False), dict(grades=self.report["grades"][:-1]),
                        dict(rows=self.report["rows"][:-1])):
            with self.assertRaises(ValueError):
                render(self.page, {**self.report, **changes}, self.pins)

    def test_model_scores_prices_pairs_and_times(self):
        def table(name):
            return self.study.split(f'class="click-{name}"')[1].split('</table>')[0]

        def cells(html, heading):
            row = html.split(f'<th scope="row">{heading}</th>')[1].split('</tr>')[0]
            return re.findall('<td>(.*?)</td>', row)

        for row in self.report["rows"]:
            model = row["model"]
            a, h = row["agent"], row["harness"]
            scaled = Decimal(10) * h["cost_nanos"] / a["cost_nanos"]
            self.assertEqual(cells(table("totals"), model), [
                f'{row["first"]}/8', f'{a["solved"]}/8', f'{h["solved"]}/8',
                f'${scaled.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)}',
            ])
            self.assertEqual(cells(table("pairs"), model), [
                str(row["paired"][k]) for k in ("both", "agent_only", "harness_only", "neither")
            ])
            for arm, data in (("Agent", a), ("Harness", h)):
                self.assertEqual(cells(table("spend"), f"{model} <span>{arm}</span>"), [
                    str(data["calls"]), f'{data["request_ns"]/1e9:.2f}',
                    f'{data["test_ns"]/1e9:.2f}', f'${data["cost_nanos"]/1e9:.6f}',
                ])
        self.assertIn(f'{self.report["frozen"]["elapsed_ns"] / 1e9:.2f} seconds', self.study)
        self.assertIn(f'${self.report["evaluation"]["cost_nanos"]/1e9:.6f}', self.study)

    def test_every_public_and_complete_grade_uses_the_selected_draft(self):
        for grade, pair in zip(self.report["grades"], self.report["frozen"]["pairs"], strict=True):
            task, model = grade["task"], grade["model"]
            panel = self.study.split(f'<details id="click-{task}"')[1].split('</details>')[0]
            pin = self.pins[task]
            self.assertIn(f'/pallets/click/pull/{pin["pr"]}"', panel)
            if pin["issue"]:
                self.assertIn(f'/pallets/click/issues/{pin["issue"]}"', panel)
            row = panel.split(f'data-click-model="{model}"')[1].split("</tr>")[0]
            keys = [grade["agent"]["attempts"][0], grade["agent"]["selected"], grade["harness"]["selected"]]
            for mode, suites in (("full", PUBLIC + HELD), ("available", PUBLIC)):
                expected = []
                for key in keys:
                    mask = self.report["masks"][key]
                    bits = [v for group in suites for v in mask[group]]
                    expected.append(("passed" if all(bits) else "missed", f"{sum(bits)}/{len(bits)}"))
                self.assertEqual(re.findall(rf'class="{mode} (\w+)">([\d/]+)</span>', row), expected)
            self.assertEqual(re.findall(r"<small>(.*?)</small>", row), [
                f'Turn {pair[arm]["selected"]} of {len(pair[arm]["steps"])}' for arm in ("agent", "harness")
            ])

    def test_editorial_examples_keep_first_drafts_and_withheld_failures_separate(self):
        grades = {(g["task"], g["model"]): g for g in self.report["grades"]}
        self.assertEqual(sum(g["first"] for g in grades.values()), 15)
        for arm, total in (("agent", 22), ("harness", 21)):
            self.assertEqual(sum(g[arm]["solved"] for g in grades.values()), total)
            self.assertFalse(any(g["first"] and not g[arm]["solved"] for g in grades.values()))
            self.assertIn(f"{arm} got {total}", self.essay)
            self.assertIn(f"{arm} got {total}", self.study)
        self.assertEqual(sum(row["agent"]["asked_all"] for row in self.report["rows"]), 37)
        self.assertIn("all 37 replies", self.study)
        self.assertIn("alpha<span>!</span>", self.study)
        self.assertIn("alpha\nbeta\ngamma<span>!</span>", self.study)
        for key, group, index in ((("wrapping", "Luna"), "correction", 3),
                                  (("source", "Sol"), "preservation", 1)):
            selected = grades[key]["harness"]
            self.assertTrue(selected["public_pass"])
            self.assertFalse(self.report["masks"][selected["selected"]][group][index])
        for arm, scores in (("agent", [13, 1, 16]), ("harness", [13, 16])):
            attempts = grades["source", "Luna"][arm]["attempts"]
            self.assertEqual([sum(map(sum, self.report["masks"][k].values())) for k in attempts], scores)
