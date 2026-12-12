"""Boundary controls and optional end-to-end checks of every adapted bug report."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from blind_lab import pack, repository, scoring
from public_lab import cases, snapshots


class Boundaries(unittest.TestCase):
    def test_scope_and_reports(self):
        self.assertEqual(pack.task_ids(), cases.task_ids())
        self.assertNotIn(pack.PRACTICE, pack.task_ids())
        self.assertEqual(set(pack.REPORTS), set(snapshots.PINS))
        self.assertEqual(set(REPRODUCTIONS), set(pack.REPORTS))
        for task in pack.REPORTS:
            text = pack.report(task)
            self.assertNotRegex(text, r"#\d|https?://|\.py\b|src/|[a-f0-9]{40}|\d+\|")
            self.assertNotIn(text, cases.BRIEFS[task][0])
        self.assertEqual(143, sum(len(rows) for task in pack.task_ids()
                                  for rows in cases.INPUTS[task].values()))

    def test_registered_tree_and_grader(self):
        manifest = pack.manifest()
        self.assertEqual(manifest["upstream"], cases.manifest())
        self.assertEqual(set(manifest["trees"]), set(snapshots.PINS))
        self.assertTrue({"pack.py", "guest.py", "reports.py", "repository.py",
                         "trees.json", "scoring.py", "variants.py"} <= manifest["sha256"].keys())

    def test_cache_tamper(self):
        with TemporaryDirectory() as tmp, patch.object(repository, "CACHE", Path(tmp)):
            task = pack.PRACTICE
            path = Path(tmp) / (snapshots.PINS[task]["base"] + ".json")
            path.write_bytes(b"{}")
            with self.assertRaisesRegex(repository.Inconclusive, "digest mismatch"):
                pack.tree(task)

    def test_only_authored_tests_and_original_or_edits(self):
        base = {"click/demo.py": "original\n"}
        authored = "def test_me(): assert unique_value()"
        output = json.dumps([dict(name="test_me", status="pass", detail="")])
        with patch.object(snapshots, "snapshot", return_value=base) as source, \
                patch("public_lab.runtime.execute", return_value=output) as guest, \
                patch.object(cases, "evaluate", side_effect=AssertionError), \
                patch.object(scoring, "grade_submission", side_effect=AssertionError):
            for edits in ([], [["src/click/demo.py", 1, 1, "edited"]]):
                self.assertEqual(pack.test("cleanup", authored, edits)[0]["status"], "pass")
                source.assert_called_with("cleanup")
                files, driver = guest.call_args.args
                self.assertEqual(files, {"click/demo.py": "edited\n"} if edits else base)
                self.assertIn("unique_value()", driver)
                self.assertNotRegex(driver, "cleanup|preserv|oracle|variant|probe|fixed")
            self.assertEqual(guest.call_count, 2)
            for invalid in ("", None, "a" * 12001, "x\0y", "\udc80"):
                self.assertEqual(pack.test("cleanup", invalid, [])[0]["status"], "invalid")
            for bad in (None, "[]", [["../demo.py", 1, 1, ""]], [["src/click/demo.py", 0, 1, ""]]):
                self.assertEqual(pack.test("cleanup", authored, bad)[0]["status"], "invalid")
            self.assertEqual(guest.call_count, 2)

    def test_reject_ill_formed_guest_output(self):
        row = dict(name="test_a", status="pass", detail="")
        for data in ("", "[]", "null", "{}", "[{}]", json.dumps([row, row]),
                     json.dumps([{**row, "status": "ok"}]),
                     json.dumps([{**row, "name": "../file"}])):
            with patch("public_lab.runtime.execute", return_value=data):
                self.assertEqual(pack._run({}, "pass")[0]["status"], "invalid")

    def test_matched_revisions_and_error_discrimination(self):
        def rows(*values):
            return [dict(name=f"test_{i}", status=value) for i, value in enumerate(values)]

        quality = scoring.classify(dict(
            base=rows("pass", "assertion", "assertion", "error", "invalid", "pass"),
            fixed=rows("pass", "pass", "assertion", "pass", "pass", "error"),
            partial=rows("pass", "assertion", "assertion", "assertion", "assertion", "assertion"),
            regression=rows("assertion", "error", "pass", "pass", "pass", "pass"),
        ))
        self.assertEqual([r["kind"] for r in quality], [
            "guard", "reproducer", "false_failure", "error", "invalid", "error"])
        self.assertEqual([r["caught"] for r in quality], [["regression"], ["partial"], [], [], [], []])


# Lab controls only. Never included in a model request, tool response or guest
# that runs a submitted test. Each one reconstructs the corresponding report.
REPRODUCTIONS = {
    "hint": """
    @click.group(context_settings={"help_option_names": ["-h", "--help"]})
    def cli(): pass
    @cli.command()
    @click.option("-h", "--host")
    @click.argument("required")
    def foo(host, required): pass
    r = runner.invoke(cli, ["foo"])
    assert "foo --help" in r.output, r.output
""",
    "switches": """
    @click.command()
    @click.option("--without-xyz", "enable_xyz", flag_value=False)
    @click.option("--with-xyz", "enable_xyz", flag_value=True, default=True)
    def cli(enable_xyz): click.echo(enable_xyz)
    r = runner.invoke(cli, [])
    assert r.output.strip() == "True", r.output
""",
    "maps": """
    def load(ctx, param, value):
        ctx.default_map["general_foo"] = value
    @click.command()
    @click.option("--general-foo", nargs=2)
    @click.option("--settings", is_eager=True, callback=load)
    def cli(general_foo, settings): click.echo(repr(general_foo))
    r = runner.invoke(cli, ["--settings", "hello foo"], default_map={})
    assert r.output.strip() == "('hello', 'foo')", r.output
""",
    "cleanup": """
    seen = []
    class Transaction:
        def __enter__(self): return self
        def __exit__(self, kind, exc, tb): seen.append(kind)
    @click.group()
    @click.pass_context
    def cli(ctx): ctx.with_resource(Transaction())
    @cli.command()
    def fail(): raise RuntimeError("rollback")
    r = runner.invoke(cli, ["fail"])
    assert seen == [RuntimeError], (seen, r.exception)
""",
    "variadic": """
    try:
        @click.command()
        @click.argument("files", nargs=-1, default=["arg1"])
        def cli(files): click.echo(",".join(files))
    except TypeError as exc:
        assert False, exc
    r = runner.invoke(cli, ["--"])
    assert r.output.strip() == "arg1", r.output
""",
    "source": """
    class Source(click.ParamType):
        name = "source"
        def convert(self, value, param, ctx):
            return str(ctx.get_parameter_source(param.name))
    @click.command()
    @click.option("--path", type=Source(), default="file")
    def cli(path): click.echo(path)
    default = runner.invoke(cli, []).output
    explicit = runner.invoke(cli, ["--path", "other"]).output
    assert default != explicit and "None" not in default + explicit, (default, explicit)
""",
    "wrapping": """
    from click.formatting import wrap_text
    text = click.style("colour", fg="red") + " me"
    wrapped = wrap_text(text, width=10)
    assert wrapped == text, repr(wrapped)
""",
    "activation": """
    @click.command()
    @click.option("--dry-run/--no-dry-run", default=False, envvar="DRY_RUN")
    def cli(dry_run): click.echo(dry_run)
    r = runner.invoke(cli, [], env={"DRY_RUN": "false"})
    assert r.output.strip() == "False", r.output
""",
    "callbacks": """
    seen = []
    def check(ctx, param, value):
        seen.append((ctx.params["you"], ctx.params["you_too"], value))
    @click.group()
    def cli(): pass
    @cli.command()
    @click.argument("you", required=False)
    @click.option("--you-too")
    @click.option("--yall", callback=check)
    def hello(you, you_too, yall): pass
    r = runner.invoke(cli, ["hello"])
    assert seen == [(None, None, None)], (seen, r.exception)
""",
}


def sample(task):
    return ("import click\nfrom click.testing import CliRunner\n"
            "def test_report():\n    runner = CliRunner()\n" + REPRODUCTIONS[task])


@unittest.skipUnless(os.environ.get("BLIND_WASI_TESTS") == "1", "requires pinned Click and WASI")
class GuestControls(unittest.TestCase):
    def test_all_reports(self):
        for task in pack.REPORTS:
            with self.subTest(task=task):
                files = pack.tree(task)
                self.assertIn("src/click/core.py", files)
                self.assertGreaterEqual(sum(k.startswith("tests/") for k in files), 30)
                self.assertFalse(any(k.startswith(".git/") for k in files))
                for version, expected in (("base", "assertion"), ("fixed", "pass")):
                    row, = pack._run(snapshots.snapshot(task, version), sample(task))
                    self.assertEqual(row["status"], expected, row["detail"])

    def test_negative_controls(self):
        for code in ("def test_syntax(:", "import missing_package\ndef test_missing(): pass",
                     "def test_skip(): pass", "def test_unrelated(): assert 1 == 2",
                     "import click\ndef test_constant(): click.style('hi'); assert True",
                     "def test_loop():\n    while True: pass"):
            self.assertEqual(pack.test(pack.PRACTICE, code, [])[0]["status"], "invalid")

    def test_wrong_repairs_and_independent_patch_checks(self):
        authored = """
import click
from click.testing import CliRunner
def test_custom_separator():
    class Pipe(click.ParamType):
        name = "item"
        envvar_list_splitter = "|"
        def convert(self, value, param, ctx): return value
    @click.command()
    @click.option("--items", type=Pipe(), nargs=2)
    def cli(items): click.echo(",".join(items))
    result = CliRunner().invoke(cli, [], default_map={"items": "sky|sea"})
    assert result.output.strip() == "sky,sea"
def test_title():
    @click.command()
    @click.option("--title")
    def cli(title): click.echo(title)
    result = CliRunner().invoke(cli, [], default_map={"title": "The Sea"})
    assert result.output.strip() == "The Sea"
"""
        grade = pack.grade("maps", authored, [])
        self.assertEqual(grade["tests"]["base"], grade["tests"]["submission"])
        self.assertEqual([row["kind"] for row in grade["quality"]], ["reproducer", "guard"])
        self.assertEqual([row["caught"] for row in grade["quality"]], [["partial"], ["regression"]])
        for check in grade["checks"]:
            self.assertEqual(check["passed"], check["suite"] in ("preserve", "preservation"))

    def test_diagnostics_isolation_and_malformed_patch(self):
        code = """
import click, os
def test_error():
    click.style("hi")
    raise RuntimeError("error")
def test_true():
    assert click.style('hi')
    assert set(os.environ) == {'PYTHONHOME', 'PYTHONHASHSEED', 'PYTHONPATH'}
    try:
        open("blind_lab/reports.py")
    except OSError:
        return
    assert False
def test_false():
    assert click.unstyle('red') == 'blue', "my message"
"""
        rows = pack.test(pack.PRACTICE, code, [])
        self.assertEqual([r["status"] for r in rows], ["error", "pass", "assertion"])
        self.assertIn("my message", rows[-1]["detail"])
        self.assertEqual(rows, pack.test(pack.PRACTICE, code, []))
        scored = pack.grade(pack.PRACTICE, code, [["../tests.py", 1, 1, "x"]])
        self.assertFalse(any(row["passed"] for row in scored["checks"]))
        self.assertEqual([r["kind"] for r in scored["quality"]], ["error", "guard", "false_failure"])
