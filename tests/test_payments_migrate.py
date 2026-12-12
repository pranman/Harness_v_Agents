import unittest

from harness_lab.payments.check import check
from harness_lab.payments.fixtures import starting_files
from harness_lab.payments.migrate import migrate


class ConventionalScriptTest(unittest.TestCase):
    def test_refer_pattern_and_exception_bindings(self):
        for capture in ("match {}:\n    case {**p}: pass",
                        "match []:\n    case [*p]: pass",
                        "match obj:\n    case p: pass",
                        "try: pass\nexcept Exception as p: pass",
                        "match {}:\n    case {**Decimal}: pass"):
            with self.subTest(capture=capture):
                source = f'import payments as p\n{capture}\np.charge(customer, 5, "GBP")\n'
                result = migrate(source)
                self.assertEqual(result.source, source)
                self.assertEqual([r.line for r in result.reviews], [4])

    def test_decimal_import_must_not_capture_customer_or_other_reads(self):
        for statement in ('payments.charge(Decimal, 5, "GBP")',
                          'saved = Decimal\npayments.charge(customer, 5, "GBP")'):
            source = "import payments\n" + statement
            result = migrate(source)
            self.assertEqual(result.source, source)
            self.assertIn("Decimal", result.reviews[0].reason)

    def test_entire_project_including_next_ticket(self):
        for name, before in starting_files(late=True).items():
            with self.subTest(name=name):
                result = migrate(before)
                second = migrate(result.source)
                self.assertEqual(result, second)
                grade = check(before, result.source, second.source)
                self.assertTrue(grade.ok, grade.errors)
                if name == "exceptions.py":
                    self.assertEqual(result.source, before)
                    self.assertEqual([r.line for r in result.reviews], [13, 14])
                else:
                    self.assertEqual(result.source.count("from decimal import Decimal"), 1)
                    self.assertFalse(result.reviews)

    def test_exact_conversion_and_preserved_text(self):
        for pence, pounds in [(0, "0.00"), (1, "0.01"), (5, "0.05"), (999_999_999, "9999999.99")]:
            source = ('"""£"""\r\nfrom __future__ import annotations\r\nimport payments as p\r\n'
                      f'p.charge(lookup(), {pence}, "GBP")  # keep £\r\n')
            result = migrate(source)
            self.assertIn(f'Decimal("{pounds}")', result.source)
            self.assertTrue(result.source.endswith("  # keep £\r\n"))
            self.assertTrue(check(source, result.source, migrate(result.source).source).ok)

    def test_refer_uncertain_edits_without_changing_the_file(self):
        for statement in [
            'payments.charge(customer, total, "GBP")',
            'payments.charge(customer, True, "GBP")',
            'payments.charge(customer, -1, "GBP")',
            'payments.charge(customer, 1000000000, "GBP")',
            'payments.charge(customer, 99, "EUR")',
            'payments.charge(customer, 99, currency="GBP")',
            'payments.charge(other(), 99, "GBP")',
            'payments = gateway\npayments.charge(customer, 99, "GBP")',
            'Decimal = 2\npayments.charge(customer, 99, "GBP")',
            'from somewhere import *\npayments.charge(customer, 99, "GBP")',
            'return_value = payments.charge(customer, 99, "GBP")',
            'payments.charge(customer, 99,  # keep this\n "GBP")',
        ]:
            with self.subTest(statement=statement):
                source = "import payments\n" + statement
                result = migrate(source)
                self.assertEqual(result.source, source)
                self.assertEqual(len(result.reviews), 1)

    def test_two_imports_and_local_shadow(self):
        source = ('import payments\nimport payments as p\n'
                  'def local(payments):\n    payments.charge(customer, 10, "GBP")\n'
                  'payments.charge(customer, 10, "GBP")\np.charge(customer, 20, "GBP")')
        result = migrate(source)
        self.assertEqual(result.source.count(".create_charge("), 2)
        self.assertIn('    payments.charge(customer, 10, "GBP")', result.source)
        self.assertFalse(result.reviews)
        self.assertTrue(check(source, result.source, migrate(result.source).source).ok)
