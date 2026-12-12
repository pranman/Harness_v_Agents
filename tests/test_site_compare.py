"""Check every number used in the chart and in the script-free reference tables."""

from decimal import Decimal, ROUND_HALF_UP
import json
import re
import unittest

from tools.package_site import ASSETS
from tools.render_comparison import REPORT, SITE, bundle, project, reference, relative_prices


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.page = (SITE / "compare.html").read_text(encoding="utf-8")
        cls.script = (SITE / "measurements.js").read_text(encoding="utf-8")

    def test_rebuild_matches_release(self):
        tasks = project(self.data)
        self.assertEqual(self.script, bundle(tasks))
        self.assertEqual(self.page.count(reference(tasks)), 1)
        self.assertTrue({"compare.html", "compare.css", "compare.js", "measurements.js"} <= set(ASSETS))
        self.assertRegex(self.page, r"/blob/[a-f0-9]{40}/results/matrix\.json")
        self.assertIn('id="numbers" open', self.page)

    def test_displayed_counts_spend_and_uncertainty(self):
        tasks = json.loads(self.script.split("const measurements = ")[1].strip().removesuffix(";"))
        self.assertEqual(len(tasks), 13)
        self.assertEqual(self.page.count("<tbody id="), 39)
        for row in self.data["rows"]:
            with self.subTest(chapter=row["chapter"], model=row["model"]):
                key = row["chapter"]
                model = row["model"]
                task = tasks[key]
                self.assertEqual(task["n"], row["n"])
                self.assertEqual(task["reviews"], row["needs_review"])
                self.assertEqual(task["fixed"], (row["baseline"] or {}).get("exact"))
                self.assertIn("workbench.html#chapter-" + key, self.page)
                score = task["scores"][model]
                self.assertEqual(score["pair"], row["paired"])
                marker = f'<tbody id="{model.lower()}-{key}">'
                body = self.page.split(marker)[1].split("</tbody>")[0]
                rows = re.findall("<tr>(.*?)</tr>", body)
                self.assertEqual(len(rows), 2)
                for index, arm in enumerate(("agent", "harness")):
                    actual = row[arm]
                    for field in ("exact", "failed", "correct_reviews", "calls",
                                  "unknown_calls", "cost_nanos", "recommended"):
                        self.assertEqual(score[arm][field], actual[field])
                    price = "Unknown" if actual["unknown_calls"] else f'{actual["cost_nanos"] / 1e9:.6f}'
                    a, h = row["agent"]["cost_nanos"], row["harness"]["cost_nanos"]
                    scaled = "Unknown"
                    if a and h is not None:
                        value = Decimal(10) * actual["cost_nanos"] / a
                        scaled = f'${value.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)}'
                    self.assertEqual(score["relative"][arm], scaled)
                    self.assertEqual(re.findall("<td>(.*?)</td>", rows[index]), [
                        str(actual["exact"]), str(row["paired"][arm + "_only"]), str(actual["calls"]), scaled, price,
                    ])

    def test_price_scale_uses_the_same_workload_and_rounds_only_at_the_end(self):
        for a, h in [(0, 1), (0, 0), (None, 1), (1, None)]:
            self.assertEqual(set(relative_prices(a, h).values()), {"Unknown"})
        for a, h, expected in [(1, 0, "$0.00"), (5, 5, "$10.00"), (4, 5, "$12.50"),
                               (2000, 1011, "$5.06"), (23416000, 13364000, "$5.71")]:
            self.assertEqual(relative_prices(a, h), {"agent": "$10.00", "harness": expected})

    def test_ticket_illustration_survives_without_scripts(self):
        page = (SITE / "index.html").read_text(encoding="utf-8")
        figure = page.split('<figure class="routes">')[1].split("</figure>")[0]
        self.assertIn("tickets.svg", ASSETS)
        self.assertIn('src="tickets.svg"', figure)
        self.assertIn('id="send-ticket" hidden', figure)
        self.assertIn('id="path-summary" role="status"', figure)
        self.assertIn('id="ticket-count">3 tickets', figure)
        self.assertEqual(re.findall(r"(\d+) model calls", figure), ["3", "0"])
        self.assertIn("In this example", figure)
        self.assertIn("write and test the program once", figure)

    def test_homepage_example_and_totals_match_the_public_sample(self):
        page = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertTrue({"article.css", "article.js"} <= set(ASSETS))
        self.assertIn('href="#choose"', page)
        self.assertIn('id="all-tasks" href="compare.html"', page)
        self.assertIn('href="guide/replicate.html"', page)
        self.assertIn('src="measurements.js"', page)
        data = self.data["rows"]
        synthetic = [r for r in data if r["chapter"] != "15"]
        click = [r for r in data if r["chapter"] == "15"]
        self.assertEqual((len(synthetic), len(click)), (36, 3))
        self.assertTrue(all(r["agent"]["exact"] == r["harness"]["exact"] == 2 for r in click))
        ties = sum(r["agent"]["exact"] == r["harness"]["exact"] for r in synthetic)
        self.assertIn(f"{len(synthetic)} comparisons, of which {ties} were ties", page)
        harness = sum(r["agent"]["exact"] < r["harness"]["exact"] for r in synthetic)
        self.assertIn(f"The harness got more right in {harness}", page)
        leads = [r for r in synthetic if r["agent"]["exact"] > r["harness"]["exact"]]
        self.assertEqual(len(leads), 2)
        for row in leads:
            self.assertEqual(row["agent"]["exact"] - row["harness"]["exact"], 1)
            self.assertIn(f'compare.html#{row["model"].lower()}-{row["chapter"]}', page)
        priced = [r for r in data if all(r[a]["cost_nanos"] is not None for a in ("agent", "harness"))]
        self.assertTrue(all(r["agent"]["cost_nanos"] > r["harness"]["cost_nanos"] for r in priced))
        self.assertIn(f"In all {len(priced)} where I had usage figures for both", page)

    def test_essay_examples_link_to_the_same_measurements(self):
        page = (SITE / "index.html").read_text(encoding="utf-8")
        table = page.split('<table class="examples">')[1].split("</table>")[0]
        self.assertIn('href="compare.html">Compare all 13 tasks', page)
        rows = re.findall(r'<tr>\s*<th scope="row">(.+?)</tr>', table, re.S)
        data = {f'{r["model"].lower()}-{r["chapter"]}': r for r in self.data["rows"]}
        self.assertEqual(len(rows), 3)
        for html, anchor in zip(rows, ["sol-12", "luna-04", "sol-03"]):
            record = data[anchor]
            with self.subTest(anchor=anchor):
                self.assertIn(f'href="compare.html#{anchor}"', html)
                self.assertIn(f'<small>{record["model"]}</small>', html)
                self.assertIn(f'id="{anchor}"', self.page)
                cells = re.findall(r"<td><b>(\d+/\d+)</b> (\$[\d.]+)</td>", html)
                self.assertEqual(len(cells), 2)
                for arm, (correct, price) in zip(("agent", "harness"), cells):
                    actual = record[arm]
                    self.assertEqual(correct, f'{actual["exact"]}/{record["n"]}')
                    self.assertEqual(actual["unknown_calls"], 0)
                    cost = Decimal(10) * actual["cost_nanos"] / record["agent"]["cost_nanos"]
                    self.assertEqual(price, f'${cost.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)}')
        logs = data["sol-03"]
        self.assertEqual(logs["agent"]["exact"], logs["harness"]["exact"])
        self.assertIn(f'The agent made {logs["agent"]["calls"]} model calls.', page)
        self.assertIn(f'The harness made {logs["harness"]["calls"]}.', page)

    def test_partial_usage_and_incomplete_pairs(self):
        self.assertIn("Unknown", self.page)
        data = json.loads(REPORT.read_text(encoding="utf-8"))
        arm = next(row["agent"] for row in data["rows"] if row["agent"]["unknown_calls"])
        arm["cost_nanos"] = arm["metered_nanos"]
        with self.assertRaises(ValueError):
            project(data)
        with self.assertRaises(ValueError):
            project({**data, "rows": data["rows"][:-1]})
