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

## Replaying calls from other clients <a id="apply-the-check-before-releasing-an-api"></a>

I’d take sanitised examples of calls from real clients, including
positional, named and mixed arguments, omitted defaults and expected
errors. I’d replay the calls against both versions using fake external
services and compare any writes they recorded too. For HTTP I’d also
check the status, response fields, types and error formats. That would
still leave open what happened to callers I hadn’t included.

[Local checks](../../tests/test_api.py) · [Project guide](../../README.md)
