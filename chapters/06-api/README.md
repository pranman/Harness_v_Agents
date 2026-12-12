# 06 · Which existing caller breaks?

Your delivery API returns integer pence. A 2 kg parcel travelling to
zone 3 costs `40 × 2 + 75 × 3 = 305` pence. Add an optional tracking
service without changing the existing quote.

Run both commands from the project root with Python 3.11+. All callers
and implementations are [local functions](../../harness_lab/api.py).

```sh
python -m harness_lab.api --keywords-only
python -m harness_lab.api
```

## Choose between three proposals

First, pretend the website is your only integration test. It calls
`quote(weight=2, zone=3)`. Reordering those two parameters still returns
305. Now include the parcel counter and mobile app.

| Existing call | Optional tracking | Swap parameters | Require tracking |
| --- | --- | --- | --- |
| Counter · `quote(2, 3)` | 305 | **270** | Rejected |
| Website · `quote(weight=2, zone=3)` | 305 | 305 | Rejected |
| Mobile · `quote(2, zone=3)` | 305 | Rejected | Rejected |

The counter still passes two integers. The new function interprets them
as zone 2 and weight 3, silently undercharging by 35p. Mobile binds
`zone` twice. These failures need different checks.

1. **Bind the arguments.** Python's `inspect.signature(...).bind(...)`
   catches missing, repeated and unsupported arguments.
2. **Replay each accepted call.** Compare the result and its type with
   the reference. Distinguish a runtime exception from a rejected call.

The additive version keeps the original order and uses a keyword-only
`tracked=False`. A caller that explicitly enables it pays 405p. Keep
that new behaviour in its own test.

**Try it.** Would `quote(2, 2)` expose the swap? Both interpretations
return 230p. Choose asymmetric values whenever position matters.

## Apply the check before releasing an API

Collect sanitised examples of how real clients supply arguments. Keep
positional, named and mixed calls, default omissions and expected errors.
Replay them against the old and proposed versions using fake external
services. For writes, compare recorded effects too. For HTTP, include
status, response fields, types and error formats. Passing these samples
supports compatibility for the callers you actually covered.

[Local checks](../../tests/test_api.py) · [Project guide](../../README.md)
