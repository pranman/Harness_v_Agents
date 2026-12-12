# 07 · Two buyers, one item, two confirmations

The last unit sold twice. The stock counter still says zero. You rerun
checkout and everything passes. How can you reproduce the bug without
depending on the machine's timing?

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

Check **both** remaining stock and the number of successful reservations.
The fixed update tests availability and decrements it together.

```sql
UPDATE stock SET remaining = remaining - 1 WHERE remaining > 0
```

Only a caller that changed one row gets a confirmation.

## Turn the failure into a regression test

**Try it.** Predict who wins with `ABAB`. A writes first. The conditional
update must decline B. Without a schedule argument the command tries all
six valid orders. Four expose the stale read. Those four cases say nothing
about their frequency on a real server. Repeated random runs can favour
serial schedules and never exercise the overlap.

For your own incident, capture request IDs, the sequence of reads and
writes and a sanitised starting state. Make the test pause each actor
at the relevant boundary and release them in the recorded order. Check
the external promises as well as the stored state.

This model controls statement order on one connection. Real deployments
also need separate tests for concurrent connections, transaction isolation
and retries. Keep the smallest reproducible schedule as a fast local check.

[Local checks](../../tests/test_intermittent.py) · [Project guide](../../README.md)
