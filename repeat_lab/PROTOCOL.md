# A fresh sample of delivery quotes

A timeout interrupted [my first comparison](../docs/REPAIR.md). For
[#102](https://github.com/pranman/Harness_v_Agents/issues/102) I’ll run
one more sample. I want to see how often the models ask for extra checks,
what the checks catch and whether running them automatically changes
which adapters work. I’ll report the samples separately. The first record
stays as published, including the timeout and the cases I didn’t reach.

## What stays the same

The [original protocol](../repair_lab/PROTOCOL.md) applies in full except
for the new sample, the socket timeout and the accounting for prior calls
described below. I’ll reuse the same generator, prompts, interpreter,
feedback, checking order, model settings, prices and scoring code.

- Twelve tickets, three per pricing family, each go to Luna, Terra and
  Sol. The shuffled order uses every model permutation twice. Each policy
  starts six times per model. These are 36 paired assignments.
- Both policies get the five examples and can make up to three proposals,
  each limited to 1,024 output tokens. The optional policy runs eight
  additional public checks on request. The automatic policy always runs
  them on valid plans. Identical prompts within a pair share a response.
  While both policies continue, their feedback is identical. This gives
  at most 108 physical calls, with no retries or replacements.
- The primary outcome compares the last submissions under both policies.
  I’ll report the initial answer, paired gains and losses, requests,
  executed suites, failures first revealed by a probe and repair attempts.
  I’ll also compare the last submission with a separate choice on the
  same trajectory. That choice rechecks each valid plan locally and
  replaces the incumbent only on a strict increase in the set of passing
  checks. It never sends feedback. I’ll count regressions prevented and
  helpful revisions rejected.
- All proposals and decisions are frozen before grading. Acceptance
  requires all five originals, 40 new calls preserving existing behaviour
  and 20 new calls exercising the feature. I’ll keep all assignments in
  the denominator and identify failures and unstarted cases separately.

## What changes

The offline `prepare` command draws independent 48-bit public and 64-bit
scoring seeds. It rejects overlap with the original tickets or practice
and checks the original source digest against the first published result.
I’ll register the public seed, ordered task and model digest, held-out
call digest and both source digests before collection. The second source
digest covers this protocol and the Python files in this folder.
The scoring seed is disclosed only with the retired record.

The same HTTPS client has a 120-second socket timeout for these calls.
The wrapper injects the connection into a private copy of the meter
module. The credential reader, TLS defaults, host and path are unchanged.
I won’t repeat the practice calls. The original conservative bound of
USD 5.842795750 includes all three practice requests and the full
USD 5.791896 reservation for the timeout. It leaves USD 9.157204250
under the joint USD 15 ceiling. Earlier work used USD 3.438721825 of
the USD 100 overall allowance.

The ledger reserves each request before sending. A missing usage report
keeps the full reservation. The first unknown charge, provider error,
settings mismatch or insufficient allowance stops new requests. If that
happens I’ll report the partial study. No restarts, backfills or further
samples. The separate journal in `.study-local/repair-repeat` opens once.
Only `live --allow-paid --budget-usd 15` can send requests. The public
record also blocks further collection.

## Replay

`python -m repeat_lab check` checks the registration. After recording
the freeze hash, `python -m repeat_lab grade` replays the decisions before
scoring. I’ll publish only canonical expressions, decisions, timings,
usage, metadata and scores. The physical totals cover the new requests
once. Each policy’s standalone totals include shared calls in full.
The joint bound adds the original record once. Request times include
controller waits and journal writes. Collection time also includes local
checks and excludes preparation, practice and grading.

After publication `python -m repeat_lab verify` replays both studies
offline. The default command does the same. The original commands and
files remain available for independent replay.
