import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from harness_lab.migration import EXPECTED, Interrupted, backfill, prepare, snapshot


class ResumeTest(unittest.TestCase):
    def test_every_interruption_and_partial_last_batch(self):
        for size in (1, 2, 4, 6):
            for index in range(0, len(EXPECTED), size):
                with self.subTest(size=size, index=index), TemporaryDirectory() as root:
                    db = Path(root) / "test.sqlite"
                    prepare(db)
                    with self.assertRaises(Interrupted):
                        backfill(db, size, interrupt=index // size + 1)
                    cursor = EXPECTED[index - 1][0] if index else 0
                    self.assertEqual(snapshot(db), (cursor, EXPECTED[:index]))
                    self.assertEqual(backfill(db, size), len(EXPECTED) - index)
                    self.assertEqual(backfill(db, size), 0)
                    self.assertEqual(snapshot(db), (21, EXPECTED))

    def test_zero_new_inserts_is_not_proof_of_completeness(self):
        with TemporaryDirectory() as root:
            db = Path(root) / "test.sqlite"
            prepare(db)
            with self.assertRaises(Interrupted):
                backfill(db, 2, interrupt=2, unsafe=True)
            self.assertEqual(snapshot(db), (11, EXPECTED[:2]))
            backfill(db, 2)
            self.assertEqual(backfill(db, 2), 0)
            self.assertEqual(snapshot(db), (21, EXPECTED[:2] + EXPECTED[4:]))

    def test_partial_insert_cannot_escape_a_rolled_back_batch(self):
        with TemporaryDirectory() as root:
            db = Path(root) / "test.sqlite"
            prepare(db)
            with closing(sqlite3.connect(db)) as connection, connection:
                connection.execute("INSERT INTO receipts VALUES (4, '0.00')")
            with self.assertRaises(sqlite3.IntegrityError):
                backfill(db, 2)
            self.assertEqual(snapshot(db), (0, ((4, "0.00"),)))
