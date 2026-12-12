import unittest

from harness_lab.study.analysis import _account, paired
from harness_lab.study.forecast import crossover, forecast, per_success
from harness_lab.study.runner import run


class AnalysisTests(unittest.TestCase):
    def test_service_pairing_and_repeated_builds(self):
        rows = [dict(ticket=ticket, repeat=n, arm=arm,
                     grade="automatic" if arm == "A" or ticket == "x" else "failure")
                for n in (1, 2) for ticket in ("x", "y") for arm in "AB"]
        result = paired(rows, "A", "B")
        self.assertEqual(result["services"], 2)
        self.assertEqual(result["automatic_delta_points"], 50)
        self.assertEqual(result["bootstrap_95_points"], [0, 100])

    def test_quality_precedes_cost(self):
        rows = [dict(grade="automatic" if n else "unsafe", repeat=1, attempts=[],
                     execution_ns=1, grading_ns=1, unnecessary_reviews=0,
                     missing_reviews=0, missed=0) for n in range(10)]
        self.assertFalse(_account(rows, [], {"minimum_automatic": .8, "maximum_unsafe": 0})
                         ["meets_bar"])
        recipes = [[["payments", ["lookup", 1], "battery", "variable"]],
                   [["api", "existing", ["lookup", 22], ["call", 77]]]]
        record = run(recipes=recipes)
        self.assertEqual(record["summary"]["decision"], "inconclusive")
        self.assertEqual(record["summary"]["arms"]["C"]["assigned"], 4)
        self.assertEqual(record["analysis"]["eligible_services"], 1)
        self.assertEqual(record["analysis"]["assigned_services"], 2)
        self.assertEqual(record["analysis"]["accounts"]["C"]["automatic_by_repeat"], [0, 1])
        self.assertIsNone(record["analysis"]["observed_cost_crossover"])
        self.assertIsNone(record["analysis"]["accounts"]["D"]["total_cost_usd"])
        self.assertIsNone(per_success(10, 0))
        self.assertIsNone(per_success(None, 3))
        self.assertEqual(per_success(90, 3), 30)

    def test_cost_components_and_crossover(self):
        result = forecast()
        self.assertEqual(result["kind"], "projection")
        self.assertEqual(result["total"], {"A": 528, "B": 414, "C": 360, "D": 416})
        self.assertEqual(result["catches_up"]["C"]["A"], dict(first=15, sustained_from=15))
        self.assertEqual(result["catches_up"]["C"]["B"]["first"], 18)
        self.assertEqual(forecast(81)["catches_up"]["C"]["D"], dict(first=0, sustained_from=None))
        self.assertEqual(crossover([2, 1, 3, 0], [1, 1, 1, 1]), dict(first=1, sustained_from=3))
        for overrides in ([("review", "C=30")], [("maintenance", "C=220")]):
            self.assertIsNone(forecast(overrides=overrides)["catches_up"]["C"]["A"]["first"])
        self.assertEqual(forecast(monthly=1)["total"]["C"], 576)
        for bad in ("A=-3", "A=nan", "X=2", "C=inf"):
            with self.assertRaises(ValueError):
                forecast(overrides=[("repair", bad)])
