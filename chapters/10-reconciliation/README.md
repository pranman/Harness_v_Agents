# 10 · A missing order in a £22 settlement

The checkout recorded three orders worth £22. The settlement export
also has three rows worth £22. When I matched up the order IDs
I found two entries for B28 and none for C39.

| Checkout | Expected | Export | Settled |
| --- | --- | --- | --- |
| A17 | £12 | A17 | £12 |
| B28 | £5 | B28 | £5 |
| C39 | £5 | B28 | £5 |

Run this fictional check offline from the repository root with Python 3.11
or newer. Amounts are integer pence throughout.

```sh
python -m harness_lab.reconciliation
```

Keeping just the last amount for each ID in a dictionary would have
hidden the duplicate. The [checker](../../harness_lab/reconciliation.py)
keeps every amount for each ID on both sides and compares the groups.
It flags repeated IDs even when both files contain the same duplicate.

I’ve assumed one GBP settlement per order, with no fees, split payments
or refunds. The repeated row tells me to hold the export for review.
I’d need the original settlement references to find out whether money
had moved twice.

## When the IDs agree <a id="break-the-weaker-checks"></a>

```sh
python -m harness_lab.reconciliation --case shifted
python -m harness_lab.reconciliation --case corrected
```

In `shifted`, every ID appears exactly once. A17 is £1 short and B28 is
£1 over. Totals and ID counts agree, yet both amounts need review.
The corrected export reverses the order of rows and passes.

Adding `("D40", 0)` to the corrected export leaves the total unchanged.
The checker still reports an unexpected settlement. The command to run
the other checks is `python -m unittest discover -s tests -p "test_reconciliation.py"`.

[Return to the project](../../README.md)
