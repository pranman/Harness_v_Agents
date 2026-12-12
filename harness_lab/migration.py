"""Chapter 09. Interrupt a local SQLite backfill, reopen it and check every row."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = ((2, 1299), (4, 0), (8, 5), (11, 200), (20, 1), (21, 1299))
# Independent expectations catch a shared conversion mistake even if both runs agree.
EXPECTED = ((2, "12.99"), (4, "0.00"), (8, "0.05"), (11, "2.00"), (20, "0.01"), (21, "12.99"))


class Interrupted(Exception):
    """Simulate an interruption after moving the cursor but before writing rows."""


def prepare(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, pence INTEGER NOT NULL)")
        db.executemany("INSERT INTO orders VALUES (?, ?)", SOURCE)
        db.execute("CREATE TABLE receipts (order_id INTEGER PRIMARY KEY, pounds TEXT NOT NULL)")
        db.execute("CREATE TABLE progress (last_id INTEGER NOT NULL)")
        db.execute("INSERT INTO progress VALUES (0)")


def snapshot(path):
    with closing(sqlite3.connect(path)) as db:
        last = db.execute("SELECT last_id FROM progress").fetchone()[0]
        rows = tuple(db.execute("SELECT order_id, pounds FROM receipts ORDER BY order_id"))
        return last, rows


def backfill(path, size, *, interrupt=None, unsafe=False):
    """One writer, immutable input, increasing positive IDs with gaps."""
    if size < 1:
        raise ValueError("batch size must be positive")
    written = 0
    batch = 0
    with closing(sqlite3.connect(path)) as db:
        while True:
            last = db.execute("SELECT last_id FROM progress").fetchone()[0]
            rows = db.execute("SELECT id, pence FROM orders WHERE id > ? ORDER BY id LIMIT ?",
                              (last, size)).fetchall()
            if not rows:
                return written
            batch += 1
            with db:
                db.execute("UPDATE progress SET last_id = ?", (rows[-1][0],))
                if unsafe:
                    db.commit()  # Deliberate bug. The cursor can now outrun the data.
                if interrupt == batch:
                    raise Interrupted
                db.executemany("INSERT INTO receipts VALUES (?, ?)", [
                    (order, f"{pence // 100}.{pence % 100:02d}") for order, pence in rows
                ])
            written += len(rows)


def demonstrate(size=2, interrupt=2):
    with TemporaryDirectory() as temp:
        print(f"Ticket | Convert {len(SOURCE)} orders in batches of {size}. Stop in batch {interrupt}.")
        baseline = Path(temp) / "baseline.sqlite"
        prepare(baseline)
        backfill(baseline, size)
        expected = snapshot(baseline)
        if expected != (SOURCE[-1][0], EXPECTED):
            raise RuntimeError("the uninterrupted run disagrees with the expected receipts")
        for unsafe in (True, False):
            label = "split commits" if unsafe else "one transaction"
            path = Path(temp) / f"{label}.sqlite"
            prepare(path)
            try:
                backfill(path, size, interrupt=interrupt, unsafe=unsafe)
            except Interrupted:
                cursor, saved = snapshot(path)
                print(f"\n{label} | reopened at ID {cursor}, {len(saved)} durable receipts")
            else:
                raise ValueError("the chosen batch never ran")
            resumed = backfill(path, size, unsafe=unsafe)
            final = snapshot(path)
            retried = backfill(path, size, unsafe=unsafe)
            if retried or snapshot(path) != final:
                raise RuntimeError("retry changed a completed backfill")
            print(f"Resumed with {resumed} inserts. Retry added {retried}. Final cursor {final[0]}.")
            missing = [key for key, amount in EXPECTED if (key, amount) not in final[1]]
            if unsafe and missing:
                print(f"FAIL as expected | missing receipts for orders {missing}")
            elif not unsafe and final == expected:
                print("PASS | exact match to independent receipts and uninterrupted run")
                print(final[1])
            else:
                raise RuntimeError(f"unexpected result from {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=2, help="orders per transaction")
    parser.add_argument("--interrupt", type=int, default=2, help="one-based batch number")
    args = parser.parse_args()
    if args.size < 1 or args.interrupt < 1 or (args.interrupt - 1) * args.size >= len(SOURCE):
        parser.error("choose a positive size and a batch that contains at least one order")
    demonstrate(args.size, args.interrupt)


if __name__ == "__main__":
    main()
