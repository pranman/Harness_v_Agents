"""No paid requests. Exercise matched scheduling, controller and regrading."""

from collections import Counter
import json
import unittest

from harness_lab.matrix import Case
from harness_lab.matrix.meter import MODELS, account
from harness_lab.matrix.summary import charges, grade, interval, summarize
from harness_lab.matrix.trial import CELLS, CHAPTERS, N, schedule, solve


def example(chapter="01", index=0, review=False):
    return Case(chapter, index, "Choose a colour.", {"short": "blue", "raw": "sky"},
                "short", lambda text: text == "blue", review, "REVIEW" if review else "blue")


def jobs():
    return schedule([example(chapter, i) for chapter in CHAPTERS
                     for i in range(2 if chapter == "15" else N)], 813)


class Script:
    def __init__(self, *answers):
        self.prompts = []
        self.answers = iter(answers)

    def ask(self, model, prompt):
        self.prompts.append(prompt)
        return next(self.answers), dict(number=len(self.prompts))


class TrialTests(unittest.TestCase):
    def test_balance(self):
        sample = jobs()
        self.assertEqual(len(sample), 290)
        for chapter in CHAPTERS:
            orders = [order for case, order in sample if case.chapter == chapter]
            if chapter == "15":
                self.assertEqual(orders[0], orders[1][::-1])
                continue
            for slot in zip(*orders, strict=True):
                self.assertEqual(Counter(slot), {cell: N // 6 for cell in CELLS})
            neighbors = Counter(pair for order in orders for pair in zip(order, order[1:]))
            self.assertEqual(len(neighbors), 30)
            self.assertEqual(set(neighbors.values()), {N // 6})
        with self.assertRaises(ValueError):
            schedule([case for case, _ in sample][1:], 813)

    def test_same_opportunity_and_prompt(self):
        agent, guided = Script("VIEW short", "VIEW raw", "blue"), Script("VIEW raw", "blue")
        for arm, script in (("agent", agent), ("harness", guided)):
            result = solve(example(), "Terra", arm, script)
            self.assertEqual(result["decision"], "blue")
            self.assertEqual(result["opened"], ["short", "raw"])
        self.assertNotIn("blue", agent.prompts[0])
        self.assertEqual(agent.prompts[1:], guided.prompts)
        direct = solve(example(), "Sol", "agent", Script("blue"))
        self.assertFalse(direct["opened"])
        for script in (Script("VIEW impossible"), Script(None), Script("VIEW short", "VIEW short")):
            self.assertIsNone(solve(example(), "Terra", "agent", script)["decision"])

    def test_referrals_and_intervals(self):
        for flag, grades in ((False, ["extra_reviews", "solved", "wrong", "failed"]),
                             (True, ["correct_reviews", "guesses", "guesses", "failed"])):
            self.assertEqual([grade(example(review=flag), answer)
                              for answer in ("REVIEW", "blue", "green", None)], grades)
        self.assertEqual(interval(0, 0, 24), [0, 0])
        self.assertEqual(interval(0, 1, 24), [0, 12.5])
        self.assertEqual(interval(2, 0, 2), [-100, -100])

    def test_offline_journal(self):
        sample = jobs()
        records, ledger = [], {}
        for case, order in sample:
            for model, arm in order:
                i = len(records) + 1
                records.append(dict(chapter=case.chapter, index=case.index, model=model, arm=arm,
                                    calls=[i], opened=[], elapsed_ns=700, decision="blue"))
                bill = account(model, dict(input_tokens=20, output_tokens=10,
                                           input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0),
                                           output_tokens_details=dict(reasoning_tokens=5)))
                ledger[i] = dict(model=model, status="returned", **bill)
        meta = dict(stop=None, budget_nanos=10**9, bound_nanos=charges(ledger.values())["bound_nanos"])
        report = summarize(sample, iter(records), ledger.copy(), {}, meta, {})
        self.assertEqual(len(report["rows"]), 39)
        for row in report["rows"]:
            self.assertIn(row["model"], MODELS)
            self.assertEqual(row["paired"]["both"], row["n"])
        self.assertNotIn("blue", json.dumps(report))
        ledger[1]["cost_nanos"] += 1
        with self.assertRaises(ValueError):
            summarize(sample, iter(records), ledger, {}, meta, {})
