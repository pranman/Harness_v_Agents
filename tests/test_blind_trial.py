"""Offline controls for the two self-authored repair workflows."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from tempfile import TemporaryFile
import unittest
from unittest.mock import patch

from harness_lab.matrix.trial import digest
from blind_lab import meter, pack, record, study, trial
from blind_lab.__main__ import collect, paid


TREE = {"tests/test_old.py": "old behavior", "src/pkg/code.py": "a\nb\nc"}
EDITS = [["src/pkg/code.py", 1, 2, "updated"]]


def observation(a, b):
    return [dict(name=f"test_{i}", status=status, detail="") for i, status in enumerate((a, b))]


def run(job, actions, fake):
    calls = []

    def ask(job, turn, text):
        calls.append(text)
        return dict(action=actions[turn-1], bill=dict(number=turn, status="returned"))

    with patch.object(pack, "tree", return_value=TREE):
        result = trial.solve(job, ask, fake)
    return result, calls


class ControllerTests(unittest.TestCase):
    def test_balanced_and_separate(self):
        jobs = trial.schedule()
        self.assertEqual(len(jobs), 48)
        self.assertEqual({j["lane"] for j in jobs}, set(range(6)))
        self.assertTrue(all(j["task"] != pack.PRACTICE for j in jobs))
        for model in meter.MODELS:
            sequence = [j["arm"] for j in jobs if j["model"] == model]
            self.assertEqual(sequence[::2].count("agent"), 4)
            self.assertEqual(sequence[::2].count("harness"), 4)
        for job in trial.schedule(True):
            self.assertEqual(job["task"], pack.PRACTICE)

    def test_lookup_limits_and_boundary(self):
        for arm in trial.ARMS:
            text = trial.brief("maps", arm, TREE)
            self.assertIn(pack.report("maps"), text)
            for forbidden in ("old behavior", "src/pkg/code.py", "core.py", "partial repair",
                              "oracle", "preservation/", "fixed commit", "evaluator"):
                self.assertNotIn(forbidden, text)
        views = trial.browse(TREE, [{"find": "BEHAVIOR"}, ["src/pkg/code.py", 1, 2],
                                    {"files": "src/"}, ["../../private", 1, 3]])
        self.assertEqual(views, ["tests/test_old.py:1|old behavior", "1|a\n2|b",
                                 "src/pkg/code.py", "No matches in original tree."])
        views = trial.browse({"a": "x"*200000}, [["a", 1, 2]]*6)
        self.assertLessEqual(sum(map(len, views)), trial.READ_LIMIT)
        for bad in ('{"tests":1,"tests":2}', '{"inspect":[["x",1,241]]}', '{"run":"fixed"}',
                    '{"run":"grade"}', '{"patch":true}', '{"unknown":1}', 'null'):
            self.assertIsNone(trial.parse(bad))

    def test_harness_locks_only_valid_witness_and_retains_against_regression(self):
        actions = [dict(tests="bad"), dict(tests="witness"), dict(patch=EDITS),
                   dict(tests="weaker", patch=[["code.py", 1, 2, "bad"]], submit="now")]

        def check(task, tests, edits):
            self.assertNotEqual(tests, "weaker")
            if tests == "bad":
                rows = observation("error", "pass")
            elif not edits:
                rows = observation("assertion", "pass")
            elif edits == EDITS:
                rows = observation("pass", "pass")
            else:
                rows = observation("pass", "assertion")
            return dict(rows=rows, elapsed_ns=1)

        with patch.object(pack, "grade", side_effect=AssertionError):
            result, prompts = run(trial.schedule()[1], actions, check)
        self.assertEqual(result["locked"], 3)
        self.assertEqual(result["tests"], "witness")
        self.assertEqual(result["patch"], EDITS)
        self.assertEqual(result["selected"], 3)
        self.assertEqual(len(result["runs"]), 4)
        self.assertIn("assertion", prompts[2])

    def test_agent_has_autonomy_and_same_test_execution(self):
        def check(task, tests, edits):
            self.assertEqual(edits, EDITS)
            return dict(rows=observation("pass", "pass"), elapsed_ns=1)

        job = trial.schedule()[0]
        branch, _ = run(job, [dict(tests="a", patch=EDITS), dict(tests="b", submit="if_pass")], check)
        self.assertEqual(branch["stop"], "passed_own_tests")
        self.assertEqual(branch["tests"], "b")
        self.assertEqual(len(branch["runs"]), 1)
        branch, _ = run(job, [dict(patch=EDITS, submit="now")], check)
        self.assertFalse(branch["runs"])
        self.assertEqual(branch["patch"], EDITS)
        self.assertEqual(branch["tests"], "")

    def test_budget_and_interleaving(self):
        for flag, amount in ((False, "45"), (True, "46"), (True, "35")):
            with self.assertRaises(ValueError):
                paid(True, flag, amount)
        reserve = meter.reserve("Sol")
        starts = [dict(number=i, model="Sol", reserve=reserve) for i in (1, 2)]
        bills = [dict(number=i, model="Sol", bound_nanos=reserve, status="timeout") for i in (1, 2)]
        phase = dict(events=[dict(bill=b) for b in bills], journal=starts + bills[::-1],
                     bound_nanos=2*reserve)
        self.assertEqual(meter.audit(phase), 2*reserve)
        self.assertIsNone(meter.charges(bills)["cost_nanos"])
        with self.assertRaisesRegex(ValueError, "Peak"):
            meter.audit(phase, meter.LIMIT - reserve)

    def test_full_mock_and_replay(self):
        def transport(payload):
            action = dict(inspect=[{"find": "old"}], tests="test source", patch=EDITS,
                          run="both", submit="now")
            return 200, dict(model=payload["model"], service_tier="default", reasoning={"effort": "low"},
                             usage=dict(input_tokens=100, output_tokens=400,
                                        input_tokens_details=dict(cached_tokens=10, cache_write_tokens=5),
                                        output_tokens_details=dict(reasoning_tokens=200)),
                             status="completed", output=[dict(type="message", content=[
                                 dict(type="output_text", text=json.dumps(action))])])

        def phase(practice, prior):
            with (TemporaryFile("w+", encoding="utf-8") as log,
                  TemporaryFile("w+", encoding="utf-8") as records, redirect_stdout(StringIO())):
                ledger = meter.client.Ledger(log, allow_paid=True, budget="45", prior=prior,
                                             transport=transport)
                data = collect(trial.schedule(practice), ledger, records)
                log.seek(0)
                return dict(data, journal=[json.loads(line) for line in log], registration_sha256=digest(reg),
                            bound_nanos=ledger.bound, stop=ledger.stop)

        def evaluate(task, tests, edits):
            return observation("pass" if edits else "assertion", "pass")

        def grade(task, tests, edits):
            passed = observation("pass", "pass")
            failed = observation("assertion", "pass")
            return dict(tests=dict(base=failed, fixed=passed, submission=passed, partial=failed,
                                   regression=passed),
                        quality=[dict(name="test_0", kind="reproducer", caught=["partial"]),
                                 dict(name="test_1", kind="guard", caught=[])],
                        checks=[dict(id=f"{task}/{s}/{i+1}", suite=s, passed=True)
                                for s, calls in study.INPUTS[task].items() for i in range(len(calls))])

        reg = dict(schedule=trial.schedule(), practice=trial.schedule(True))
        with (patch.object(record, "check", return_value=reg),
              patch.object(pack, "tree", return_value=TREE),
              patch.object(pack, "test", side_effect=evaluate),
              patch.object(meter.client, "monotonic", side_effect=range(10_000)),
              patch.object(pack, "grade", side_effect=AssertionError)):
            smoke = phase(True, 0)
            frozen = dict(phase(False, smoke["bound_nanos"]), practice=smoke)
            with patch.object(pack, "grade", side_effect=grade), redirect_stdout(StringIO()):
                result = study.report(frozen, full=True)
            self.assertEqual(result["physical"]["calls"], 51)
            self.assertEqual(sum(s["joint"] for s in result["scores"]), 48)
            self.assertEqual(sum(s["partial"] for s in result["scores"]), 48)
            with (patch.object(pack, "tree", side_effect=AssertionError),
                  patch.object(pack, "test", side_effect=AssertionError)):
                self.assertEqual(study.report(frozen, result["grades"]), result)
            changed = deepcopy(frozen)
            changed["branches"][0]["steps"][0]["inspect_sha256"] = "changed"
            with self.assertRaisesRegex(ValueError, "mismatch"):
                record.replay(changed, reg, prior=smoke["bound_nanos"], full=True)


if __name__ == "__main__":
    unittest.main()
