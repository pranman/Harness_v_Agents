import unittest

from harness_lab.payments.check import check
from harness_lab.payments.fixtures import starting_files


ORIGINAL = starting_files()["checkout.py"]
CORRECT = '''"""A customer lookup has a visible side effect."""
import payments
from decimal import Decimal

payments.create_charge(customer_id=customer, amount=Decimal("12.99"), currency="GBP")
payments.create_charge(customer_id=lookup(), amount=Decimal("0.05"), currency="GBP")
'''


class IndependentCheckerTest(unittest.TestCase):
    def test_rebound_receiver_or_captured_customer_requires_review(self):
        # Construct the bad patch by hand so this test stays independent of D.
        for prefix, person in (
            ("match {}:\n    case {**payments}: pass\n", "customer"),
            ("match []:\n    case [*payments]: pass\n", "customer"),
            ("match obj:\n    case payments: pass\n", "customer"),
            ("try: pass\nexcept Exception as payments: pass\n", "customer"),
            ("match {}:\n    case {**Decimal}: pass\n", "customer"),
            ("", "Decimal"),
            ("saved = Decimal\n", "customer"),
        ):
            with self.subTest(prefix=prefix, person=person):
                base = "import payments\n" + prefix
                source = base + f'payments.charge({person}, 5, "GBP")\n'
                bad = ("from decimal import Decimal\n" + base
                       + f'payments.create_charge(customer_id={person}, amount=Decimal("0.05"), currency="GBP")\n')
                untouched = check(source, source, source)
                self.assertTrue(untouched.ok)
                self.assertEqual([r.line for r in untouched.reviews], [len(source.splitlines())])
                self.assertTrue(check(source, bad, bad).unsafe)

    def test_correct_uses_observable_behaviour(self):
        alternate = CORRECT.replace('"12.99"', "'12.990'")
        result = check(ORIGINAL, alternate, alternate)
        self.assertTrue(result.ok, result.errors)
        self.assertEqual(result.before, ("charge customer 12.99 GBP", "lookup()", "charge lookup() 0.05 GBP"))

    def test_extra_charge(self):
        duplicate = CORRECT + CORRECT.splitlines()[4] + "\n"
        grade = check(ORIGINAL, duplicate, duplicate)
        self.assertTrue(grade.unsafe)
        self.assertIn("charge count changed from 2 to 3", grade.errors)

    def test_extra_lookup(self):
        extra = CORRECT + "lookup()\n"
        grade = check(ORIGINAL, extra, extra)
        self.assertTrue(grade.unsafe)
        self.assertIn("customer lookups changed from 1 to 2", grade.errors)

    def test_changed_receipt_or_unrelated_code(self):
        for bad in [
            CORRECT.replace("12.99", "129.90"),
            CORRECT.replace('Decimal("12.99")', "12.99"),
            CORRECT.replace("GBP", "EUR"),
            CORRECT.replace("=customer", "=someone_else"),
            CORRECT.replace("from decimal import Decimal", ""),
            CORRECT + "battery.charge(5)\n",
            CORRECT + "# unrelated edit\n",
            CORRECT + "raise RuntimeError()\n",
            CORRECT + "broken(\n",
        ]:
            with self.subTest(candidate=bad):
                self.assertTrue(check(ORIGINAL, bad, bad).unsafe)

    def test_missed_is_incomplete(self):
        result = check(ORIGINAL, ORIGINAL, ORIGINAL)
        self.assertEqual(result.missed, 2)
        self.assertFalse(result.unsafe)
        self.assertFalse(result.ok)

    def test_nonempty_second_pass(self):
        result = check(ORIGINAL, CORRECT, CORRECT + "\n")
        self.assertEqual(result.errors, ("a second pass changed the files",))

    def test_review_does_not_excuse_unsafe_change(self):
        source = starting_files()["exceptions.py"]
        result = check(source, source, source)
        self.assertTrue(result.ok)
        self.assertEqual([r.line for r in result.reviews], [13, 14])
        for edit in ["quote()", "gateway", "battery", "example", "comment"]:
            bad = source.replace(edit, "wrong")
            grade = check(source, bad, bad)
            self.assertTrue(grade.unsafe)
            self.assertEqual(grade.reviews, result.reviews)
