"""Ensure the deployable site describes the checked-in public rehearsal."""

import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "results" / "chapter-01.json"
SITE = ROOT / "site"


def bundle(summary):
    # Split the list after each assignment to keep changes reviewable in Git.
    data = json.dumps(summary, ensure_ascii=True).replace("}, {", "},\n  {")
    return "const rehearsal = " + data + ";\n"


class SiteRecordTests(unittest.TestCase):
    def test_saved_rehearsal(self):
        record = json.loads(RECORD.read_text(encoding="utf-8"))
        summary = record["summary"]
        self.assertEqual((SITE / "record.js").read_text(encoding="utf-8"), bundle(summary))
        self.assertEqual((summary["kind"], summary["decision"]), ("rehearsal", "inconclusive"))
        self.assertEqual(summary["repeats"], 2)
        self.assertEqual(len(summary["tickets"]), 9)
        self.assertEqual(record["protocol"]["quality"], {"minimum_automatic": 0.8, "maximum_unsafe": 0})
        self.assertEqual(record["analysis"]["requires_review"], ["donation", "station", "studio"])
        html = (SITE / "evidence.html").read_text(encoding="utf-8")
        self.assertRegex(html, r"/blob/[a-f0-9]{40}/results/chapter-01\.json")
        script = (SITE / "evidence.js").read_text(encoding="utf-8")
        for ticket in summary["tickets"]:
            self.assertIn(ticket["id"] + ": ", script)
        for arm in "ABCD":
            rows = [row for row in summary["outcomes"] if row["arm"] == arm]
            self.assertEqual(len(rows), 18)
            self.assertEqual(
                {(r["repeat"], r["ticket"]) for r in rows},
                {(i, t["id"]) for i in (1, 2) for t in summary["tickets"]},
            )
            counts = Counter(row["grade"] for row in rows)
            counts.update({"assigned": len(rows), "model_calls": 0})
            self.assertEqual(counts, Counter(summary["arms"][arm]))
