"""Test the full trial path with a fake transport and public inputs only."""

from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from harness_lab.study.provider import MODEL, RESERVE, USD
from harness_lab.triage.analysis import charge, decision, reduction, summarize
from harness_lab.triage.exercise import EXAMPLE
from harness_lab.triage.trial import Meter, prepare, report, run, solve, workload
from harness_lab.triage.workload import sample


def response(answer, inputs=100):
    return dict(model=MODEL, status="completed", service_tier="default",
                usage=dict(input_tokens=inputs, output_tokens=15,
                           input_tokens_details=dict(cached_tokens=5, cache_write_tokens=10)),
                output=[dict(type="message", content=[dict(type="output_text", text=json.dumps(answer))])])


class TrialTests(unittest.TestCase):
    def test_bounded_lookup(self):
        for arm in "AB":
            calls = []

            def fake(payload):
                calls.append(payload["input"])
                return response({"lookup": "all"} if len(calls) == 1 else {"causes": [[4, "invalid"]]})

            row = solve(EXAMPLE.ticket, arm, Meter(True, "1", fake))
            self.assertEqual(row["answer"], {"causes": [[4, "invalid"]]})
            self.assertEqual(len(calls), 2)
            self.assertIn("41 schema@1", calls[1])
            self.assertNotIn("Lookup results", calls[0])
            self.assertEqual(charge(row["requests"][0]), (17300, 17500, 0))
        self.assertEqual(solve(EXAMPLE.ticket, "D")["requests"], [])

    def test_stops(self):
        for opt, amount in ((False, "1"), (True, "0.1"), (True, "1.000000001"), (True, None)):
            with self.assertRaises(ValueError):
                Meter(opt, amount, lambda _: response({}))
        meter = Meter(True, str(RESERVE / USD), lambda _: response({}))
        meter.ask("A", "")
        self.assertEqual(meter.ask("B", "")[1]["status"], "budget_stop")

        def timeout(_):
            raise TimeoutError("sensitive")

        meter = Meter(True, "1", timeout)
        results = StringIO()
        meta = run(sample(303), meter, results)
        self.assertEqual(meta["bound_nanos"], RESERVE)
        self.assertEqual(meta["stop"], "unmetered_stop")
        self.assertNotIn("sensitive", results.getvalue())
        self.assertEqual(charge(dict(calls=1)), (0, 0, 1))

    def test_boundaries(self):
        a = dict(exact=44, guess=0, diagnosed=32)
        self.assertTrue(decision(a, a, 20.01, True))
        self.assertFalse(decision(a, a, 20, True))
        self.assertFalse(decision(a, a, 90, False))
        self.assertFalse(decision(dict(a, exact=43), a, 90, True))
        self.assertFalse(decision(dict(a, exact=45), a, 90, True))
        self.assertFalse(decision(a, dict(a, guess=1), 90, True))
        self.assertIsNone(reduction(10, 5, 1, 0))
        self.assertEqual(reduction(10, 5, 2, 1), 0)

    def test_public_rehearsal(self):
        with tempfile.TemporaryDirectory() as folder:
            plan = Path(folder) / "plan"
            journal = Path(folder) / "answers"
            seal = prepare(plan)
            sealed, cases = workload(json.loads(plan.read_text()))
            self.assertEqual(seal, sealed)
            # A scripted oracle exercises analysis only. No hidden trial cases.
            replies = []
            for order, case in cases:
                answer = {"causes": case.expected} if case.expected else {"review": True}
                for arm in order:
                    replies.append(response(answer, 500 if arm == "A" else 100))
            meter = Meter(True, "1", lambda _: replies.pop(0))
            with journal.open("w", encoding="utf-8") as file:
                meta = run(cases, meter, file)
            totals = report(cases, journal, meta, seal)
            self.assertTrue(totals["comparison"]["lower_inference_spend_B"])
            self.assertEqual(totals["comparison"]["exact_interval"], [0, 0])
            self.assertEqual(totals["accounts"]["A"]["diagnosed"], 36)
            self.assertEqual(totals["accounts"]["A"]["review"], 12)
            self.assertEqual(totals["accounts"]["B"]["standard_nanos"], 48 * 17300)
            self.assertEqual(totals["accounts"]["D"]["calls"], 0)
            self.assertNotIn('"answer"', json.dumps(totals))
            self.assertFalse(replies)

    def test_failures_count(self):
        cases = sample(303)
        journal = StringIO()
        run(cases, Meter(True, "1", lambda _: response({})), journal)
        rows = [json.loads(line) for line in journal.getvalue().splitlines()]
        output = summarize(cases, [dict(rows[i:i + 3]) for i in range(0, len(rows), 3)], draws=100)
        self.assertEqual(output["accounts"]["B"]["failure"], 48)
        self.assertEqual(output["accounts"]["A"]["standard_nanos"], 48 * 17300)
        self.assertFalse(output["comparison"]["lower_inference_spend_B"])
        self.assertIsNone(output["comparison"]["savings_interval"])
