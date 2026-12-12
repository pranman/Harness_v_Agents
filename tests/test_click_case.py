"""Offline checks. The real Click replay requires a separate explicit command."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from harness_lab import __main__ as launcher
from harness_lab import _click_history as git
from harness_lab import click_case as case


class ClickCaseTest(unittest.TestCase):
    def test_launcher_lists_the_case_and_only_runs_the_brief_by_default(self):
        self.assertEqual(list(launcher.LESSONS), [f"{number:02}" for number in range(1, 16)])
        with patch.object(case, "repository") as repo:
            for args, text in (([], "15  Click release history"), (["15"], "No upstream code")):
                with patch.object(sys, "argv", ["launcher", *args]), redirect_stdout(StringIO()) as out:
                    self.assertEqual(launcher.main(), 0)
                    self.assertIn(text, out.getvalue())
            repo.assert_not_called()

    def test_launcher_preserves_offline_repo_option_and_rejects_unknown_chapters(self):
        args = ["launcher", "15", "--repo", "local Click"]
        with patch.object(sys, "argv", args), patch.object(case, "repository") as repo:
            with patch.object(case, "replay") as replay:
                self.assertEqual(launcher.main(), 0)
                repo.assert_called_once_with(Path("local Click"))
                replay.assert_called_once()
                self.assertIs(sys.argv, args)
        with patch.object(sys, "argv", ["launcher", "16"]), redirect_stderr(StringIO()) as err:
            with self.assertRaises(SystemExit) as exit_info:
                launcher.main()
            self.assertEqual(exit_info.exception.code, 2)
            self.assertIn("01 to 15", err.getvalue())

    def test_brief_is_offline(self):
        with patch.object(sys, "argv", ["click_case"]), patch.object(case, "repository") as repo:
            with redirect_stdout(StringIO()):
                self.assertEqual(case.main(), 0)
            repo.assert_not_called()

    def test_stdout_alone_hides_failure(self):
        out = "red\nblue\n"
        self.assertTrue(case.copies({"files": [[0, out, ""]]}))
        self.assertFalse(case.copies({"files": [[1, out, "\nAborted!\n"]]}))
        for result in ([1, out, "unexpected error"], [0, "red\n", ""], [0, out, "warning"]):
            with self.subTest(result=result), self.assertRaises(git.Inconclusive):
                case.copies({"files": [result]})

    def test_controls_detect_partial_repair(self):
        row = {"files": [[0, "red\nblue\n", ""], [1, "", "\nAborted!\n"], [0, "line one\n\nlast\n", ""]]}
        self.assertTrue(case.copies(row))
        with self.assertRaises(git.Inconclusive):
            case.copies(row, controls=True)

    def test_reverting_prompt_fix_would_treat_eof_as_return(self):
        prefix = "Batch [daily]: "
        blank = [0, prefix + "\nchoice=daily\n", ""]
        old = {k: [blank, blank, [0, prefix + echo + "\nchoice=weekly\n", ""]]
               for k, echo in (("visible", "weekly"), ("hidden", ""))}
        self.assertFalse(case.prompts(old))
        old["visible"][0] = [1, prefix, "Aborted!\n"]
        with self.assertRaises(git.Inconclusive):
            case.prompts(old)
        old["hidden"][0] = [1, prefix + "\n\n", "Aborted!\n"]
        self.assertTrue(case.prompts(old))
        old["visible"][1] = old["visible"][0]
        with self.assertRaises(git.Inconclusive):
            case.prompts(old)

    def test_search_excludes_endpoints_and_checks_parents(self):
        a, b = "a" * 40, "b" * 40
        history = Mock()
        history.git.side_effect = [a.encode(), b.encode(), b.encode()]
        history.parents.return_value = [a]
        changed = {git.START: False, a: False, b: True, git.END: True}
        found, trace = git.bisect(history, changed.__getitem__)
        self.assertEqual((found, trace), (b, [(a, False), (b, True)]))
        history.git.assert_called_with("rev-list", "--bisect", b, "^" + git.START, "^" + a)
        history.parents.assert_called_once_with(b)
        with self.assertRaises(git.Inconclusive):
            git.bisect(history, lambda sha: False)
        history.git.side_effect = [git.END.encode()]
        history.parents.return_value = [a, b]
        with self.assertRaises(git.Inconclusive):
            git.bisect(history, changed.__getitem__)

    def test_typed_flag_requires_an_effect_and_controls_for_the_default(self):
        off, on = [0, "False\n", ""], [0, "True\n", ""]
        row = {"typed": [[off, off], [on, on]], "inferred": [[off, on], [on, off]]}
        self.assertFalse(case.flags(row))
        case.check_flags(row, enabled=False, default_on=False)
        row["typed"] = [[off, on], [on, off]]
        self.assertTrue(case.flags(row))
        case.check_flags(row, enabled=True, default_on=False)
        row["typed"][1] = [on, on]
        with self.assertRaises(git.Inconclusive):
            case.check_flags(row, enabled=True, default_on=True)
        row["inferred"][1] = [on, on]
        case.check_flags(row, enabled=True, default_on=True)
        row["typed"][0] = [on, on]
        with self.assertRaises(git.Inconclusive):
            case.flags(row)

    def test_unstable_process_and_unexpected_blobs_stop_replay(self):
        with TemporaryDirectory() as tmp:
            history = git.History(Mock(), Path(tmp), {})
            with patch.object(git, "_copy_sources"), patch.object(git, "_run", side_effect=[b"1", b"2"]):
                with self.assertRaises(git.Inconclusive):
                    history.observe(git.START)
            for entry in ("120000 blob oid 3\t__init__.py", "100644 blob oid 3000000\t__init__.py",
                          "100644 blob oid 3\t../unexpected.py"):
                with self.assertRaises(git.Inconclusive):
                    git._copy_sources(Mock(return_value=entry.encode()), git.START, Path(tmp))
