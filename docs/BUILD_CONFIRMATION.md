# The agent chose the trace every time. Which decisions still needed a model?

[See the recorded totals](../results/chapter-03-confirmation.json) · [Try the offline case](#what-the-agent-could-do-on-its-own) · [Check the arithmetic](#verify-the-public-result)

**12 December 2026 · 60 synthetic builds.** Given a choice of evidence,
the standalone agent chose the same dependency trace on every build.
It made **55 correct decisions in 122 model calls**. A harness that ran
the trace automatically, applied fixed rules and asked the model about
unfamiliar messages made **60 correct decisions in 12 calls**.

Both approaches correctly requested review on all 12 builds with missing
evidence. The difference came on the 48 diagnosable builds. The agent
made four wrong diagnoses and referred one solvable build. The harness
diagnosed all 48. That five-build lead fell short of the primary
reliability target. The harness did clear the separate model-spending test.

## How much did the extra code do?

The fixed rules diagnosed 37 builds and referred 23. Twelve referrals were
necessary. The other 11 were the builds where the harness called the model.
It made 12 calls across those 11 builds, leaving 49 builds with no model
calls at all. This is the useful distinction for a team choosing where
to spend inference. The program already knew the dependency graph. It
needed help interpreting a few diagnostics.

| Approach | Exact decisions | Correct diagnoses | Correct referrals | Extra referrals | Wrong diagnoses | Guesses on gaps | No decision | Model calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A2 · Standalone agent | 55 | 43 | 12 | 1 | 4 | 0 | 0 | 122 |
| B2 · Specialist harness | 60 | 48 | 12 | 0 | 0 | 0 | 0 | 12 |
| D2 · Fixed rules | 49 | 37 | 12 | 11 | 0 | 0 | 0 | 0 |
| B1 · Previous harness | 51 | 42 | 9 | 4 | 2 | 1 | 2 | 65 |

The [adapter](../harness_lab/study/provider.py) expects one text part per
response. Four replies contained multiple text parts. Two A2 requests
hit this condition and the agent recovered both times. Two B1 requests
left no usable decision. On the 58 pairs without a `provider_error`
in either A2 or B2, A2 scored 53 and B2 scored 58. Every request had
token counts. None of the assignments was replaced.

## Two questions, two different results

**Primary · reliability.** B2 got five more builds right and lost none
that A2 got right. The advantage was **8.33 percentage points** with a
paired 95% bootstrap interval from **+1.67 to +15.00 points**. B2 had to
reach 90% exact, make no guesses on incomplete logs and put the entire
interval above +10 points. The [original rule](https://github.com/pranman/Harness_v_Agents/issues/60)
therefore did not establish a reliability advantage of the required size.

**Secondary · estimated model spend per correct diagnosis.** We added
[this question](https://github.com/pranman/Harness_v_Agents/issues/60#issuecomment-7640996502)
after practice and before generating the confirmation sample. Every
request counts towards spend, including retries and requests on builds
referred for review. Only correct automatic diagnoses count in the
denominator. Referrals never increase it.

| Calculation | A2 | B2 |
| --- | ---: | ---: |
| Estimated model USD over all 60 builds | 0.0048655 | 0.0001526 |
| Correct diagnoses | 43 | 48 |
| Estimated model USD per correct diagnosis | 0.00011315 | 0.00000318 |

The reduction was **97.19%**, with a paired 95% interval of **95.70% to
98.56%**. Both approaches reached 90% exact. B2 matched or exceeded
A2’s exact count, guessed no gaps and cleared the required 20% lower
limit. No cache reads or writes affected A2 or B2. There was no
adjustment for testing two questions. The absolute difference across
60 builds was less than half a US cent. A few seconds of engineering
or review could matter more to a team’s budget.

## What the agent could do on its own

Run the offline example with Python 3.11 or later. It uses a scripted
classification for one unfamiliar phrase and never contacts a model.

```sh
python -m harness_lab.confirmation
```

The publish job needs both a package and a documentation site. The
package failed after a field was declared twice. The site failed because
its output would not fit on the drive. Tracing the exact attempts exposes
two root errors on lines 2 and 4. An answer naming just one fails.
If a required record is missing, the answer must be a request for review.

| Controller | How it decides |
| --- | --- |
| A2 · Standalone agent | Sees publish and its direct inputs. Chooses a recommended dependency trace, the full build or every log. It can search again, ask for the trace or submit a diagnosis. Malformed responses get feedback while turns remain. |
| B2 · Specialist harness | Always runs the trace. A gap sends the build to review. For each root it tries D2’s rules. Where no rule matches or several classes match, it asks the model to classify that message. It checks the category, allows one repair per root and assembles all line numbers locally. |
| D2 · Rules alone | Runs the same trace and the same English patterns as B2. It refers the entire build if a message has no clear match. |
| B1 · Previous harness | Uses the [first trial’s](BUILD_LOGS.md) dependency-filtered rows and original optional lookup. It still asks a model for a complete decision on every build. |

The [shared trace](../harness_lab/confirmation/controllers.py) marks roots,
downstream failures, successes and missing attempts. A2 can request this
information directly. Both A2 and B2 use standard OpenAI Responses with
`gpt-6-luna`, reasoning off, at most four 1,024-token calls and a
90-second window for starting those calls. The socket timeout is 30
seconds. The previous harness retains its original two-call maximum.
Each request starts fresh. The controllers pass observations as text and
interpret returned JSON locally. Tools cannot execute arbitrary code.

A2 is a bounded diagnostic agent. It cannot build a program or retain
state across builds. The study tests the value of a fixed sequence of
decisions compared with letting a model choose what to inspect. B2 also
has a local classifier. This design cannot separate the benefits of
ordering, the rules and the narrower model question.

## Why we changed the first prototype

The [first development run](../results/chapter-03-practice-1.json) stopped
on request 29 because the provider returned no usable usage counts.
The ledger kept the full reserve for that request. Several responses
were unusable and A2 never selected the trace. We kept the failed attempt
and changed the interface before continuing.

A2 now chooses its first view in a separate response. Both rule-based
controllers gained patterns for wording encountered in practice.
On the [same ten development builds](../results/chapter-03-practice-2.json),
A2 selected the trace ten times, with nine exact decisions. B1 also got
nine right. B2 and D2 got all ten without inference. These figures
describe development on familiar examples. Both attempts together used
61 calls with a conservative bound of USD 0.296957375. One call lacks
metering, so there is no complete standard-price estimate for development.

## What changed in the confirmation sample

We [committed the source and sample hashes](https://github.com/pranman/Harness_v_Agents/issues/60#issuecomment-7641019709)
before a single confirmation run. A separate agent supplied 64 new
fictional diagnostics, 16 per category. Automated checks found no exact
overlap with earlier dictionaries or practice phrases. The [generator](../harness_lab/confirmation/cases.py)
uses the same structural families as practice with a new random seed.
The developer wrote both the generator and controllers. The answer key
comes from the injected failures and their final positions, independently
of the trace. Candidates cannot read it. No person intervened per ticket.

Each group has twelve builds. Short builds contain a small number of
unrelated errors. Wide builds add ten successful dependencies. Joined
branches share a single failed attempt. Double failures require two
distinct diagnoses. The final group omits an essential record. A job’s
first attempt can fail for a different reason and its third can succeed
after the consumer already took the second attempt. The three controllers
with model access ran in all six orders twice in each group.

We counted exact sets of root lines with the correct category for each,
or an explicit referral on an actual gap. Invalid answers and all
failures stayed in the denominator. The [paired analysis](../harness_lab/confirmation/summary.py)
resamples whole builds within each group 10,000 times with seed 604.
It measures variation within this sample. The run does not establish
stability across model versions, repeated calls or a different mix of logs.

## Verify the public result

```sh
python -m unittest discover -s tests -p test_confirmation_totals.py
python -m unittest discover -s tests -p "test_confirmation*.py"
```

The first command checks [all three aggregates](../results/), including
the [confirmation totals](https://github.com/pranman/Harness_v_Agents/blob/7305d48e72c23f664aa81db826c7b7a9c35fccac/results/chapter-03-confirmation.json).
The [independent check](../tests/test_confirmation_totals.py) uses
these paired counts to reconstruct the entire distribution of the
stratified reliability bootstrap.

| Group | Only A2 correct | Same correctness | Only B2 correct |
| --- | ---: | ---: | ---: |
| Short | 0 | 11 | 1 |
| Wide | 0 | 10 | 2 |
| Joined | 0 | 11 | 1 |
| Double | 0 | 11 | 1 |
| Missing | 0 | 12 | 0 |

The exact 2.5th and 97.5th percentiles are one and nine additional builds
correct out of 60, matching the simulated endpoints. The second command
also tests the controller, spending stops and handling of unavailable
denominators, entirely offline. We regraded all 240 confirmation
decisions locally. Individual records remain private. Public readers
can check the spending ratio and reliability interval, but cannot
reconstruct the individual diagnoses or the interval for spending.

| Approach | Input tokens | Output tokens | Estimated model USD | Provider seconds | Local milliseconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| A2 | 39,560 | 1,819 | 0.004865500 | 117.893 | 36.593 |
| B2 | 806 | 144 | 0.000152600 | 10.363 | 20.872 |
| D2 | 0 | 0 | 0 | 0 | 19.084 |
| B1 | 27,757 | 1,134 | 0.003387475 | 76.225 | 17.382 |

The 199 confirmation requests across 3,718 log lines cost an estimated
USD 0.008405575 at [standard text rates](https://developers.openai.com/api/docs/models/gpt-6-luna).
Per million tokens, ordinary input was USD 0.10, writes 0.125, reads
0.01 and output 0.50. B1 had 1,791 cache writes within its input total.
There were no cache reads. The conservative ledger bound was USD
0.021288850 against the USD 1 confirmation ceiling. One nanodollar in
the file equals one billionth of a US dollar.

Serial execution and journal writes took 204.59 seconds, excluding
grading and setup. The implementation was AI-assisted. Actual billing,
engineering and maintenance costs, computing costs and human review
time are unknown. Neither a speed advantage nor total savings were
established. The sample is retired and any further evaluation requires
new builds and messages.
