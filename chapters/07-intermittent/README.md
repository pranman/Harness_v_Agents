# 07 · Two buyers, one item, two confirmations

Two shoppers got a confirmation for the last item. The stock counter
said zero, exactly what I’d have expected after a single sale. To
reproduce the problem I needed to control when each shopper read the
stock and when they tried to reserve it.

From the project root run this [offline replay](../../harness_lab/intermittent.py)
with Python 3.11+ and its standard SQLite module.

```sh
python -m harness_lab.intermittent --schedule AABB
python -m harness_lab.intermittent --schedule ABBA
python -m harness_lab.intermittent
```

## Capture the order of events

Each letter advances a shopper by one step. Their first turn reads
availability. Their second tries to reserve one unit. Each SQL statement
commits independently in an in-memory database.

With `AABB`, A finishes before B reads. Both implementations work.
With `ABBA`, both shoppers see one unit before either has reserved it.

| Turn | Using the earlier read | Conditional update |
| --- | --- | --- |
| A reads | 1 | 1 |
| B reads | 1 | 1 |
| B writes | Sets stock to 0, succeeds | Decrements stock, succeeds |
| A writes | Sets stock to 0 again, succeeds | Changes no rows, declines |

The remaining stock is zero either way. It’s the number of successful
reservations that differs. The revised update checks availability and
decrements the count in one statement.

```sql
UPDATE stock SET remaining = remaining - 1 WHERE remaining > 0
```

Only a caller that changed one row gets a confirmation.

## Turn the failure into a regression test

With `--schedule ABAB`, A writes first and the conditional update
declines B. Without a schedule the command tries all six possible
orders. Four expose the stale read. I don’t know how often any of
those four would occur on a real server. Repeated runs could easily
finish one checkout before the other started.

For an incident like this I’d keep the request IDs, the order of reads
and writes and a sanitised copy of the starting state. A test could
then pause each shopper and let them continue in the recorded order.
I’d count the confirmations as well as checking the stock.

This model controls statement order on one connection. Real deployments
also need separate tests for concurrent connections, transaction isolation
and retries. I’d keep the shortest sequence that reproduces the
problem as a quick local check.

[Local checks](../../tests/test_intermittent.py) · [Project guide](../../README.md)
