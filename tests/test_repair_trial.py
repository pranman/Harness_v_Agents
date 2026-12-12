"""All provider responses are fixtures. No private files, account or network."""

from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from harness_lab.matrix.meter import MODELS, account, bound
from repair_lab import __main__ as cli, compat, trial
from repair_lab.__main__ import live, payment_limit, practice
from repair_lab.report import report, replay


def bill(model, number):
    usage = dict(input_tokens=100, output_tokens=10,
                 input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0),
                 output_tokens_details=dict(reasoning_tokens=2))
    return dict(number=number, model=model, status="returned", **account(model, usage))


def scripted(*, requested=False, revisions=("swap", ""), interrupt=False):
    smoke = [bill(model, i) for i, model in enumerate(MODELS, 1)]
    seal = trial.registration(77, 83)
    total = sum(e["bound_nanos"] for e in smoke)
    calls = 0

    def request(ticket, model, text):
        nonlocal calls, total
        if interrupt and calls:
            return None
        calls += 1
        entry = bill(model, calls)
        fault = revisions[text.count("Previous adapter:")]
        plan = compat.assess(ticket, compat.demo(ticket, fault)).canonical
        if interrupt:
            entry = dict(number=calls, model=model, status="timeout", bound_nanos=bound(model))
            plan = None
        total += entry["bound_nanos"]
        return dict(bill=entry, plan=plan, requested=requested,
                    prompt_sha256=trial.digest(text), elapsed_ns=8)

    with patch.object(compat, "grade_details", side_effect=AssertionError("early scoring")):
        records = trial.collect(77, request)
    return dict(**records, practice=smoke, seal=seal, scoring_seed=83, elapsed_ms=60,
                python="3.12.6", date="2026-12-12",
                budget_nanos=trial.LIMIT, bound_nanos=total, stop="timeout" if interrupt else None)


class RepairTrialTests(unittest.TestCase):
    def test_balanced_fresh_pairs(self):
        jobs = trial.schedule(75)
        self.assertEqual(len(jobs), 36)
        for offset in range(3):
            self.assertEqual(Counter(m for _, m, _ in jobs[offset::3]),
                             {model: 4 for model in MODELS})
        for model in MODELS:
            subset = [(t, order) for t, m, order in jobs if m == model]
            self.assertEqual(Counter(t.family for t, _ in subset), {f: 3 for f in compat.FAMILIES})
            self.assertEqual(Counter(o[0] for _, o in subset), {"optional": 6, "automatic": 6})
            self.assertTrue(all(t.task != compat.PRACTICE.task for t, _ in subset))

    def test_unrequested_feedback_is_not_used(self):
        frozen = scripted()
        data = report(frozen)
        self.assertEqual(data["physical"]["calls"], 36 * 2 + 3)
        for row in data["rows"]:
            self.assertEqual(row["paired"]["automatic_only"], 12)
            self.assertEqual(row["optional"]["probes"], 0)
            self.assertEqual(row["optional"]["verification_suites"], 12)
            self.assertEqual(row["automatic"]["probes"], 24)
            self.assertEqual(row["automatic"]["gained_after_probe"], 12)
            self.assertEqual(row["automatic"]["last"]["gains"], 12)

    def test_requested_repairs_share_the_trajectory_and_charge_once(self):
        frozen = scripted(requested=True)
        data = report(frozen)
        self.assertEqual(data["physical"]["calls"], 75)
        self.assertEqual(data["physical"]["bound_nanos"], frozen["bound_nanos"])
        for row in data["rows"]:
            self.assertEqual(row["paired"]["both"], 12)
            self.assertEqual(row["optional"]["calls"], 24)
            self.assertEqual(row["automatic"]["calls"], 24)
            self.assertEqual(row["optional"]["last"], row["automatic"]["last"])

    def test_retention_checks_individual_regressions_and_repeats(self):
        data = report(scripted(requested=True, revisions=("boundary", "swap", "swap")))
        for row in data["rows"]:
            self.assertEqual(row["optional"]["stops"], {"repeat": 12})
            self.assertEqual(row["automatic"]["rejections"], 24)
        ticket = compat.PRACTICE
        good = compat.assess(ticket, compat.demo(ticket))
        bad = compat.assess(ticket, compat.demo(ticket, "feature"))
        self.assertFalse(trial.improves(good, bad))
        self.assertFalse(trial.improves(good, good))
        self.assertTrue(trial.improves(bad, good))
        self.assertFalse(trial.improves(bad, compat.assess(ticket, None)))

    def test_opt_in_and_joint_cap(self):
        for operator in (practice, live):
            for allow, amount in ((False, "15"), (True, None), (True, "15.000000001")):
                with self.assertRaises(ValueError):
                    operator(allow, amount)
        self.assertEqual(payment_limit(True, "15"), 15_000_000_000)
        self.assertLess(trial.LIMIT + trial.PRIOR, 100 * 10**9)

    def test_unmetered_attempt_ends_requests_and_keeps_all_assignments(self):
        frozen = scripted(interrupt=True)
        self.assertIsNone(frozen["assignments"][0]["optional"]["gated"])
        result = report(frozen)
        self.assertFalse(result["complete"])
        self.assertEqual(result["physical"]["calls"], 4)
        self.assertIsNone(result["physical"]["cost_nanos"])
        for row in result["rows"]:
            self.assertEqual(row["paired"]["neither"], 12)
        real = frozen["events"][0]["bill"]

        class TimedOut:
            stop = None

            def ask(self, model, text):
                return None, real

        controller = trial.Controller(TimedOut())
        self.assertIsNotNone(controller(compat.PRACTICE, real["model"], "first"))
        self.assertIsNone(controller(compat.PRACTICE, real["model"], "second"))

    def test_only_normalized_answers_are_saved(self):
        ticket = compat.PRACTICE
        run = {"steps": [{"call": 1}, {"call": 2}]}
        trial.choose(ticket, run, [{"plan": None}, {"plan": None}])
        self.assertIsNone(run["gated"])
        self.assertFalse(any(s["replace"] for s in run["steps"]))
        source = json.loads(compat.demo(ticket))
        valid = json.dumps(dict(source, probe=False))
        self.assertEqual(trial.proposal(ticket, valid),
                         (compat.assess(ticket, compat.demo(ticket)).canonical, False))
        for raw in (None, "private body", valid.replace('"probe": false', '"probe":true,"probe":false'),
                    json.dumps(dict(source, probe=True, private="arbitrary text"))):
            self.assertIsNone(trial.proposal(ticket, raw)[0])

    def test_replay_rejects_corruption(self):
        original = scripted()
        for path, value in ((("extra",), "private"), (("date",), "private"),
                            (("events", 0, "plan"), "private"),
                            (("events", 0, "bill", "cost_nanos"), 0),
                            (("events", 0, "bill", "model"), "Unknown"),
                            (("events", 1, "prompt_sha256"), ""),
                            (("assignments", 0, "optional", "gated"), 123),
                            (("scoring_seed",), 84), (("budget_nanos",), 3_000_000_000),
                            (("bound_nanos",), 0)):
            frozen = deepcopy(original)
            obj = frozen
            for key in path[:-1]:
                obj = obj[key]
            obj[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                replay(frozen)

    def test_single_use_practice_freeze_and_regrade_with_fake_transport(self):
        tickets = [compat.PRACTICE, *compat.tickets(17, trial.N)]

        def transport(payload):
            ticket = next(t for t in tickets if payload["input"].startswith(t.task))
            text = json.dumps(dict(json.loads(compat.demo(ticket)), probe=False))
            return 200, dict(model=payload["model"], service_tier="default", reasoning={"effort": "low"},
                             status="completed", output=[dict(type="message", content=[
                                 dict(type="output_text", text=text)])],
                             usage=dict(input_tokens=128, output_tokens=90,
                                        input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0),
                                        output_tokens_details=dict(reasoning_tokens=0)))

        with (TemporaryDirectory() as temp, patch.object(cli, "PRIVATE", Path(temp)),
              patch.object(cli, "credential_location"), patch.object(cli.secrets, "randbits", return_value=17),
              patch("harness_lab.matrix.meter.client", return_value=transport),
              patch("harness_lab.matrix.meter.monotonic", side_effect=count()),
              redirect_stdout(StringIO())):
            practice(True, "15")
            cli.prepare()
            with self.assertRaises(ValueError):
                live(True, "14")
            live(True, "15")
            with self.assertRaises(FileExistsError):
                live(True, "15")
            frozen = cli.read(Path(temp) / "frozen.json")
            result = report(frozen)
            self.assertEqual(result["physical"]["calls"], 39)
            self.assertEqual(result["rows"][0]["first"]["accepted"], 12)
