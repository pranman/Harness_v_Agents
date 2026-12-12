# 04 · Can the order list stay complete in two queries?

A list endpoint fetches orders and then queries each order for its lines.
That pattern is called **N+1**. Fetching 100 orders costs 101 statements.
Each individual query can be quick while the whole page gets slower.

Run from the project root with Python 3.11+ and its standard SQLite module.
The [demo](../../harness_lab/queries.py) traces real statements against
an in-memory database. Fixture setup finishes before counting starts.

```sh
python -m harness_lab.queries
python -m harness_lab.queries --orders 2
```

## Decide which change to ship

Every third order has no lines yet. The caller expects an empty list for
it, with orders sorted by ID and lines sorted by position. Predict which
implementation loses order 3.

| Implementation | 3 orders | 100 orders | Complete response? |
| --- | ---: | ---: | --- |
| Fetch lines per order | 4 | 101 | Yes |
| Inner join | 1 | 1 | Loses 1 and 33 orders respectively |
| Fetch orders, then all lines | 2 | 2 | Yes |

The inner join can only emit matching pairs. A parent with no lines
has no match. The two-query version starts every order with an empty
list and appends the lines during a second pass. The check compares the
entire ordered response before accepting the statement count.

**Try it.** The two-order run has no empty orders, so all three methods
agree. Add a third. One new input changes the decision. Then try building
a single-query version with a left join. When the line is absent, retain
the order with an empty list instead of appending a null item.

## Apply the check to a real endpoint

Capture SQL around one request. Keep authentication and setup outside
the count if you are testing only the list function. Run it for an empty
page, a small page and a full page. Include repeated products, missing
children and a tie in the normal sort key. Compare actual ordered values
and enforce a query budget that stays fixed as the page grows.

This example reads the whole table. For a paginated service, restrict the
second read to the requested parent IDs and preserve the same permissions
and snapshot. A query budget measures round trips. Check transferred rows,
memory and elapsed time separately before claiming a speedup.

[Local checks](../../tests/test_queries.py) · [Project guide](../../README.md)
