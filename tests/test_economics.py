from contextlib import redirect_stdout
from io import StringIO
import unittest

from harness_lab.economics import compare, main
from harness_lab.study.forecast import DEFAULTS


class EconomicsTests(unittest.TestCase):
    def show(self, *args):
        with redirect_stdout(StringIO()) as output:
            main(args)
        return output.getvalue()

    def test_timing_and_costs(self):
        output = self.show()
        self.assertIn("GBP 360.00", output)
        self.assertIn("GBP 528.00", output)
        self.assertIn("at ticket 15", output)
        self.assertIn("No catch-up", self.show("--review", "30"))
        self.assertIn("does not last", self.show("--against", "D", "--tickets", "81"))

    def test_all_failures_stay_in_total_cost(self):
        output = self.show("--automatic", "0")
        self.assertIn("GBP 360.00", output)
        self.assertIn("undefined", output)
        self.assertNotIn("first costs", output)
        self.assertIn("unsafe edit blocks", self.show("--unsafe", "1"))
        self.assertIn("Coverage differs", self.show("--automatic", "22"))
        matched = self.show("--automatic", "20", "--baseline-automatic", "20")
        self.assertIn("per safe automatic completion GBP 18.00", matched)

    def test_inconsistent_quality_counts_are_invalid(self):
        with self.assertRaises(ValueError):
            compare(DEFAULTS["C"], DEFAULTS["A"], tickets=10, monthly=10,
                    hourly=60, automatic=10, unsafe=1)
