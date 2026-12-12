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

    def test_cover_tallies(self):
        counts = [self.data["accounts"][arm]["exact"] for arm in "ABD"]
        labels = re.findall(r"<b>(\d+)</b> / 48", self.cover)
        self.assertEqual(list(map(int, labels)), counts)
        widths = re.findall(r'<clipPath id="\w+"><rect width="(\d+)"', self.cover)
        self.assertEqual(list(map(int, widths)), [n * 15 for n in counts])
        path = re.search(r'<path id="strokes" d="(.+?)"', self.cover)[1]
        self.assertEqual(path.count("M"), self.data["builds"])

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
