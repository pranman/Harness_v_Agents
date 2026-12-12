# The error was real. It belonged to a different branch.

[Try the eight-line log](#why-line-7-is-too-late) · [Inspect the totals](../results/chapter-03-live.json) · [Read the trial rules](https://github.com/pranman/Harness_v_Agents/issues/52)

**Live study · 12 December 2026.** A build can fail in several places
at once. The person fixing a failed publish job needs to know which
failure blocked that job. In 18 wrong diagnoses, a model reading a
filtered list of errors cited a genuine error in the right build that
lay outside publish’s dependency graph.

We changed which rows reached the same model first. A short piece of
code followed publish’s inputs, stopping at each successful job. With
that starting view the model made the right decision on **32 of 48**
synthetic builds, up from **8 of 48**. The strongest observed score
came from keeping the graph traversal and replacing the model with
fixed English patterns. That script got **37 of 48** right. It also
sent 11 solvable builds back to a person.

## Where each approach lost builds

Each approach saw the same 48 logs. Thirty-six contained enough
evidence for a diagnosis. Twelve required a referral for missing records.
Both kinds of correct decision count towards the exact score.

| Approach | Exact | Diagnosed | Correct review | Wrong diagnosis | Guessed across a gap | Avoidable review | No usable decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Filter by build | 8 | 2 | 6 | 18 | 1 | 7 | 14 |
| B · Trace inputs | 32 | 23 | 9 | 3 | 0 | 9 | 4 |
| D · Trace and apply fixed rules | 37 | 25 | 12 | 0 | 0 | 11 | 0 |

The exact column adds the next two columns. The six outcome columns
after it sum to 48. A requested 13 reviews, B requested 18 and D
requested 23. A low review count can hide a missed referral.

| Exact decisions out of 12 | Short log | Busy log | Two blockers | Missing evidence |
| --- | ---: | ---: | ---: | ---: |
| A | 1 | 1 | 0 | 6 |
| B | 8 | 8 | 7 | 9 |
| D | 10 | 9 | 6 | 12 |

On 27 builds B was right and A was wrong. On three the reverse happened.
That puts B **50 percentage points ahead**. The paired 95% bootstrap
interval ran from +33.3 to +66.7 points, clearing the predeclared
10-point reliability threshold. We resampled whole build pairs within
each group 10,000 times with seed 303. The interval describes variation
within this workload. Repeating the model calls or changing the mix of
builds could give different results. The protocol compared A with B.
D’s lead is descriptive.

### Could failed requests explain the difference?

The [adapter](../harness_lab/study/provider.py) recorded token usage but
no usable single text response on nine A requests and three B requests.
It labels these `provider_error`. The underlying reason is unknown.
Every affected build remained in the score.

As a **post hoc check**, we looked at the 36 pairs where both approaches
avoided that status. A got 5 right and B got 23 right. The other unusable
decisions were empty cause lists, five for A and one for B. In all 18 of
A’s wrong diagnoses, at least one cited error was outside the dependency
graph. In B’s three wrong diagnoses, it found only part of the required
set of lines. These counts come from the private decisions. They help
explain the score but cannot establish why the model chose a line.

## Why line 7 is too late

Run the [eight-line exercise](../chapters/03-build-logs/README.md) from
the repository root with Python 3.11 or later. It works offline.

```sh
python -m harness_lab.triage
```

Look up the exact attempt IDs on lines 8 and 6. Publish took its archive
from `package@1`. That job consumed `schema@1` and `cache@2`. The cache
had recovered. Schema failed because the same field appeared twice.
Its successful retry on line 7 had no effect on a package already built.

| View | What reaches the model in this exercise |
| --- | --- |
| A · Filter the build | All errors in build 42, lines 1, 4, 5, 6 and 8, plus the IDs of the two successful attempts |
| B · Trace the dependencies | Lines 3, 4, 6 and 8, including the successful cache retry |
| D · Fixed rules | No model. Traverse the same graph as B, then classify with English search patterns. |

The local [grader](../harness_lab/triage/exercise.py) rejects “line 6,
missing”. That was a symptom. Remove line 4 and the correct answer changes
to a referral. A successful retry on a different attempt does not fill
the gap. To try a second counterexample, replace `duplicate field order_id`
with `field order_id occurs more than once` in a copy. The meaning survives,
but the fixed patterns no longer recognise it.

## What changed between A and B

Only the [initial selection of records](../harness_lab/triage/views.py)
changed. Both received the same instructions, original line numbers, build
ID and exact attempt references. Both could ask once for matching text,
the whole build or the entire unfiltered log. Each could then give a final
answer. Neither could run arbitrary code or carry state to another build.
This isolates one part of a harness. It cannot tell us how an unrestricted
coding agent would compare after writing its own graph tool.

The [generator](../harness_lab/triage/workload.py) injected a labelled
failure before interleaving other events. It recorded the line numbers
of those injections independently of either solver. The same author
implemented the controller and the generator. A separate agent supplied
32 fictional diagnostic phrases without seeing the candidate logic.
The vocabulary and random seed were withheld from the candidates. The
[sample and code commitment](https://github.com/pranman/Harness_v_Agents/issues/52#issuecomment-7640698504)
preceded the first live assignment. No grading feedback went to a solver.

Each build contained two other interleaved builds, a failed job that
recovered, and two to four downstream jobs per branch. Short builds added
3–8 unrelated jobs in the target build. The other groups added 36–72.
The two-blocker group required both original lines and both classifications.
Truncated cases omitted a required record. A later successful retry was
still present. Every group had six A-first and six B-first assignments.

A correct diagnosis needed exactly the injected line numbers and a
classification for each one. The four possibilities were invalid code
or schema, missing input, exhausted capacity and timeout. A correct
referral required an explicit request for review on an incomplete log.
An extra cause, a guess, a malformed response or an avoidable referral
lost the whole build. No human completed a review.

## What the requests cost

Both model approaches used standard OpenAI Responses with
`gpt-6-luna`, reasoning off and a 1,024-token output limit per request.
The [runner](../harness_lab/triage/trial.py) made 106 requests across
3,195 log lines. A made eight additional lookups and B made two. No
assignment was replaced or retried.

| Approach | Input tokens | Output tokens | Cache writes | Estimated model USD | Waiting for provider | Local work |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 59,510 | 1,214 | 41,978 | 0.007607450 | 47.858 s | 6.255 ms |
| B | 16,899 | 807 | 1,585 | 0.002133025 | 39.988 s | 6.232 ms |
| D | 0 | 0 | 0 | 0 | 0 s | 5.421 ms |

B used 71.6% fewer input tokens. At [standard text rates](https://developers.openai.com/api/docs/models/gpt-6-luna)
the estimated total was USD 0.009740475, including failures and searches.
We priced ordinary input at USD 0.10 per million tokens, cache writes at
0.125, reads at 0.01 and output at 0.50. Input totals include cache writes.
There were no cache reads. Pricing all inputs as ordinary instead gives
USD 0.006558 for A and USD 0.0020934 for B. The conservative ledger
charged USD 0.022679800 against a USD 1 ceiling. Provider billing was
not independently checked.

**The cost comparison did not clear the quality bar.** Dividing all
charges by correct diagnoses gives about USD 0.003804 for A and
USD 0.000093 for B. A had only two such diagnoses. Some paired
resamples had none, leaving the cost interval undefined. The rule
required both approaches to score at least 90% exact, neither to guess
on missing evidence, B to match or beat A’s exact count and the lower
confidence limit on savings to exceed 20%. Only the third condition held.

Serial execution of all 144 assignments took 87.87 seconds including
local work and recording decisions. That excludes setup, grading,
building and maintaining the harness, and human review or repair.
The implementation was AI-assisted. Engineering time, labour and
compute costs are unknown. A team deciding whether to build this
should cost its own review queue and maintenance alongside inference.
This trial establishes neither a total cost saving nor a speed advantage.

## Check the arithmetic offline

```sh
python -m unittest discover -s tests -p test_triage_totals.py
python -m unittest discover -s tests -p "test_triage*.py"
```

The first command checks the [published aggregate](https://github.com/pranman/Harness_v_Agents/blob/88f7d760ca8ef70b9d5d7d85c039e8bae75c32ff/results/chapter-03-live.json),
including its digest, denominators, token charges and decision rule.
The second also exercises the [frozen controller](https://github.com/pranman/Harness_v_Agents/tree/0f930e3ff7129a3d30e83f0fcb373eb0c935a0a2/harness_lab/triage)
with a simulated provider and public development phrases. Both are
offline. One `standard_nanos` unit is one billionth of a US dollar.

We regraded all 144 live decisions offline. Individual prompts,
answers and the withheld sample remain private. The public totals cannot
reproduce the individual grades, paired intervals or post hoc counts.
Treat the sample as retired. A new evaluation needs new builds and
diagnostics. The [payment pilot](STUDY.md) remains a separate experiment
with different rules and a different outcome.

## Can we check the accuracy interval without the logs?

Yes. The limit above applies to replaying the original 10,000 random
draws. For this trial we can [count every possible resample](../tools/check_build_interval.py)
using only the published totals. Run this from the repository root.

```sh
python tools/check_build_interval.py
```

A got eight decisions right, three of them alone. That leaves **five
builds both got right**. The four numbers on each output line show one
way to split those five across short, busy, two-blocker and missing
evidence builds. Only four splits fit all the published counts.

Take the short logs. A got one right and B got eight. If both got the
same one right, drawing a build at random gives seven chances in 12
of adding one to B’s lead and five chances of a tie. If they never
agreed on a correct answer, there are eight chances of adding one,
one of subtracting one and three ties.

For 12 draws with replacement from each group, the check counts the
ways to reach each possible lead after each draw. For all four
splits the 2.5th and 97.5th percentiles are 16 and 32 builds out of 48,
or **+33.3 to +66.7 percentage points**. This independently checks the
reported endpoints. It cannot tell us whether each decision was graded
correctly or how much each build cost.
