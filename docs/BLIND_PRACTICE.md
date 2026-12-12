# The failed Terra practice request

This is a deviation from the [registered practice rule](../blind_lab/PROTOCOL.md)
for [#111](https://github.com/pranman/Harness_v_Agents/issues/111).
We decided on it after the unscored practice and before any scored request.
The original check still fails. It requires a valid action from each model
and at least one turn that exercises both guest targets.

On the separate help-hint problem, Luna ran the original and patched versions
on different turns. Sol ran both in one turn. Terra's only request ended in
`provider_error` after 71.08 seconds, without a response action or usage.
The journal shows no controller stop, HTTP rejection or settings mismatch.
It does not establish the cause of the failure or whether the request was
billed. Across ten practice requests, the conservative bound is
USD 2.999605125, including the full USD 2.938188 Terra reservation.
We keep those requests in the record and count that entire bound toward
the USD 45 cap. We do not retry or replace the missing response.

The [exception](../tools/blind_practice.py) accepts only this registration
and this exact practice record, using canonical JSON SHA-256 digests.

| Record | SHA-256 |
| --- | --- |
| [Registration](../blind_lab/registration.json) | `030306045dd70b967e687bbc8e6c5f8562b7af54767eb1bb1a862617c3c01954` |
| Practice | `9cc501a3b5d7e85c6c95961d7407376016579ce58bd977d97c8aabc8e3767a1a` |

The runner replays the original decisions and requires the specific format
rejection. Before collection it also checks both private journals, rebuilds
the prompts and guest observations, and passes a synthetic Terra response
through the registered decoder and harness. The fixture must produce an
assertion failure and a passing guard, lock the suite and pass on the
edited version. It checks the local software. We still have no evidence
from practice that a live Terra response would parse. The fixture never
enters the study data or model prompts.

All scored assignments, limits, stopping rules, selection and independent
grading remain as registered. The wrapper uses the original exclusive
journals and blocks repeat collection.

## Replaying this specific study

After publication, use `python -m tools.blind_practice verify` from the
repository root to check the archive with the Python standard library.
For a full replay, prepare the [pinned guest and historical trees](../blind_lab/PROTOCOL.md#reproduction)
and run `python -m tools.blind_practice rerun`. Both commands are offline.

The original operator runs `python -m tools.blind_practice preflight`
offline against the private practice journals before starting
`python -m tools.blind_practice live --allow-paid --budget-usd 45` once.
After freezing all decisions, `python -m tools.blind_practice grade` runs
the independent checks locally. Fresh studies follow the original protocol
with their own registration and practice. This exception cannot authorize
a different practice record.
