"""The chart opens on the same complete comparison as the plain article."""

import json
import re
import unittest

from tools.render_comparison import REPORT, SITE


class ComparisonOpeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (SITE / "compare.html").read_text(encoding="utf-8")
        cls.rows = json.loads(REPORT.read_text(encoding="utf-8"))["rows"]

    def test_first_example_is_a_complete_synthetic_task(self):
        lead = self.page.split('<section id="explorer"')[0]
        href = re.search(r'id="example" href="#([a-z]+)-(\d+)"', lead)
        self.assertEqual(href.groups(), ("sol", "12"))
        record = next(r for r in self.rows if (r["model"].lower(), r["chapter"]) == href.groups())
        a, h = record["agent"], record["harness"]
        for arm in (a, h):
            self.assertEqual(arm["failed"], 0)
            self.assertEqual(arm["unknown_calls"], 0)
            self.assertEqual(arm["statuses"], {"returned": arm["calls"]})
            self.assertEqual(arm["recommended"], record["n"])
        self.assertGreater(h["exact"], a["exact"])
        self.assertLess(h["cost_nanos"], a["cost_nanos"])
        self.assertIn(f'{h["exact"]} out of {record["n"]} right instead of {a["exact"]}', lead)
        self.assertIn(f'{h["calls"]} model calls instead of {a["calls"]}', lead)
        self.assertIn(f'${10 * h["cost_nanos"] / a["cost_nanos"]:.2f}', lead)

    def test_all_agent_leads_retain_direct_links(self):
        links = re.findall(r'href="#([a-z]+-\d+)"', self.page)
        agent_leads = [
            f'{r["model"].lower()}-{r["chapter"]}' for r in self.rows
            if r["agent"]["exact"] > r["harness"]["exact"]
        ]
        self.assertEqual(links, ["sol-12", *agent_leads])
