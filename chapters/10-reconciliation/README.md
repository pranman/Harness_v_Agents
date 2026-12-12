# 10 · Which order went missing?

The checkout recorded three orders worth £22. The settlement export has
three rows worth £22. Would you mark all three orders as settled?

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

B28 appears twice. C39 is absent. A dictionary that keeps only the last
value for each ID loses evidence of the repeated £5. The
[checker](../../harness_lab/reconciliation.py) keeps every amount for
each ID on both sides and compares the groups. It flags duplicates even
when the same duplicate appears in both exports.

**Decide what to do next.** The exercise assumes a single GBP settlement
per order, with no fees, split payments or refunds. A repeated row alone
cannot establish whether money moved twice. Hold the export and request
the original settlement references before proposing a correction.

## Break the weaker checks

```sh
python -m harness_lab.reconciliation --case shifted
python -m harness_lab.reconciliation --case corrected
```

In `shifted`, every ID appears exactly once. A17 is £1 short and B28 is
£1 over. Totals and ID counts agree, yet both amounts need review.
The corrected export reverses the order of rows and passes.

Try adding `("D40", 0)` to the corrected export. Predict the difference
between checking money alone and checking every ID. Run
`python -m unittest discover -s tests -p "test_reconciliation.py"`
to inspect the other counterexamples.

[Return to the project](../../README.md)
