# 09 · Can you stop halfway and safely resume?

Move six orders from integer pence to receipts in exact pounds. Order IDs
have gaps and two orders have the same amount. A progress row stores the
last processed ID. If a job reports “0 new inserts” on retry, is it done?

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

## Prove it independently

Compare every ordered pair of ID and amount to an uninterrupted run
**and** a tiny hand-checked list. The first comparison tests recovery.
The second catches a conversion error shared by both paths. Counts
alone could miss a receipt attached to the wrong order.

**Try it.** Predict which IDs disappear if the last batch has only
two rows. Then interrupt at the very first row.

```sh
python -m harness_lab.migration --size 4 --interrupt 2
python -m harness_lab.migration --size 1 --interrupt 1
```

The split commits lose 20 and 21 in the first experiment, then 2 in the
second. The transactional runs should match all six rows both times.

## Adapt the test before adapting the worker

Write down your source key, the target uniqueness rule, and what a
checkpoint promises. Force a failure before and after each durable
write. Reopen the store and reconcile by key, including transformed
values and unexpected extra rows. Keep those checks as a release gate.

This lesson assumes a single writer and frozen input. It simulates an
exception, without testing power failure. A live source needs an
explicit strategy for edits behind the cursor. A remote side effect
such as sending an email needs its own replay protection because this
database transaction cannot roll it back.

[Boundary tests](../../tests/test_migration.py) · [Project guide](../../README.md)
