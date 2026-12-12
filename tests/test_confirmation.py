"""Only public exercise and practice messages. No provider access."""

import json
from pathlib import Path
import tempfile
import unittest

from harness_lab.confirmation.__main__ import TICKET
from harness_lab.confirmation.cases import sample, vocabulary
from harness_lab.confirmation.controllers import solve, tool, trace
from harness_lab.confirmation.summary import efficiency, paired
from harness_lab.confirmation.trial import Meter, prepare, replay, run, workload
from harness_lab.study.provider import MODEL, RESERVE
from harness_lab.triage.exercise import GAP, grade


def fake(answers):
    sequence = iter(answers)

    def send(payload):
        return dict(model=MODEL, status="completed", service_tier="default",
                    usage=dict(input_tokens=150, output_tokens=12,
                               input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0)),
                    output=[dict(type="message", content=[dict(type="output_text",
                                                               text=json.dumps(next(sequence)))])])

    return Meter(True, "1", send)


class ConfirmationTests(unittest.TestCase):
    def test_paired_gates_and_missing_denominators(self):
        self.assertEqual(paired([[(1, 2000, 1000, 1, 1)] * 12] * 5), ([100, 100], [50, 50]))
        self.assertEqual(paired([[(0, 2000, 0, 0, 0)] * 12] * 5), ([0, 0], None))
        a = dict(standard_nanos=2000, uncached_nanos=2000, diagnosed=42, exact=54, guess=0)
        b = dict(a, standard_nanos=1000)
        self.assertTrue(efficiency(a, b, [30, 60], True)["passed"])
        self.assertFalse(efficiency(a, b, [20, 60], True)["passed"])
        self.assertFalse(efficiency(a, b, None, True)["passed"])
        self.assertFalse(efficiency(a, b, [30, 60], False)["passed"])
        self.assertFalse(efficiency(a, dict(b, guess=1), [30, 60], True)["passed"])
        self.assertFalse(efficiency(a, dict(b, exact=53), [30, 60], True)["passed"])

    def test_trace_tool_and_search(self):
        self.assertEqual(tool(TICKET, {"trace": True}), trace(TICKET).evidence)
        self.assertEqual([e.number for e in trace(TICKET).leaves], [2, 4])
        self.assertEqual(len(tool(TICKET, {"search": "schema@1"}).splitlines()), 2)
        self.assertEqual(len(tool(TICKET, {"search": "all"}).splitlines()), 7)
        self.assertIsNone(tool(TICKET, {"search": ""}))
        self.assertEqual(trace(GAP.ticket).gaps, ("schema@1",))

    def test_standalone_controls_all_four_steps(self):
        final = {"causes": [[4, "capacity"], [2, "invalid"]]}
        meter = fake([{"view": "trace"}, {"search": "archive"}, {"causes": []}, final])
        result = solve(TICKET, "A2", meter)
        self.assertEqual(result["actions"], ["trace", "search", "repair"])
        self.assertEqual(result["answer"], final)
        result = solve(TICKET, "A2", fake([{}] * 4))
        self.assertIsNone(result["answer"])
        self.assertEqual(len(result["requests"]), 4)

    def test_guided_uses_no_call_for_gap(self):
        self.assertEqual(solve(GAP.ticket, "B2")["answer"], {"review": True})
        self.assertEqual(solve(TICKET, "D2")["requests"], [])
        result = solve(TICKET, "B2", fake([{}, {"category": "capacity"}]))
        self.assertEqual(result["answer"], {"causes": [[2, "invalid"], [4, "capacity"]]})
        self.assertEqual(result["actions"], ["trace", "repair"])
        self.assertEqual(solve(TICKET, "B2", fake([{}, {}]))["answer"], {"review": True})

    def test_public_cases_and_shapes(self):
        cases = sample(601)
        self.assertEqual(cases, sample(601))
        self.assertEqual(len({c.ticket.build for _, c in cases}), 60)
        for order, case in cases:
            graph = trace(case.ticket)
            self.assertEqual(bool(graph.gaps), case.group == "missing")
            self.assertEqual(len(graph.leaves), {"double": 2, "missing": 0}.get(case.group, 1))
            self.assertIn(grade(case.expected, solve(case.ticket, "D2")["answer"]), {"diagnosed", "review"})
            self.assertEqual(set(order), {"A2", "B2", "B1"})
        for bad in ('{}', '[]'):
            with self.assertRaises(ValueError):
                vocabulary(bad)

    def test_stop_and_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            plan = Path(folder) / "plan"
            output = Path(folder) / "rows"
            seal = prepare(plan, development=True, phrases=None)
            loaded, cases = workload(json.loads(plan.read_text()))
            self.assertEqual(seal, loaded)
            with output.open("w", encoding="utf-8") as file:
                meta = run(cases, fake([]), file)
            self.assertEqual(meta["stop"], "unmetered_stop")
            self.assertEqual(meta["bound_nanos"], RESERVE)
            summary = replay(cases, output, meta, seal, True)
            self.assertEqual(summary["accounts"]["D2"]["calls"], 0)
            self.assertEqual(summary["builds"], 10)
            self.assertIsNone(summary["superiority"])
            self.assertNotIn('"answer"', json.dumps(summary))
