"""Exercise generated adapters locally, without a provider or the evaluation seeds."""

from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from repair_lab import compat
from repair_lab.compat import (PRACTICE, assess, demo, grade, grade_details, scoring_digest,
                               tickets, witnesses)


class AdapterTests(unittest.TestCase):
    def test_visible_checks_miss_the_reversal(self):
        t = PRACTICE
        swapped = demo(t, "swap")
        with patch.object(compat, "witnesses", side_effect=AssertionError("probe leak")):
            first = assess(t, swapped, probes=False)
        self.assertTrue(first.passed)
        self.assertEqual((first.mask, first.total, first.feedback), ((True,) * 5, 0, ""))
        check = assess(t, swapped)
        self.assertIn("quote(2, 3) expected 305, got 270", check.feedback)
        self.assertEqual((check.visible, check.probes, check.total), (5, 2, 8))
        run, _ = compat._adapter(t, swapped)
        self.assertEqual(run(compat.Call((2,), (("zone", 3),))), "argument binding error")
        self.assertEqual(run(compat.Call((2, 3, True), ())), "argument binding error")
        close = assess(t, demo(t, "boundary"))
        self.assertEqual((close.visible, close.probes), (5, 7))
        self.assertIn("quote(10, 2, tracked=True) expected 750, got 650", close.feedback)
        self.assertTrue(assess(t, demo(t)).passed)

    def test_independent_witnesses_and_reference(self):
        for t in tickets(501, 48):
            reference = demo(t)
            with self.subTest(index=t.index):
                self.assertTrue(grade(t, reference, 502))
                self.assertTrue(assess(t, reference).passed)
                for i, (fault, _) in enumerate(witnesses(t)):
                    defective = demo(t, fault)
                    self.assertFalse(assess(t, defective).mask[5 + i])
                    self.assertFalse(grade(t, defective, 502))
        # If the deliberately broken implementation also passes, the
        # proposed witness cannot be used as evidence against a repair.
        with patch.object(compat, "demo", return_value=demo(PRACTICE)):
            with self.assertRaisesRegex(ValueError, "Unverified"):
                witnesses(replace(PRACTICE, index=-2))

    def test_reproducibility_and_separation(self):
        sample = tickets(503, 12)
        self.assertEqual(sample, tickets(503, 12))
        self.assertNotEqual(sample, tickets(504, 12))
        self.assertEqual(len({t.task for t in sample + [PRACTICE]}), 13)
        self.assertEqual({t.family for t in sample}, set(compat.FAMILIES))
        self.assertEqual(scoring_digest(sample, 505), scoring_digest(sample, 505))
        self.assertNotEqual(scoring_digest(sample, 505), scoring_digest(sample, 506))
        for t in sample:
            public = {c for c, _ in compat._visible(t)}
            public.update(c for _, (c, _) in witnesses(t))
            hidden = list(compat._scoring(t, 505))
            self.assertEqual(len(hidden), 60)
            private = {c for _, c, _ in hidden}
            self.assertEqual(len(private), 60)
            self.assertTrue(private.isdisjoint(public))
            self.assertFalse(any(str(call) in t.task for call in private))
            self.assertEqual(sum(active for active, _, _ in hidden), 20)

    def test_preservation_and_feature_are_separate(self):
        t = PRACTICE
        old = grade_details(t, demo(t, "feature"), 507)
        wrong = grade_details(t, demo(t, "always"), 507)
        self.assertTrue(old.preservation and not old.feature)
        self.assertTrue(wrong.feature and not wrong.preservation)
        self.assertFalse(old.passed or wrong.passed)
        # The five and the public witnesses can all pass even when an
        # implementation is wrong on the rest of the input domain.
        plan = json.loads(demo(t))
        plan["price"] = ["if", [">", "weight", 12], 0, plan["price"]]
        answer = json.dumps(plan)
        self.assertTrue(assess(t, answer).passed)
        self.assertFalse(grade(t, answer, 507))

    def test_contract_corners(self):
        for family, prices in {
            "tier": (835, 750, 2515),
            "cap": (735, 590, 2415),
            "rebate": (735, 495, 2084),
            "excess": (735, 650, 2425),
        }.items():
            t = replace(PRACTICE, family=family)
            run, _ = compat._adapter(t, demo(t))
            calls = [compat.Call(pair, (("tracked", True),)) for pair in
                     ((9, 5), (10, 2), (11, 25))]
            self.assertEqual(tuple(run(c) for c in calls), prices)

    def test_malformed_or_unbounded_plans(self):
        t = PRACTICE
        base = json.loads(demo(t))
        bad = [None, "", "not JSON", "0", "{}", "[]" * 600, "[" * 1024,
               '{"price":0,' + demo(t)[1:]]
        for field, value in (
            ("price", True), ("price", 0.1), ("price", float("nan")),
            ("price", ["*", 100_001, 3]), ("price", ["exec", "weight"]),
            ("price", ["if", 1, 7, ["bad"]]), ("price", ["+", 1, ["**", 3, 4]]),
            ("args", ["zone", "zone"]), ("args", [[], {}]), ("default", False),
            ("option", "other"), ("extra", 1),
        ):
            bad.append(json.dumps({**base, field: value}))
        expr = 1
        for _ in range(9):
            expr = ["+", 1, expr]
        bad.append(json.dumps({**base, "price": expr}))
        for answer in bad:
            check = assess(t, answer)
            self.assertFalse(check.valid or any(check.mask))
            self.assertEqual(len(check.mask), 13)
            self.assertFalse(grade(t, answer, 508))
        for expr, error in ((["//", 5, 0], "arithmetic"), (["=", 1, 1], "type")):
            check = assess(t, json.dumps({**base, "price": expr}))
            self.assertTrue(check.valid)
            self.assertIn(error, check.feedback)
            self.assertFalse(any(check.mask))
