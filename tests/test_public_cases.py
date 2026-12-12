"""Offline unit checks and an explicit integration run against historical Click."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from public_lab import cases, probes, runtime, snapshots


class SourceTests(unittest.TestCase):
    def test_corrupt_cache_cannot_supply_a_ticket(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(snapshots, "CACHE", Path(tmp)):
            with self.assertRaises(snapshots.Inconclusive):
                cases.sources("hint")
            (Path(tmp) / (cases.PINS["hint"]["base"] + ".json")).write_bytes(b"{}")
            with self.assertRaisesRegex(snapshots.Inconclusive, "source digest"):
                cases.context("hint")

    def test_manifest_and_practice_are_separate(self):
        tasks = cases.task_ids()
        self.assertNotIn(cases.PRACTICE, tasks)
        self.assertEqual(len(tasks), 8)
        names = set(tasks + [cases.PRACTICE])
        for mapping in (cases.ORACLE, cases.INPUTS, cases.PINS, cases.BRIEFS):
            self.assertEqual(set(mapping), names)
        manifest = cases.manifest()
        for task in names:
            self.assertRegex(manifest["pins"][task]["fixed"], "^[0-9a-f]{40}$")
            rows = cases._rows(task, cases.PUBLIC + cases.HELD)
            self.assertEqual(len({r[0] for r in rows}), len(rows))
            self.assertEqual(len({repr(r[2]) for r in rows}), len(rows))
            for group in cases.PUBLIC + cases.HELD:
                self.assertTrue(manifest["suites"][task][group])

    def test_bounded_patch_and_original_line_numbers(self):
        files = {"click/base.py": "a\nb\nc\n\fkeep\n", "click/other.py": "x\n"}
        edits = [["click/base.py", 2, 3, "z"], ["base.py", 1, 1, "a\nnew\n"],
                 ["other.py", 1, 1, ""]]
        self.assertEqual(cases.apply_patch(files, json.dumps(edits)),
                         {"click/base.py": "a\nnew\nz\n\fkeep\n", "click/other.py": ""})
        self.assertEqual(files["click/other.py"], "x\n")
        self.assertEqual(cases.apply_patch(files, "[]"), files)

    def test_invalid_edits_do_not_become_guest_source(self):
        files = {"click/base.py": "a\nb\n"}
        valid = ["base.py", 1, 1, "x"]
        for bad in (None, True, [None], [valid] * 33, [valid, ["click/base.py", 1, 2, ""]],
                    [["bad.py", 1, 1, ""]], [["../base.py", 1, 1, ""]],
                    [["base.py", True, 1, "x"]], [["base.py", 0, 1, ""]],
                    [["base.py", 1, 3, ""]], [["base.py", 2, 1, ""]],
                    [["base.py", 1, 1, "\0"]], [["base.py", 1, 1, "\ud800"]],
                    [["base.py", 1, 1, "x" * 24_000]]):
            with self.subTest(bad=repr(bad)[:100]), self.assertRaises(ValueError):
                cases.apply_patch(files, json.dumps(bad))
        with patch.object(cases, "sources", return_value=files), patch.object(runtime, "execute") as run:
            rows = cases.evaluate("hint", "not json", ["repro"])
            self.assertFalse(rows[0]["passed"])
            run.assert_not_called()


class JudgeTests(unittest.TestCase):
    @patch.object(cases, "sources", return_value={"click/base.py": "pass\n"})
    @patch.object(runtime, "execute")
    def test_guest_sees_only_requested_inputs(self, run, _):
        run.return_value = '["different"]'
        row, = cases.evaluate("maps", "[]", ["repro"])
        self.assertFalse(row["passed"])
        self.assertIn("3 4", row["detail"])
        self.assertIn("expected", row["detail"])
        driver = run.call_args.args[1]
        self.assertIn("3 4", driver)
        self.assertNotIn("alpha\\t42", driver)
        self.assertNotIn("DEFAULT_MAP", driver)
        self.assertNotIn("def activation", driver)
        self.assertEqual(driver, probes.driver("maps", cases.INPUTS["maps"]["repro"]))

    @patch.object(cases, "sources", return_value={})
    @patch.object(runtime, "execute")
    def test_host_decides_on_exact_observations_and_rejects_bad_streams(self, run, _):
        expected = cases.ORACLE["hint"]["neighbors"]
        run.return_value = json.dumps([expected[0], "wrong"])
        rows = cases.evaluate("hint", "[]", ["neighbors"])
        self.assertEqual([r["passed"] for r in rows], [True, False])
        for reply in ("", "[]", "[true, true]", "{}", json.dumps(expected + ["extra"])):
            run.return_value = reply
            self.assertFalse(any(r["passed"] for r in cases.evaluate("hint", "[]", ["neighbors"])))
        run.side_effect = runtime.GuestError("deadline")
        self.assertFalse(any(r["passed"] for r in cases.evaluate("hint", "[]", ["neighbors"])))


@unittest.skipUnless(os.environ.get("CHECK_PUBLIC_CLICK") == "1",
                     "opt in after preparing WASI and the upstream Click snapshots")
class HistoricalTests(unittest.TestCase):
    def test_both_controls_and_context_for_every_ticket(self):
        for task, pin in cases.PINS.items():
            with self.subTest(task=task):
                self.assertNotIn(pin["fixed"], cases.context(task))
                counts = cases.check(task)
                self.assertGreater(counts["fixed"], counts["base"])
                self.assertEqual(counts["fixed"], sum(map(len, cases.INPUTS[task].values())))

    def test_partial_patch_and_regression(self):
        # A plausible workaround fixes the reported pair but mishandles
        # custom delimiters and variadic inputs. Also try bypassing precedence.
        edits = [["core.py", 2356, 2356,
                  "                value = default_map_value\n"
                  "                if self.nargs == 2 and isinstance(value, str):\n"
                  "                    value = value.split()"]]
        suites = cases.PUBLIC + cases.HELD
        partial = cases.evaluate("maps", json.dumps(edits), suites)
        self.assertTrue(partial[0]["passed"])
        self.assertTrue(any(not r["passed"] for r in partial if r["suite"] == "correction"))
        self.assertTrue(all(r["passed"] for r in partial if r["suite"] == "preservation"))
        edits.append(["core.py", 2353, 2353, "        if True:"])
        regression = cases.evaluate("maps", json.dumps(edits), suites)
        self.assertTrue(regression[0]["passed"])
        self.assertTrue(any(not r["passed"] for r in regression if r["suite"] == "preservation"))
