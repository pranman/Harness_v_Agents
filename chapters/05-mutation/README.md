# 05 · Two bugs the postage tests missed

Delivery costs £3.99 unless the basket comes to at least £50 after
discounts. I tried changing `>=` to `>`. The tests still passed, even
though a customer spending exactly £50 would now pay for delivery.
They also passed when I left the discount out of the calculation.

Run from the project root with Python 3.11+. A *mutant* is a deliberately
altered copy of the program. This [small experiment](../../harness_lab/mutation.py)
uses two handwritten variants. It never rewrites your checkout.

```sh
python -m harness_lab.mutation
```

## A basket on the boundary <a id="find-a-case-that-tells-the-versions-apart"></a>

The first two baskets cover both branches of the rule. One qualifies
for free delivery and the other doesn’t. Both changes to the rule
survive those tests. I added a basket worth exactly £50 and another
that fell below £50 once I applied the discount.
The amounts are in pence.

| Basket | Discount | Expected postage | Use `>` instead of `>=` | Ignore discount |
| ---: | ---: | ---: | ---: | ---: |
| 2,500 | 0 | 399 | 399 | 399 |
| 6,000 | 100 | 0 | 0 | 0 |
| 5,000 | 0 | 0 | **399** | 0 |
| 5,100 | 200 | 399 | 399 | **0** |

I took the expected postage from the ticket. If I’d used the result
from the original function, any mistake in it would have found its
way into the tests as well.

I can also use the same £51 basket for both tests. The arguments to
`--case` are the basket value, discount and expected postage in pence.

```sh
python -m harness_lab.mutation --case 5100 100 0
python -m harness_lab.mutation --case 5100 101 399
```

With £1 off, the basket comes to exactly £50. That catches the
strict comparison. With £1.01 off, it comes to £49.99. That catches
the version that ignores the discount.

## When a change passes every test <a id="use-the-technique-in-a-review"></a>

I’d change one decision at a time in a disposable copy, run the tests
and restore the original. If the tests still passed, I’d look for a
valid input that gave different results and keep it as a regression
test. Sometimes the two versions agree on every valid input. In that
case I’d record why.

These two tests cover the mistakes I put in the postage calculation.
They don’t tell me how it handles tax or invalid discounts.

[Local checks](../../tests/test_mutation.py) · [Project guide](../../README.md)
