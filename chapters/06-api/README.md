# 06 · The 35p difference between two delivery quotes

I wanted to add optional tracking to a delivery quote without changing
what existing customers paid. The quote is in pence. A 2 kg parcel
going to zone 3 costs `40 × 2 + 75 × 3 = 305` pence.

Run both commands from the project root with Python 3.11+. All callers
and implementations are [local functions](../../harness_lab/api.py).

```sh
python -m harness_lab.api --keywords-only
python -m harness_lab.api
```

## How the three callers pass their arguments <a id="choose-between-three-proposals"></a>

The first command checks the website’s call, `quote(weight=2, zone=3)`.
I could swap the two parameters in the function definition and still
get 305. The second command includes calls from the parcel counter and
the mobile app.

| Existing call | Optional tracking | Swap parameters | Require tracking |
| --- | --- | --- | --- |
| Counter · `quote(2, 3)` | 305 | **270** | Rejected |
| Website · `quote(weight=2, zone=3)` | 305 | 305 | Rejected |
| Mobile · `quote(2, zone=3)` | 305 | Rejected | Rejected |

The counter still passes two integers. The new function interprets them
as zone 2 and weight 3, undercharging by 35p. The mobile app supplies
`zone` twice.

Python’s `inspect.signature(...).bind(...)` catches missing, repeated
and unsupported arguments. The counter’s call still binds, so I also
need to replay each accepted call and compare its result and type
with the original. A function that raises an exception after accepting
the arguments is a separate failure.

The version with optional tracking keeps the original order and adds
a keyword-only `tracked=False`. Turning it on changes the quote to
405p, which I’d check separately.

For another example, `quote(2, 2)` returns 230p whichever way round
the parameters go. It took a different weight and zone to show up
the problem at the counter.

## <a id="repair"></a>Five passing tests and a 35p shortfall

I tried a second version of the ticket. This time the zone defaults
to 1. Tracking adds £1 below 10 kg and £2 from 10 kg upwards.

I started with five examples of the old prices. Three passed both
arguments by name. The other two were `quote(1, 1)` and `quote(4, 4)`.
All five passed when I swapped the arguments. I could have added
another hundred examples like those and still missed the problem.

So I tried a check on the test itself. I ran `quote(2, 3)` against a
version I knew worked and got 305p. With the arguments swapped I got
270p. That gave me a test I could use when I asked for a repair. It’s
the same idea as [changing the postage rule](../05-mutation/README.md)
to find out which tests catch it.

Here are three changes I tried in the [practice example](../../tools/guide/replicate.md#repair).
The harness runs eight extra checks. Each one has to pass on the
working version and fail on a version with a deliberate mistake.

| Proposed change | Original five | Extra eight | First failure |
| --- | ---: | ---: | --- |
| Swap weight and zone | 5 | 2 | The counter charges 270p |
| Restore the order but charge £2 only above 10 kg | 5 | 7 | Tracking at 10 kg is £1 too cheap |
| Include 10 kg but change the default zone to 2 | 5 | 6 | `quote(6)` costs 390p instead of 315p |

I’d keep the second version while I worked on the weight limit.
The third fixed that limit but broke a call that already worked.
I can check that by keeping a list of which calls passed and running
the whole list again after every change.

With the original order, zone 1 as the default and the £2 charge
starting at 10 kg, all 13 checks pass. I’d still want to try some
fresh calls. In the [offline tests](../../tests/test_repair_compat.py)
I included a version that passes all 13 but quotes zero above 12 kg.
That’s one reason I kept a separate set of calls out of the repair
process.

## Replaying calls from other clients <a id="apply-the-check-before-releasing-an-api"></a>

I’d take sanitised examples of calls from real clients, including
positional, named and mixed arguments, omitted defaults and expected
errors. I’d replay the calls against both versions using fake external
services and compare any writes they recorded too. For HTTP I’d also
check the status, response fields, types and error formats. That would
still leave open what happened to callers I hadn’t included.

[Local checks](../../tests/test_api.py) · [Guide](../../README.md)
