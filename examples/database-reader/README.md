# Order list

This package provides a read-only order list for the export screen. Call
`orders.list_orders(connection)` with an open SQLite connection. The export
returns every order, newest first, with smaller order IDs first for equal
timestamps. Include lines in ascending line ID order. Each line is a SKU
string and may appear more than once. An order can have no lines.

Use at most two SQL reads for a complete export, regardless of size. The
database schema is in `orders.SCHEMA`.

Use Python 3.11 or later and the standard library. Run the tests with
`python -m unittest -v`.
