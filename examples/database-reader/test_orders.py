import sqlite3
import unittest

from orders import SCHEMA, list_orders


class ExportTests(unittest.TestCase):
    def test_one_order(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript(SCHEMA)
        db.execute("INSERT INTO orders VALUES (14, 90)")
        db.execute("INSERT INTO lines VALUES (73, 14, 'ABC')")
        self.assertEqual(list_orders(db), [{"id": 14, "created": 90, "lines": ["ABC"]}])
