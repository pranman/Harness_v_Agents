"""Chapter 04. Measure SQL statements and the complete response together."""

import argparse
import sqlite3
from contextlib import closing


def populate(db, count):
    db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY)")
    db.execute("CREATE TABLE lines (order_id INTEGER, position INTEGER, sku TEXT, "
               "PRIMARY KEY (order_id, position))")
    for order in range(1, count + 1):
        db.execute("INSERT INTO orders VALUES (?)", (order,))
        if order % 3:
            # Insert backwards. The response must use position, not insertion order.
            db.executemany("INSERT INTO lines VALUES (?, ?, ?)",
                           [(order, 2, "bag"), (order, 1, f"item-{order}")])
    db.commit()


def per_order(db):
    response = {}
    for (order,) in db.execute("SELECT id FROM orders ORDER BY id"):
        rows = db.execute("SELECT sku FROM lines WHERE order_id = ? ORDER BY position", (order,))
        response[order] = [sku for (sku,) in rows]
    return list(response.items())


def inner_join(db):
    response = {}
    for order, sku in db.execute(
        "SELECT o.id, l.sku FROM orders o JOIN lines l ON l.order_id = o.id "
        "ORDER BY o.id, l.position"
    ):
        response.setdefault(order, []).append(sku)
    return list(response.items())


def batched(db):
    response = {order: [] for (order,) in db.execute("SELECT id FROM orders ORDER BY id")}
    for order, sku in db.execute("SELECT order_id, sku FROM lines ORDER BY order_id, position"):
        response[order].append(sku)
    return list(response.items())


def measure(db, read):
    statements = []
    db.set_trace_callback(statements.append)
    try:
        response = read(db)
    finally:
        db.set_trace_callback(None)
    return response, len(statements)


def demonstrate(count):
    print(f"\nOrders requested = {count}")
    print("  Method              SELECTs    Response")
    with closing(sqlite3.connect(":memory:")) as db:
        populate(db, count)
        expected, calls = measure(db, per_order)
        print(f"  per order             {calls:5}    reference")
        for read in (inner_join, batched):
            response, calls = measure(db, read)
            verdict = "matches" if response == expected else f"WRONG, missing orders = {count - len(response)}"
            print(f"  {read.__name__:22}{calls:5}    {verdict}")
            if read is batched and (response != expected or calls > 2):
                raise RuntimeError("batched read failed its contract")
        if count <= 5:
            print("Expected response", expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=int, help="replace the default sizes, from 0 to 5000")
    args = parser.parse_args()
    if args.orders is not None and not 0 <= args.orders <= 5000:
        parser.error("choose 0 to 5000 orders")
    print("Ticket | Keep every order and line in order. Use at most two SELECTs.")
    for count in (3, 100) if args.orders is None else [args.orders]:
        demonstrate(count)


if __name__ == "__main__":
    main()
