"""Check the deliberately imperfect Click repairs independently of any solver."""

import os
import unittest
from unittest.mock import patch

from blind_lab import variants
from public_lab import cases


# Each pair lists all failed calls, in order, for the partial and regression.
# The group names and one-based indices refer to public_lab/checks.py.
FAILURES = {
    "switches": (["neighbors/1", "neighbors/3", "correction/3"], ["preservation/2"]),
    "maps": (["neighbors/3", "correction/4"], ["preserve/1", "preservation/6"]),
    "cleanup": (["neighbors/1", "correction/2", "correction/4", "correction/6"],
                ["preserve/2", "preservation/4"]),
    "variadic": (["correction/1"], ["preservation/3"]),
    "source": (["neighbors/1", "correction/1", "correction/2"], ["preservation/2"]),
    "wrapping": (["neighbors/2", "correction/3"], ["preservation/3"]),
    "activation": (["neighbors/1", "correction/3"], ["preservation/4"]),
    "callbacks": (["neighbors/1", "correction/4"],
                  ["preserve/1", "preservation/1", "preservation/2", "preservation/3"]),
}


class PanelTests(unittest.TestCase):
    def test_scored_tickets_only_and_unique_pins(self):
        self.assertEqual(set(variants.EDITS), set(cases.task_ids()))
        self.assertEqual(set(FAILURES), set(variants.EDITS))
        pins = set()
        for task, edits in variants.EDITS.items():
            self.assertEqual(set(edits), {"partial", "regression"})
            for edit in edits.values():
                self.assertNotEqual(edit.before, edit.after)
                self.assertNotIn("\n", edit.before + edit.after)
                self.assertRegex(edit.sha256, "^[0-9a-f]{64}$")
                self.assertNotIn(edit.sha256, (cases.PINS[task]["base_sha256"],
                                               cases.PINS[task]["fixed_sha256"]))
                pins.add(edit.sha256)
        self.assertEqual(len(pins), 16)
        with self.assertRaises(KeyError):
            variants.variants(cases.PRACTICE)

    @patch.object(variants, "snapshot")
    def test_verify_target_and_entire_bundle(self, snapshot):
        edit = variants.EDITS["maps"]["partial"]
        lines = [""] * edit.line
        snapshot.return_value = {"click/core.py": "\n".join(lines)}
        with self.assertRaisesRegex(variants.Inconclusive, "unexpected source"):
            variants.variants("maps")
        lines[-1] = "                    " + edit.before
        snapshot.return_value = {"click/core.py": "\n".join(lines)}
        with self.assertRaisesRegex(variants.Inconclusive, "digest mismatch"):
            variants.variants("maps")
        snapshot.assert_called_with("maps", "fixed")


@unittest.skipUnless(os.environ.get("BLIND_WASI_TESTS") == "1",
                     "opt in after preparing WASI and the upstream Click snapshots")
class HistoricalTests(unittest.TestCase):
    def test_both_controls_and_both_variants_against_all_callers(self):
        total = 0
        for task in cases.task_ids():
            rows = cases._rows(task, cases.PUBLIC + cases.HELD)
            total += len(rows)
            # Certify the baseline labels in the same environment. The parent
            # passes exactly the guards, the upstream fix passes every call.
            self.assertEqual(cases.check(task)["fixed"], len(rows))
            bundles = variants.variants(task)
            for i, kind in enumerate(("partial", "regression")):
                with self.subTest(task=task, kind=kind):
                    results = cases._grade(task, bundles[kind], rows)
                    failed = [r for r in results if not r["passed"]]
                    self.assertEqual([r["id"].split("/", 1)[1] for r in failed], FAILURES[task][i])
                    groups = {r["suite"] for r in failed}
                    if kind == "partial":
                        self.assertIn("correction", groups)
                        self.assertLessEqual(groups, {"neighbors", "correction"})
                    else:
                        self.assertIn("preservation", groups)
                        self.assertLessEqual(groups, {"preserve", "preservation"})
        self.assertEqual(total, 143)
