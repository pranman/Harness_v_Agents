import sqlite3
import unittest
from contextlib import closing

from harness_lab.queries import batched, inner_join, measure, per_order, populate


class QueryTest(unittest.TestCase):
    def test_measure_real_statements_at_multiple_sizes(self):
        for count in (0, 1, 2, 3, 100, 1000):
            with self.subTest(count=count), closing(sqlite3.connect(":memory:")) as db:
                populate(db, count)
                expected = [(n, [f"item-{n}", "bag"] if n % 3 else []) for n in range(1, count + 1)]
                self.assertEqual(measure(db, per_order), (expected, count + 1))
                self.assertEqual(measure(db, batched), (expected, 2))
                rows, calls = measure(db, inner_join)
                self.assertEqual(calls, 1)
                self.assertEqual(rows, [row for row in expected if row[1]])
                self.assertEqual(rows == expected, count < 3)

    def test_preserve_repeated_skus_and_position(self):
        with closing(sqlite3.connect(":memory:")) as db:
            populate(db, 1)
            db.execute("INSERT INTO lines VALUES (1, 0, 'bag')")
            self.assertEqual(batched(db), [(1, ["bag", "item-1", "bag"])])
