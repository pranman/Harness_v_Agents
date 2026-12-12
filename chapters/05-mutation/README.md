# 05 · Would your tests notice a broken rule?

Delivery costs 399p unless the **discounted** basket reaches 5,000p.
The existing suite runs both branches. Is that enough?

Run from the project root with Python 3.11+. A *mutant* is a deliberately
altered copy of the program. This [small experiment](../../harness_lab/mutation.py)
uses two handwritten variants. It never rewrites your checkout.

```sh
python -m harness_lab.mutation
```

## Find a case that tells the versions apart

The initial cases are 2,500p with no discount and 6,000p with a 100p
discount. Both variants survive. That means the tests still pass when
the rule is broken.

| Basket | Discount | Expected postage | Use `>` instead of `>=` | Ignore discount |
| ---: | ---: | ---: | ---: | ---: |
| 2,500 | 0 | 399 | 399 | 399 |
| 6,000 | 100 | 0 | 0 | 0 |
| 5,000 | 0 | 0 | **399** | 0 |
| 5,100 | 200 | 399 | 399 | **0** |

The third case isolates equality. The fourth crosses the threshold only
after applying the discount. Together they catch both changes. Write the
expected value from the ticket before running the reference. Otherwise
a defect in the reference could become your test's expected behaviour.

**Try it.** Supply basket, discount and expected postage in pence.
Predict which variant survives each extra case.

```sh
python -m harness_lab.mutation --case 5100 100 0
python -m harness_lab.mutation --case 5100 101 399
```

The first lands exactly at 5,000p and detects the strict comparison.
One penny more discount exposes the second defect instead.

## Use the technique in a review

Pick a consequential rule. Change one decision at a time in a disposable
copy, rerun its tests, then restore the original. For each surviving
change, find an input that should give a different observable result.
Keep that example as a regression test. If the change cannot alter
behaviour for a valid input, record why it is equivalent.

Catching two seeded defects establishes coverage of those two mistakes.
It tells you little about untested rules such as tax or invalid discounts.

[Local checks](../../tests/test_mutation.py) · [Project guide](../../README.md)
