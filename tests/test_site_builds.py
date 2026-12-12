"""Match the cover, experiment and practice log to the published data."""

import json
from pathlib import Path
import re
import unittest

from harness_lab.triage.exercise import LOG
from test_site_pilot import rows


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


class BuildSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "results/chapter-03-live.json").read_text(encoding="utf-8"))
        cls.study = (SITE / "builds.html").read_text(encoding="utf-8")
        cls.cover = (SITE / "index.html").read_text(encoding="utf-8")
        cls.follow = (SITE / "confirmation.html").read_text(encoding="utf-8")

    def test_original_build_tallies(self):
        counts = [self.data["accounts"][arm]["exact"] for arm in "ABD"]
        labels = re.findall(r"<b>(\d+)</b> / 48", self.study)
        self.assertEqual(list(map(int, labels)), counts)
        widths = re.findall(r'<clipPath id="\w+"><rect width="(\d+)"', self.study)
        self.assertEqual(list(map(int, widths)), [n * 15 for n in counts])
        path = re.search(r'<path id="strokes" d="(.+?)"', self.study)[1]
        self.assertEqual(path.count("M"), self.data["builds"])

    def test_follow_up_uses_the_fresh_builds_and_both_decision_rules(self):
        result = json.loads((ROOT / "results/chapter-03-confirmation.json").read_text(encoding="utf-8"))
        self.assertFalse(result["development"])
        self.assertEqual(result["builds"], 60)
        self.assertFalse(result["superiority"])
        self.assertTrue(result["secondary"]["passed"])
        for key, label in ((result["delta_points"], "percentage points"),
                           (result["secondary"]["standard_reduction_pct"], "%")):
            self.assertIn(f"{key:.2f} {label}".replace(" %", "%"), self.follow)
        self.assertIn(" to ".join(f"+{x:.2f}" for x in result["interval"]), self.follow)
        savings = result["secondary"]["savings_interval"]
        self.assertIn(" to ".join(f"{x:.2f}%" for x in savings), self.follow)
        totals = rows(self.follow, "decisions")
        groups = rows(self.follow, "confirmation-groups")
        self.assertEqual((len(totals), len(groups)), (4, 4))
        for i, arm in enumerate(("A2", "B2", "D2", "B1")):
            actual = result["accounts"][arm]
            self.assertEqual(totals[i][0].split()[0], arm)
            self.assertEqual(totals[i][1:], [
                str(actual["diagnosed"]), str(actual["review"]),
                f'{actual["exact"]} / 60', str(actual["calls"]),
            ])
            names = ("short", "wide", "joined", "double", "missing")
            self.assertEqual(groups[i], [arm, *(
                str(result["exact_by_group"][key][arm]) for key in names
            )])
        self.assertRegex(self.follow, r"/blob/[a-f0-9]{40}/results/chapter-03-confirmation\.json")
        self.assertRegex(self.follow, r"/blob/[a-f0-9]{40}/docs/BUILD_CONFIRMATION\.md")
        self.assertIn("test_confirmation_totals.py", self.follow)

    def test_homepage_marks_count_decisions_and_labels_count_calls(self):
        result = json.loads((ROOT / "results/chapter-03-confirmation.json").read_text(encoding="utf-8"))
        path = re.search(r'<path id="strokes" d="(.+?)"', self.cover)[1]
        self.assertEqual(path.count("M"), result["builds"])
        scores = re.findall(r'<div class="score">(.*?)</div>', self.cover, re.S)
        self.assertEqual(len(scores), 3)
        for arm, score in zip(("A2", "B2", "D2"), scores):
            actual = result["accounts"][arm]
            self.assertEqual(re.findall(r'<b>([0-9]+)</b>', score),
                             [str(actual["exact"]), str(actual["calls"])])
            self.assertIn(f'<clipPath id="{arm}"><rect width="{actual["exact"] * 12}"', score)

    def test_published_totals(self):
        outcomes = rows(self.study, "build-outcomes")
        errors = rows(self.study, "build-errors")
        groups = rows(self.study, "build-groups")
        self.assertEqual((len(outcomes), len(errors), len(groups)), (3, 3, 3))
        for i, arm in enumerate("ABD"):
            record = self.data["accounts"][arm]
            self.assertEqual(outcomes[i][0][0], arm)
            self.assertEqual(outcomes[i][1:], [
                str(record["diagnosed"]), str(record["review"]), f'{record["exact"]} / 48',
            ])
            self.assertEqual(errors[i], [arm, *(str(record[key]) for key in
                                                ("wrong", "guess", "unnecessary", "failure"))])
            groups_in_order = ("short", "busy", "double", "truncated")
            self.assertEqual(groups[i], [arm, *(
                str(self.data["by_group"][key][arm]["exact"]) for key in groups_in_order
            )])

    def test_scope_and_reproduction(self):
        pair = self.data["comparison"]
        self.assertEqual(pair["reliability_advantage"], "B")
        self.assertFalse(pair["lower_inference_spend_B"])
        self.assertIn(f'{pair["exact_delta_points"]:g} percentage points', self.study)
        self.assertIn(" to ".join(f"+{x:.1f}" for x in pair["exact_interval"]), self.study)
        self.assertRegex(self.study, r"/blob/[a-f0-9]{40}/results/chapter-03-live\.json")
        self.assertIn("test_triage_totals.py", self.study)
        self.assertIn("python tools/check_build_interval.py", self.study)
        self.assertRegex(self.study, r"/blob/[a-f0-9]{40}/docs/BUILD_LOGS\.md#can-we-check-")
        practice = re.findall(r'<li value="\d+"><code>(.*?)</code></li>', self.study)
        self.assertEqual(practice, list(LOG))
