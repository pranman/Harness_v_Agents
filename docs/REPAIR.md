# Checking a delivery quote after an API change

**12 December 2026 · Incomplete run.** I set aside 12 fictional changes
to a delivery quote for three models. I wanted to see whether I’d
get more working adapters if I ran extra checks automatically or let
the model decide when to ask for them.

Every reply asked for the checks. Two proposals from Luna failed
validation before I could run them. Both worked on the second attempt.
All 25 valid adapters passed the extra checks and the independent tests.
I didn’t see a case where an extra check prompted a repair or keeping
an earlier plan changed the final result.

The [registration](https://github.com/pranman/Harness_v_Agents/issues/100#issuecomment-7652019013)
fixed the stopping rule. On evaluation request 28, a Sol call timed out
after about 45 seconds. I recorded that attempt and stopped. Of the
36 planned model and ticket pairs, 25 finished, one timed out and ten
never started. The missing cases leave the comparison inconclusive.

| Model | Assigned | First accepted | Optional checks, last | Automatic checks, last | Retained in either policy | Timed out | Never started |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna | 12 | 7 | 9 | 9 | 9 | 0 | 3 |
| Terra | 12 | 8 | 8 | 8 | 8 | 0 | 4 |
| Sol | 12 | 8 | 8 | 8 | 8 | 1 | 3 |

## What I checked

The five original calls still had to return the right price in integer
pence. I added eight public checks for mistakes like swapping the order
of the two parameters. A failed proposal could get the first mismatch
and up to two more attempts in total. Neither policy saw the independent
tests. For a separate comparison I reran the public checks and kept the
earlier valid plan unless a later proposal passed every check it had
passed and at least one more.

I fixed all the selections before grading. To count as accepted, a plan
had to pass the five originals and 40 fresh calls preserving the old
behaviour, plus 20 fresh calls using the new option. The preservation,
feature and complete acceptance counts coincided. The extra two successes
came from replacing invalid plans. No working answer was lost. The
[paired intervals](../results/repair.json) reduce to zero because there
were no observed disagreements to resample. I can’t infer how often
the two policies would disagree on another sample.

## Calls and charges

Both policies saw identical prompts throughout this run. I reused the
same answers, so the figures below count the physical calls once. Each
policy would be attributed the same calls on its own.

| Model | Calls | Known input tokens | Known output tokens | Time in requests | Known standard estimate, USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Luna | 11 | 4,136 | 2,881 | 24.060 s | 0.0018541 |
| Terra | 8 | 2,992 | 941 | 22.333 s | 0.0076970 |
| Sol | 9 | 2,992 | 611 | 61.333 s | 0.0120940 plus one unknown |

Collection took 107.757 seconds, including the timeout and local checks.
Request timings include the controller’s waits and journal writes.
Preparation, practice and grading are excluded. The [protocol](../repair_lab/PROTOCOL.md)
gives the model IDs, prices, resource limits and analysis.

The 27 metered evaluation requests came to an estimated USD 0.0216451.
The three unscored practice requests added USD 0.0021871. The timed-out
call had no usage figures. I kept its entire USD 5.791896 reservation.
The conservative bound for this run, including practice, was USD
5.842795750. There’s no complete bill or estimate of total engineering
cost here.

## Offline verification

The [published record](../results/repair.json) includes the valid plans
in the bounded expression language, the request decisions, per-call
usage, selected candidates and both seeds. Invalid plans are null.
This sample is retired. From the repository root with Python 3.12.6,
the following commands reproduce the sample and regrade the plans.

```sh
python -m repair_lab check
python -m repair_lab verify
python -m unittest discover -s tests -p "test_repair*.py"
```

The final verification hash is
`d9c36ba61be73db1798a83da2d2507d42ec04df7d80e0634bc11f083101e0ba0`.
The code is pinned at [ef270ff](https://github.com/pranman/Harness_v_Agents/tree/ef270ffb1104ad01e55a3e1e663a9949274b12ad).
The offline checks make no provider requests.
