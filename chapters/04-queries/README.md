# 04 · Fetching 100 orders in two queries

The order list makes one query for the orders and another for each
order’s lines. With 100 orders that’s 101 queries, the **N+1** pattern.
I wanted to see how far I could bring that down and still include
orders that didn’t have any lines yet.

Run from the project root with Python 3.11+ and its standard SQLite module.
The [demo](../../harness_lab/queries.py) traces real statements against
an in-memory database. Fixture setup finishes before counting starts.

```sh
python -m harness_lab.queries
python -m harness_lab.queries --orders 2
```

## Orders without lines <a id="decide-which-change-to-ship"></a>

Every third order has no lines yet. The caller expects an empty list for
it, with orders sorted by ID and lines sorted by position. I counted
the statements each version ran and compared the whole response.

| Implementation | 3 orders | 100 orders | Complete response? |
| --- | ---: | ---: | --- |
| Fetch lines per order | 4 | 101 | Yes |
| Inner join | 1 | 1 | Loses 1 and 33 orders respectively |
| Fetch orders, then all lines | 2 | 2 | Yes |

The inner join can only emit matching pairs. A parent with no lines
has no match. The two-query version starts every order with an empty
list and appends the lines during a second pass. The check compares the
entire ordered response before accepting the statement count.

With `--orders 2` there are no empty orders and all three methods
agree. With `--orders 3` the inner join loses order 3. A version I’d
also try is a left join. Where there’s no matching line, I’d want the
order to have an empty list. Adding a null item would change the response.

## What changes with pagination? <a id="apply-the-check-to-a-real-endpoint"></a>

If I were testing just the list function, I’d count the SQL it ran
during one request, excluding authentication and setup. I’d compare
an empty page, a small one and a full one, with repeated products,
missing lines and ties in the sort order. I’d want the same ordered
results and a query count that stayed fixed as the page grew.

This example reads the whole table. For a paginated service I’d limit
the second query to the order IDs on the page, with the same permissions
and snapshot. I haven’t measured the rows transferred, memory use or
elapsed time here. Those could change even with fewer round trips.

[Local checks](../../tests/test_queries.py) · [Project guide](../../README.md)
