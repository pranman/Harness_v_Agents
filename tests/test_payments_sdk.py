import unittest
from decimal import Decimal

from harness_lab.payments.fixtures import starting_files
from harness_lab.payments.sdk import Charge, Payments


class PaymentsTest(unittest.TestCase):
    def test_identical_single_receipts(self):
        for pence, pounds in [(1299, "12.99"), (5, "0.05"), (1, "0.01"), (200, "2.00")]:
            with self.subTest(pence=pence):
                sdk = Payments()
                sdk.charge("Ada", pence, "GBP")
                expected = [Charge("Ada", Decimal(pounds), "GBP")]
                self.assertEqual(sdk.calls, expected)
                sdk.reset()
                self.assertEqual(sdk.calls, [])
                sdk.create_charge(customer_id="Ada", amount=Decimal(pounds), currency="GBP")
                self.assertEqual(sdk.calls, expected)

    def test_no_lossy_conversion(self):
        sdk = Payments()
        for number in [False, 1.2, -1]:
            with self.assertRaises(ValueError):
                sdk.charge("Ada", number, "GBP")
        for amount in [12.99, Decimal("NaN"), Decimal("-1")]:
            with self.assertRaises(ValueError):
                sdk.create_charge(customer_id="Ada", amount=amount, currency="GBP")
        self.assertEqual(sdk.calls, [])

    def test_fresh_inputs(self):
        files = starting_files()
        files["checkout.py"] = "changed"
        self.assertIn('payments.charge(customer, 1299, "GBP")', starting_files()["checkout.py"])
        self.assertNotIn("late.py", files)
        self.assertIn("late.py", starting_files(late=True))
