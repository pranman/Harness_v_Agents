# What the extra checks caught on 12 more delivery quotes

**12 December 2026.** On the first attempt, 32 of the 36 model and
ticket pairs produced a working adapter. I got two more after telling
Luna that its answer was invalid. None of those repairs came from a
failed price check.

I was interested in what would happen if a model submitted an adapter
without asking for the extra checks. In this sample every valid adapter
came with a request to run them. All 34 passed. Running the checks
automatically made no difference to which answers I got or kept. There
was little room to improve on the first answers. I still don’t know how
much the checks would help on a harder change.

## The new sample

I used the same 12 tickets for each model. Each ticket changed how a
delivery quote was calculated when someone used a new option. Existing
calls still had to return the old price. All 36 assignments finished.
There were no transport failures or unstarted cases.

| Model | Assigned | First accepted | Optional checks, last | Automatic checks, last | Retained in either policy |
| --- | ---: | ---: | ---: | ---: | ---: |
| Luna | 12 | 8 | 10 | 10 | 10 |
| Terra | 12 | 12 | 12 | 12 | 12 |
| Sol | 12 | 12 | 12 | 12 | 12 |

Four of Luna’s initial replies failed validation. Each got a second
attempt. Two worked and two failed validation again. The runner stores
every invalid answer as null, so two consecutive failures count as a
repeat and end that attempt. I can’t tell whether the underlying
mistakes were identical.

Of the 40 replies, 39 recorded a request for the extra checks. The
remaining reply was invalid. An absent or malformed choice also counts
as no request, so that one reply tells me little about the model’s
preference. For each policy the five examples and the eight extra
checks ran on 34 valid answers. No extra check exposed a failure.
All 34 also passed the five examples and the independent tests of
40 existing calls and 20 calls with the option enabled.

I compared each last answer with a separate choice that kept the
earlier valid plan unless a later one passed a strictly larger set of
checks. That took another 34 local verification suites per policy. No
pair had two valid plans to choose between. There were no lost successes,
blocked regressions or rejected improvements. The paired interval for
automatic minus optional collapses to zero on all ties. Twelve tickets
with one trajectory each per model give little evidence about other work.

## Requests and time

The two policies saw the same prompts throughout, so they shared every
response. Each policy on its own used the figures below. The physical
total counts each request once.

| Model | Calls | Input tokens | Output tokens | Time in requests | Standard estimate, USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Luna | 16 | 6,019 | 4,179 | 34.054 s | 0.0026914 |
| Terra | 12 | 4,451 | 1,742 | 34.535 s | 0.0131610 |
| Sol | 12 | 4,451 | 926 | 21.659 s | 0.0181620 |

The 36 initial requests cost an estimated USD 0.0332581. The four
revisions added USD 0.0007563. The full 40 requests used 14,921 input
and 6,847 output tokens, including 3,596 reasoning tokens, for an
estimated USD 0.0340144 at the [registered rates](../repair_lab/PROTOCOL.md).
Request times include waits and journal writes. Collection took
90.297 seconds including local checks, excluding preparation and grading.

## The interrupted sample

The [earlier run](REPAIR.md) stopped on a timeout. Of 36 assignments,
25 finished, one timed out and ten never started. Both policies went
from 23 to 25 working answers after two validation failures. All 27
replies requested checks. The 25 valid plans passed them. I kept those
results separate and used [a new sample](https://github.com/pranman/Harness_v_Agents/issues/102#issuecomment-7652170071)
with a 120-second socket timeout. I didn’t rerun the missing cases.

The first run’s USD 5.842795750 conservative allowance includes practice
and the full reservation for its unmetered request. The new sample
added USD 0.071474150 to that allowance, bringing the combined bound to
USD 5.914269900. Including earlier work gives USD 9.352991725 against
the overall USD 100 cap. The timed-out call’s actual cost is unknown.

## Offline replay

The [protocol](../repeat_lab/PROTOCOL.md) and [pinned code](https://github.com/pranman/Harness_v_Agents/tree/502924a8a6ccb00e3897e983cbbeb6845867e65d)
precede collection. Both samples are retired. The [new record](../results/repair-repeat.json)
includes the seeds, canonical plans, choices, usage, timings and scores.
From the repository root I used Python 3.12.6 to check the registration,
replay both samples and run the local tests.

```sh
python -m repeat_lab check
python -m repeat_lab verify
python -m unittest discover -s tests -p "test_repair*.py"
```

The SHA-256 digest of the frozen choices before grading is
`6158849550f3b61c941e786eab6e8a37bafa4c646d437f3a99919c310ca5af01`.
The final verification hash is
`75618a6d00c35d14b8c8c3a8d8a8246ecaa0c8a819755f876f455e41e3a815bb`.
