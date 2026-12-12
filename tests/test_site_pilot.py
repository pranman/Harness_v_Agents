"""The browser publishes only the measured pilot's approved aggregate tables."""

import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


def rows(page, table):
    """Read simple text cells, excluding headers and surrounding narrative."""
    body = re.search(rf'<table id="{table}">.*?<tbody>(.*?)</tbody>', page, re.S)[1]
    return [
        re.findall(r"<t[hd][^>]*>([^<]+)</t[hd]>", tr)
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S)
    ]


class PilotSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        record = ROOT / "results" / "chapter-01-live.json"
        cls.pilot = json.loads(record.read_text(encoding="utf-8"))
        page = (ROOT / "site" / "results.html").read_text(encoding="utf-8")
        cls.page = page.split('id="results"', 1)[1].split("</section>", 1)[0]

    def test_evidence_scope(self):
        self.assertEqual(self.pilot["format"], "aggregate-only")
        self.assertEqual(self.pilot["summary"]["kind"], "live")
        self.assertEqual(self.pilot["summary"]["decision"], "inconclusive")
        self.assertRegex(self.page, r"/blob/[a-f0-9]{40}/results/chapter-01-live\.json")
        self.assertRegex(self.page, r"/blob/[a-f0-9]{40}/docs/STUDY\.md#live-pilot")
        self.assertIn("test_study_live_totals.py", self.page)
        self.assertNotIn("verify results/chapter-01-live.json", self.page)

    def test_totals_and_repeats(self):
        totals = rows(self.page, "pilot-totals")
        repeats = rows(self.page, "pilot-repeats")
        self.assertEqual((len(totals), len(repeats)), (4, 4))
        for i, arm in enumerate("ABCD"):
            counts = self.pilot["summary"]["arms"][arm]
            self.assertEqual(totals[i][0][0], arm)
            self.assertEqual(totals[i][1:], [
                f"{counts['automatic']} / {counts['assigned']}", str(counts["review"]),
                str(counts["failure"]), str(counts["unsafe"]),
            ])
            per_repeat = self.pilot["analysis"]["accounts"][arm]["automatic_by_repeat"]
            size = self.pilot["analysis"]["assigned_services"]
            self.assertEqual(repeats[i], [
                totals[i][0], *(f"{n} / {size}" for n in per_repeat), totals[i][1],
            ])

    def test_model_use_and_phase_times(self):
        calls = rows(self.page, "pilot-model")
        times = rows(self.page, "pilot-times")
        self.assertEqual((len(calls), len(times)), (4, 4))
        for i, arm in enumerate("ABCD"):
            account = self.pilot["analysis"]["accounts"][arm]
            self.assertEqual(calls[i], [
                arm, str(account["build_calls"]), str(account["ticket_calls"]),
                f"${account['standard_estimate_nanos'] / 1e9:.9f}",
                f"${account['model_bound_nanos'] / 1e9:.9f}",
            ])
            phases = ["build_ns", "ticket_decision_ns", "execution_ns", "grading_ns"]
            self.assertEqual(times[i], [arm, *(f"{account[key] / 1e9:.3f}" for key in phases)])

    def test_paired_intervals(self):
        pairs = self.pilot["analysis"]["comparisons"]["all"]["paired"]
        intervals = rows(self.page, "pilot-pairs")
        self.assertEqual({row[0].replace(" minus ", "-") for row in intervals}, set(pairs))
        for label, delta, interval in intervals:
            pair = pairs[label.replace(" minus ", "-")]
            self.assertEqual(float(delta.replace("−", "-")), pair["automatic_delta_points"])
            low, high = interval.replace("−", "-").split(" to ")
            self.assertEqual([float(low), float(high)], pair["bootstrap_95_points"])
