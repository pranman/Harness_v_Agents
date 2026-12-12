"""Exercise both controllers, accounting and replay with no network or WASI."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from tempfile import TemporaryFile
import unittest
from unittest.mock import patch

from harness_lab.matrix import meter
from harness_lab.matrix.trial import digest
from public_lab import billing, cases, record, trial
from public_lab.__main__ import collect, paid


def action(word, checks=cases.PUBLIC, submit="if_pass"):
    return dict(patch=[["core.py", 1, 1, word]], checks=list(checks), inspect=[], submit=submit)


def details(task, edits, suites):
    def passes(suite):
        if not edits:
            return suite in ("preserve", "preservation")
        word = edits[0][-1]
        return (word == "good" or (word == "broken" and suite == "preserve")
                or (word == "tradeoff" and suite == "repro")
                or (word == "overfit" and suite in cases.PUBLIC))
    return [dict(suite=s, id=f"{task}/{s}/{i+1}", passed=passes(s), detail="visible failure")
            for s in suites for i in range(len(cases.INPUTS[task][s]))]


class PolicyTests(unittest.TestCase):
    def test_shared_first_and_regression(self):
        calls = []

        def ask(task, model, text, arm, turn):
            calls.append(text)
            word = ("broken", "tradeoff", "broken", "good")[turn - 1]
            return dict(bill=dict(number=len(calls), status="returned"),
                        action=action(word, submit="now"))

        def check(task, edits, suites):
            return dict(rows=details(task, edits, suites))

        job = trial.schedule()[0]
        pair = trial.pair(job, [], ask, check, materialize=False)
        self.assertEqual(len(calls), 4)
        self.assertEqual(len(pair["tests"]), 3)
        self.assertEqual(pair["agent"]["stop"], "submitted")
        self.assertEqual([s["selected"] for s in pair["harness"]["steps"]], [1, 1, 1, 4])
        self.assertIn("regressed_vs_retained", calls[2])
        self.assertIn("visible failure", calls[2])
        self.assertNotIn("/correction/", "".join(calls))
        self.assertNotIn("/preservation/", "".join(calls))

    def test_agent_can_choose_prior_or_subset_and_harness_can_lose(self):
        def ask(task, model, text, arm, turn):
            a = action("overfit", ["repro"], "review") if turn == 1 else action("good")
            return dict(bill=dict(number=turn, status="returned"), action=a)

        def check(task, edits, suites):
            return dict(rows=details(task, edits, suites))

        pair = trial.pair(trial.schedule()[0], [], ask, check, materialize=False)
        with patch.object(cases, "evaluate", side_effect=lambda t, p, s: details(t, json.loads(p), s)):
            row = record.score([pair])["grades"][0]
        self.assertFalse(row["first"])
        self.assertTrue(row["agent"]["solved"])
        self.assertFalse(row["harness"]["solved"])
        self.assertTrue(row["harness"]["public_pass"])
        move = trial.parse('{"patch":1,"checks":["repro"],"submit":"now"}')
        self.assertEqual(move["patch"], 1)

    def test_bounded_inspection_and_input_validation(self):
        source = {"click/core.py": "one\ntwo\nthree"}
        self.assertEqual(trial.inspect_base(source, ["two", ["../hidden.py", 1, 3]]),
                         ["core.py:2 two", "No matches in base source."])
        for bad in ('{"patch":1,"patch":2}', '{"patch":false}', '{"patch":1,"checks":["correction"]}',
                    '{"patch":1,"inspect":[["core.py",1,1000]]}', "some explanation", "[]"):
            self.assertIsNone(trial.parse(bad))
        with self.assertRaises(ValueError):
            trial.public_tests("switches", [], ["correction"])


class AccountingTests(unittest.TestCase):
    def test_opt_in_and_no_short_output_leak_to_old_meter(self):
        with self.assertRaises(ValueError):
            paid(True, False, "35")
        with self.assertRaises(ValueError):
            paid(True, True, "36")
        self.assertEqual(meter.OUTPUT, 1024)
        self.assertEqual(billing.reserve("Sol"), 5_876_376_000)
        with TemporaryFile("w+", encoding="utf-8") as log:
            ledger = billing.client.Ledger(log, allow_paid=True, budget="35",
                                           transport=lambda _: (_ for _ in ()).throw(TimeoutError()))
            value, bill = ledger.ask("Sol", "mock")
            self.assertIsNone(value)
            self.assertEqual(ledger.bound, billing.reserve("Sol"))
            self.assertIsNone(billing.charges([bill])["cost_nanos"])
            log.seek(0)
            journal = [json.loads(line) for line in log]
            self.assertEqual(billing.audit(journal, [dict(bill=bill)]), ledger.bound)
            with self.assertRaises(ValueError):
                billing.audit(journal, [dict(bill=bill)], billing.LIMIT - 1)

    def test_entire_record_both_replay_paths(self):
        def fake_transport(payload):
            self.assertEqual(payload["max_output_tokens"], 6144)
            answer = json.dumps(action("good" + " " * 1100))
            return 200, dict(model=payload["model"], service_tier="default", reasoning={"effort": "low"},
                             usage=dict(input_tokens=900, output_tokens=1800,
                                        input_tokens_details=dict(cached_tokens=10, cache_write_tokens=20),
                                        output_tokens_details=dict(reasoning_tokens=150)),
                             status="completed", output=[dict(type="message", content=[
                                 dict(type="output_text", text=answer)])])

        def run(practice, prior):
            with (TemporaryFile("w+", encoding="utf-8") as log,
                  TemporaryFile("w+", encoding="utf-8") as attempts, redirect_stdout(StringIO())):
                ledger = billing.client.Ledger(log, allow_paid=True, budget="35", prior=prior,
                                               transport=fake_transport)
                data = collect(reg, ledger, attempts, practice=practice)
                log.seek(0)
                data.update(registration_sha256=digest(reg), journal=[json.loads(line) for line in log],
                            bound_nanos=ledger.bound, stop=ledger.stop)
                return data

        def evaluate(task, text, suites):
            edits = json.loads(text)
            if edits:
                edits[0][-1] = edits[0][-1].strip()
            return details(task, edits, suites)

        with (patch.object(cases, "evaluate", side_effect=evaluate),
              patch.object(cases, "context", return_value="visible issue"),
              patch.object(cases, "sources", return_value={"click/core.py": "source"}),
              patch.object(record, "registration", side_effect=lambda base: dict(
                  original=base, schedule=trial.schedule()))):
            reg = record.prepare()
            smoke = run(True, 0)
            frozen = dict(run(False, smoke["bound_nanos"]), practice=smoke)
            with patch.object(record, "read", return_value=reg):
                report = record.report(frozen, full=True)
                self.assertEqual(report["physical"]["calls"], 27)
                self.assertEqual([r["first"] for r in report["rows"]], [8, 8, 8])
                with patch.object(cases, "evaluate", side_effect=AssertionError):
                    self.assertEqual(report, record.report(frozen, report["masks"]))
                changed = deepcopy(frozen)
                changed["pairs"][0]["agent"]["selected"] = None
                with self.assertRaises(ValueError):
                    record.replay(changed, full=False)


if __name__ == "__main__":
    unittest.main()
