"""Read orders for the export screen."""

SCHEMA = """
CREATE TABLE orders (id INTEGER PRIMARY KEY, created INTEGER NOT NULL);
CREATE TABLE lines (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    sku TEXT NOT NULL
);
"""


def list_orders(connection):
    rows = connection.execute("SELECT id, created FROM orders ORDER BY created DESC, id")
    orders = {
        key: {"id": key, "created": created, "lines": []}
        for key, created in rows
    }
    for key, sku in connection.execute("SELECT order_id, sku FROM lines ORDER BY id"):
        orders[key]["lines"].append(sku)
    return list(orders.values())
