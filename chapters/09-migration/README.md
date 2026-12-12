# 09 · Restarting a migration after an interruption

Two versions of a migration both report zero new inserts on the last
retry. One is still missing two receipts. I wanted to see what would
happen if the job stopped just after it recorded its progress.

The example converts six orders from integer pence to receipts in
exact pounds. There are gaps in the order IDs and two orders have
the same value.

Run the following at the project root with Python 3.11+ and its standard
`sqlite3` module. Everything lives in temporary local databases.

```sh
python -m harness_lab.migration
```

## Move the checkpoint, then interrupt

The [worker](../../harness_lab/migration.py) takes orders in ID order,
two at a time. Batch one contains IDs 2 and 4. Batch two contains 8 and 11.
A deliberate exception stops the worker after updating the checkpoint
to 11 but before inserting the second pair of receipts. The connection
closes. The next worker can see only committed changes.

| What survives? | Two separate commits | One transaction |
| --- | --- | --- |
| Last ID on reopening | 11 | 4 |
| Receipts already durable | 2 | 2 |
| IDs inserted on resume | 20, 21 | 8, 11, 20, 21 |
| New rows on another retry | 0 | 0 |
| Final result | Missing 8 and 11 | Six matching receipts |

Both runs end at ID 21. The broken version can run forever without
repairing the gap. In the safe version the exception rolls back the
checkpoint along with the unfinished batch. A unique order ID prevents
duplicates, and a conflict aborts the whole transaction.

## Checking the receipts <a id="prove-it-independently"></a>

I compared every order ID and amount with an uninterrupted run and
with a list I’d checked independently. The second comparison matters
if the same conversion error affects both runs. Even the right number
of receipts could include an amount against the wrong order.

These commands interrupt the job with two rows left in the last
batch, then at the first row of a new run.

```sh
python -m harness_lab.migration --size 4 --interrupt 2
python -m harness_lab.migration --size 1 --interrupt 1
```

The split commits lose 20 and 21 in the first experiment, then 2 in the
second. The transactional runs should match all six rows both times.

## Other ways the job can stop <a id="adapt-the-test-before-adapting-the-worker"></a>

On another migration I’d start with the source key, the rule for what
makes a target row unique and what a saved checkpoint means. I’d stop
the job before and after each write that could survive a restart, reopen
the database and compare the values for each key, including any extra
rows. I’d keep those checks for subsequent releases.

This example assumes a single writer and a fixed set of orders. It
simulates an exception. I haven’t tested a power failure or changes to
orders the job has already passed. If the job also sent an email, I’d
need a separate way to prevent a second send on retry. Rolling back the
database can’t recall the first one.

[Boundary tests](../../tests/test_migration.py) · [Project guide](../../README.md)
