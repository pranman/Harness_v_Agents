"""Offline regression checks for the order export. Run python -m unittest -v test_export_harness test_orders."""

import json
import sqlite3
import unittest
from contextlib import closing
from itertools import zip_longest

from orders import SCHEMA, list_orders


READ_BUDGET = 2  # README.md, for the complete export
CASES = ((3, 100, 0), (100, 100, 0), (3, 9000, 2), (100, 9000, 2))


def expected_export(size, base, empty):
    """Specify the answer in export order before creating the database."""
    rows = []
    for position in range(size):
        # IDs rise within each timestamp tie but fall across timestamps.
        pair, within_pair = divmod(position, 2)
        key = base + 10 * (size - pair) + 3 * within_pair
        if position == empty:
            lines = []
        elif position == 1:
            lines = [f"Z{key}", f"A{key}"]
        else:
            lines = [f"Z{key}", f"A{key}", f"A{key}"]
        rows.append({"id": key, "created": 500 - pair, "lines": lines})
    return rows


def seed(db, rows):
    db.executescript(SCHEMA)
    db.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        ((row["id"], row["created"]) for row in reversed(rows)),
    )
    # Insert in reverse line ID order. SKU order and duplicate counts matter.
    lines = [
        (10 * row["id"] + i, row["id"], sku)
        for row in rows
        for i, sku in enumerate(row["lines"])
    ]
    db.executemany("INSERT INTO lines VALUES (?, ?, ?)", reversed(lines))
    db.commit()


class IncompleteCheck(AssertionError):
    pass


class WrongData(AssertionError):
    pass


class TooManyReads(AssertionError):
    pass


def measure(db, reader, size):
    statements = []
    probe = "SELECT COUNT(*) FROM orders"
    db.set_trace_callback(statements.append)
    try:
        if db.execute(probe).fetchone() != (size,) or statements != [probe]:
            raise IncompleteCheck("Could not verify seed size and SQL trace")
        statements.clear()
        payload = json.dumps(reader(db), allow_nan=False)
        # This reader is read-only. Count every statement except transaction
        # boundaries so CTEs and statements with leading comments count too.
        reads = sum(
            sql.strip().split()[0].upper() not in {"BEGIN", "COMMIT", "ROLLBACK", "END"}
            for sql in statements
        )
        statements.clear()
        db.execute(probe).fetchone()
        if statements != [probe] or not reads:
            raise IncompleteCheck(f"Missing SQL trace during export ({reads} reads)")
    finally:
        db.set_trace_callback(None)
    return json.loads(payload), reads


def check_export(reader, size, base, empty):
    expected = expected_export(size, base, empty)
    with closing(sqlite3.connect(":memory:")) as db:
        seed(db, expected)
        actual, reads = measure(db, reader, size)
    label = (
        f"{reader.__name__} size={size} base={base} "
        f"empty_row={empty + 1} reads={reads}"
    )
    print(label, flush=True)
    if not isinstance(actual, list):
        raise WrongData(f"{label} expected a list, got {type(actual).__name__}")
    pairs = zip_longest(expected, actual, fillvalue="<missing>")
    for index, (want, got) in enumerate(pairs, 1):
        # Compare JSON types as well as values (e.g. 1 and true differ).
        if json.dumps(want, sort_keys=True) != json.dumps(got, sort_keys=True):
            raise WrongData(
                f"{label} first difference at row {index}: expected {want!r}, got {got!r}"
            )
    if reads > READ_BUDGET:
        raise TooManyReads(f"{label} exceeds the {READ_BUDGET}-read budget")


def lookup_per_order(db):
    return [
        {
            "id": key,
            "created": created,
            "lines": [
                sku for (sku,) in db.execute(
                    "SELECT sku FROM lines WHERE order_id=? ORDER BY id", (key,)
                )
            ],
        }
        for key, created in db.execute(
            "SELECT id, created FROM orders ORDER BY created DESC, id"
        )
    ]


def inner_join(db):
    orders = {}
    for key, created, sku in db.execute(
        """SELECT o.id, o.created, l.sku FROM orders o
           JOIN lines l ON l.order_id = o.id
           ORDER BY o.created DESC, o.id, l.id"""
    ):
        row = orders.setdefault(key, {"id": key, "created": created, "lines": []})
        row["lines"].append(sku)
    return list(orders.values())


class ExportHarnessTests(unittest.TestCase):
    def test_complete_export(self):
        for case in CASES:
            with self.subTest(case=case):
                check_export(list_orders, *case)

    def test_correct_but_n_plus_one(self):
        for size, base, empty in CASES:
            with self.subTest(size=size, base=base):
                with self.assertRaisesRegex(TooManyReads, f"reads={size + 1} exceeds"):
                    check_export(lookup_per_order, size, base, empty)

    def test_fast_but_incomplete(self):
        for size, base, empty in CASES:
            with self.subTest(size=size, base=base):
                message = f"reads=1 first difference at row {empty + 1}:"
                with self.assertRaisesRegex(WrongData, message) as failure:
                    check_export(inner_join, size, base, empty)
                print(f"Expected rejection: {failure.exception}", flush=True)

    def test_sql_during_serialisation_counts(self):
        def lazy_reader(db):
            class LazyRows(list):
                def __iter__(self):
                    db.execute("SELECT 1").fetchone()
                    return super().__iter__()

            # Keep this counter check independent of the real reader's plan.
            db.execute("SELECT COUNT(*) FROM orders").fetchone()
            db.execute("SELECT COUNT(*) FROM lines").fetchone()
            return LazyRows(expected_export(3, 100, 0))

        with self.assertRaisesRegex(TooManyReads, "reads=3 exceeds"):
            check_export(lazy_reader, 3, 100, 0)

    def test_blind_counter_fails(self):
        class BlindConnection(sqlite3.Connection):
            def set_trace_callback(self, callback):
                pass

        with closing(sqlite3.connect(":memory:", factory=BlindConnection)) as db:
            seed(db, expected_export(3, 100, 0))
            with self.assertRaisesRegex(IncompleteCheck, "SQL trace"):
                measure(db, list_orders, 3)
