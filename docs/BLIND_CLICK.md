# How well did the models test and fix Click from a bug report?

The harness produced more clean reproductions, **17 of 24** against the
agent’s **15**, and more submissions that got both the tests and the fix
right, **7 against 5**. The agent delivered more patches that passed every
independent check, **10 against 8**. Five of the six provider errors hit
the harness. In the 18 pairs without those interruptions, **each approach
delivered eight working patches**.

Test quality depended on what we measured. The agent’s tests rejected the
upstream fix more often. Its clean suites also caught more deliberately
introduced regressions. Across the two approaches, **15 of the 33
patches that passed their own tests failed independent checks**.

| Registered outcome | Agent | Harness | Both | Agent only | Harness only | Neither |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clean reproduction | 15/24 | 17/24 | 13 | 2 | 4 | 5 |
| Working patch | 10/24 | 8/24 | 7 | 3 | 1 | 13 |
| Joint success | 5/24 | 7/24 | 4 | 1 | 3 | 16 |
| Caught partial repair | 5/24 | 5/24 | 3 | 2 | 2 | 17 |
| Caught regression | 4/24 | 1/24 | 0 | 4 | 1 | 19 |

Each pair is one model on one bug. All 24 pairs count, including interrupted
conversations. We sampled each workflow once per model and bug. These eight
related problems come from one public library and might have appeared in
training. They offer limited evidence for choosing a workflow elsewhere.

## Starting from the bug report

In the [previous Click study](PUBLIC_CLICK.md), the agent took all three
offered check groups on all 37 turns. Both approaches also started with
the same first patch and hundreds of selected source lines. The agent
solved 22 of 24 and the harness 21.

Here each model started afresh for each workflow. It saw a
[short account of the failure](../blind_lab/reports.py), the root listing
of the corresponding historical checkout and the tool instructions. It
could search the whole tree, including upstream tests, read numbered lines,
write tests and patch production code. Only its own tests could produce
execution feedback. The full upstream pytest suite was unavailable.
Each conversation had up to ten turns. The evaluator stayed out of view
until all 48 selections were frozen.

The agent chose its checks, order and final drafts. The harness asked for
an assertion that failed on the original and a guard that passed. It ran
tests automatically. With both observations and a patch it locked the
suite and kept an earlier patch unless a revision passed every previously
passing test and at least one more. A solver could submit tests and a patch together. Without a
lock the latest drafts still counted. These are two bundles of choices.
We changed several conditions between studies, including the available
feedback, starting context, independence of first attempts and turn limit.
The earlier scores give context only.

A **clean reproduction** needs at least one test that fails by assertion
on the parent and passes upstream. All tests must pass on the upstream
fix, with matching test names and no errors or invalid results on the
parent. A **working patch** passes every independent check for that task,
in a separate guest without the model’s tests. Across the eight tasks there are
[143 checks](../public_lab/CASES.md), including neighbouring cases that
the report may leave implicit. **Joint success** also requires the tests
to pass on the submitted patch. Passing these checks gives no guarantee
about the rest of Click.

## What did the tests distinguish?

The agent wrote more tests. Of 83 named functions, 49 reproduced a failure
by assertion and passed on the upstream fix. In the harness, 25 of 51 did
so. A single function can exercise many inputs. A suite with several useful
tests can also reject a working upstream fix.

| Observation | Agent | Harness |
| --- | ---: | ---: |
| Suites containing at least one reproducer | 22 | 19 |
| Suites containing a guard passing on both versions | 14 | 18 |
| Suites with an assertion failure upstream | 6 | 2 |
| Suites with an uncaught error on the original or upstream fix | 1 | 0 |
| Invalid suite records, including missing tests | 2 | 5 |
| Named functions reproducing a defect | 49 | 25 |
| Named functions passing on both versions | 26 | 24 |
| Named functions failing an assertion upstream | 6 | 2 |
| Named functions with an uncaught error | 2 | 0 |

Suite rows can overlap. Six invalid records across the workflows represent
missing suites. The other was Luna’s harness on variadic arguments, which
submitted a test module with an unterminated string. A passing guard can be
weak. We also ran submitted suites against two
[deliberately flawed versions](../blind_lab/VARIANTS.md) per task.
One fixes the reported example but misses a related case. The other
corrects the defects but breaks previously working behaviour. To count a
catch we required a clean suite and an assertion failure. These sixteen examples sample specific
mistakes.

**Sol on variadic arguments.** Both workflows delivered working patches
and clean suites. The harness checked default and explicit filenames and
the empty case without a default. The agent also verified that a default
factory ran only when needed and that omitting a required argument produced
a usage error. The agent caught both flawed versions. The harness missed
both. All four agent-only regression catches came from Sol, on variadic
arguments, activation, switches and maps.

**Luna on maps.** Both suites reproduced the problem with a two-value
setting. The harness added a guard for a single-value option containing
spaces. That caught the regression. Its patch used the parameter type’s
splitter and passed 19/19 independent checks. The agent’s whitespace split
passed its own four tests but only 14/19 independent checks. It missed,
among others, a custom separator for `left:right`. Neither suite caught
the deliberately partial repair.

## What a passing self-test missed

Nineteen agent patches and fourteen harness patches passed the tests their
authors supplied. Each changed source and had a nonempty suite. Of these,
**nine agent patches and six harness patches** failed independent checks.
The table shows those 33 patches and their independent scores. “All”
means it passed every check for that task. A dash marks missing work or a
failure on the workflow’s own suite.

| Task | Luna agent | Luna harness | Terra agent | Terra harness | Sol agent | Sol harness |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Switches | — | — | — | 11/18 | 14/18 | 13/18 |
| Maps | 14/19 | All | All | All | All | All |
| Cleanup | 10/16 | — | All | All | All | All |
| Variadic | — | — | All | — | All | All |
| Source | All | — | All | — | All | All |
| Wrapping | — | — | 14/19 | 18/19 | 18/19 | 14/19 |
| Activation | — | — | 12/22 | 12/22 | 12/22 | 12/22 |
| Callbacks | 4/14 | — | 4/14 | — | All | All |

**Activation.** All four Terra and Sol submissions passed their own tests.
All four made the same change to the condition that activates a flag. It
fixed the reported boolean case but still mishandled flags selecting text
values, including a false environment setting for a flag with a default.
Each missed ten of 22 independent checks.

**Cleanup.** Both Terra and Sol workflows passed 16/16. Both agents added
an assertion about restoring the current context when cleanup itself
raises. Both patches used a `finally` block to pop the context. The upstream
fix addressed the reported problem of passing a command’s exception to a
resource, but it failed the extra assertions. Each harness suite accepted
the upstream fix. These two cases account for the harness’s net lead in
joint success. A test that fails upstream may raise a valid further issue.

All 18 fully passing patches also passed their own suites. Five of ten
agent repairs and one of eight harness repairs lost joint credit solely
because their suites rejected the upstream fix. Terra’s agent expected
a string default for a variadic argument to fail at declaration. Upstream
rejected it on invocation. Terra’s agent also expected `PROMPT` as the
source on every conversion during a prompt. Upstream returned `None` on
the first one. Both Terra workflows expected a single string to supply
two pairs, `"a 1 b 2"` for the agent and `"1 2 3 4"` for the harness.
The grade measures agreement with this reference. Other contracts can
be reasonable.

The four shared joint successes were Sol on callbacks, maps, variadic
arguments and source. Luna’s agent alone succeeded on source. The harness
alone succeeded on Luna’s maps and on Terra’s and Sol’s cleanup.

### What the harness locked

The harness locked 17 test suites, including two Terra suites that later
failed upstream. One expected an arbitrary string to activate a text flag.
The other expected a string to supply several pairs of values. On that
maps task the harness retained a revision on turn nine that passed all
four tests, up from three. This was the only strict
improvement in the set of passing tests after a lock. No later valid action
tried to replace a locked suite.

Only one locked branch ended with a different retained patch from the
latest draft. On Luna’s switches problem the turn-seven edit reproduced
the original code byte for byte. The turn-nine alternative failed the
same reproducer and passed the same guard. The tie kept the unchanged
code, scoring 8/18. The registered result grades only the retained patch.
It cannot tell us whether that choice helped. The comparison also cannot
separate the effect of locking from the prompts, execution schedule or
independent sampling.

## Where collection failed

All 48 conversations started. Eight ended on a failed request. Six provider
errors came with no usage and no reliable cause. The harness had five of
them. The other two failed requests were metered incomplete replies from Luna’s
agent, each at the 6,144-token limit. Nothing was retried. Earlier drafts
still counted, and a missing artifact earned zero for that outcome.

| Model and workflow | Problem | Final request | Work available to grade |
| --- | --- | --- | --- |
| Luna harness | Cleanup | Provider error on turn 8 | Test suite and patch retained from turn 2 |
| Luna harness | Callbacks | Provider error on turn 1 | Neither |
| Terra agent | Switches | Provider error on turn 2 | Neither |
| Terra harness | Variadic, source, callbacks | Provider error on turn 2 in each | Neither in all three |
| Luna agent | Wrapping | Incomplete on turn 3 | Neither |
| Luna agent | Activation | Incomplete on turn 6 | Tests only |

Another 31 returned replies contained no valid action. They consumed a turn
without replacing the draft, 15 for the agent and 16 for the harness.
Luna’s harness used all ten turns on source and wrapping without producing
patches. The agent left 22 suites and 21 patches for grading, the harness
20 suites and 18 patches. These counts include invalid work and the
unchanged switches edit.

### Descriptive check without provider interruptions

After collection we excluded a pair if **either** workflow had a provider
error. That removed the six pairs listed above with such errors, leaving
six Luna, four Terra and all eight Sol pairs. We kept malformed actions,
incomplete model replies and missing work in the remaining pairs.
This is an additional comparison. It changes the mix of cases and cannot
recover the outcomes that would have occurred without failures.

| Outcome | Agent | Harness | Agent only | Harness only |
| --- | ---: | ---: | ---: | ---: |
| Clean reproduction | 12/18 | 15/18 | 0 | 3 |
| Working patch | 8/18 | 8/18 | 1 | 1 |
| Joint success | 5/18 | 7/18 | 1 | 3 |
| Caught partial repair | 3/18 | 4/18 | 1 | 2 |
| Caught regression | 4/18 | 1/18 | 4 | 1 |

Two agent-only repairs in the primary result were Terra’s variadic and
source tasks. Provider errors left the corresponding harness submissions
empty. In the remaining 18 pairs the two repair differences both came
from Luna. The agent solved source, and the harness solved maps.

## Matched outcomes by model

Each row covers eight pairs. The interval is the registered exact paired
bootstrap 95% interval for the harness minus agent difference in percentage
points. A collapsed interval follows when every pair ties. It does not
establish equivalence. The many comparisons and small sample warrant
caution even where an interval excludes zero.

| Model | Outcome | Agent | Harness | Both | Agent only | Harness only | Neither | 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna | Clean | 6 | 6 | 5 | 1 | 1 | 1 | −37.5 to 37.5 |
| Luna | Repair | 1 | 1 | 0 | 1 | 1 | 6 | −37.5 to 37.5 |
| Luna | Joint | 1 | 1 | 0 | 1 | 1 | 6 | −37.5 to 37.5 |
| Luna | Partial | 1 | 1 | 1 | 0 | 0 | 7 | 0 to 0 |
| Luna | Regression | 0 | 1 | 0 | 0 | 1 | 7 | 0 to 37.5 |
| Terra | Clean | 2 | 3 | 1 | 1 | 2 | 4 | −25 to 50 |
| Terra | Repair | 4 | 2 | 2 | 2 | 0 | 4 | −62.5 to 0 |
| Terra | Joint | 0 | 1 | 0 | 0 | 1 | 7 | 0 to 37.5 |
| Terra | Partial | 2 | 2 | 1 | 1 | 1 | 5 | −37.5 to 37.5 |
| Terra | Regression | 0 | 0 | 0 | 0 | 0 | 8 | 0 to 0 |
| Sol | Clean | 7 | 8 | 7 | 0 | 1 | 0 | 0 to 37.5 |
| Sol | Repair | 5 | 5 | 5 | 0 | 0 | 3 | 0 to 0 |
| Sol | Joint | 4 | 5 | 4 | 0 | 1 | 3 | 0 to 37.5 |
| Sol | Partial | 2 | 2 | 1 | 1 | 1 | 5 | −37.5 to 37.5 |
| Sol | Regression | 4 | 0 | 0 | 4 | 0 | 4 | −87.5 to −12.5 |

Sol was the only model without a failed request. Both workflows solved
the same five problems. Its harness reproduced all eight bugs cleanly.
Its agent caught four regressions, and the harness caught none.

## Cost and time

Token counts and costs cover reported usage. Unknown counts are requests
with missing usage. The last two columns sum measured durations in seconds.

| Workflow | Calls | Unknown | Input tokens | Output tokens | Metered USD | Requests | Guest tests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna agent | 59 | 0 | 165,187 | 46,950 | 0.043942775 | 321.247 | 33.072 |
| Luna harness | 59 | 2 | 199,737 | 28,819 | 0.039217725 | 223.849 | 33.883 |
| Terra agent | 31 | 1 | 127,408 | 21,715 | 0.266029750 | 401.101 | 28.740 |
| Terra harness | 38 | 3 | 165,441 | 9,891 | 0.254461500 | 406.887 | 22.333 |
| Sol agent | 40 | 0 | 130,391 | 9,773 | 0.418717500 | 175.809 | 60.762 |
| Sol harness | 33 | 0 | 85,542 | 6,666 | 0.276420000 | 126.213 | 55.113 |

Across 260 scored requests, the provider reported usage for 254.
At the [registered rates](../blind_lab/PROTOCOL.md#cost-and-collection)
these cost an estimated **$1.298789250**. There were 873,706 known input
and 123,814 known output tokens. The two workflows each made 130 requests.
The agent had $0.728690025 of metered usage and one unknown charge.
The harness had $0.570099225 and five unknowns. The totals cannot establish
which cost less. Scored collection took 451.761 seconds on the wall clock,
with 1,655.107 summed request seconds and 233.903 seconds for 102 local
guest runs including queueing. Several lanes ran concurrently. These
times exclude subsequent grading and replay.

The [practice exception](BLIND_PRACTICE.md) was
[declared before the first scored call](https://github.com/pranman/Harness_v_Agents/issues/111#issuecomment-7654210042).
Terra’s only practice call failed without usage. Its live action format
remained unverified until scored collection. A synthetic response exercised the local decoder,
harness and both guest targets offline. The ten practice requests took
71.130 seconds. Nine reported usage totalling 13,843 input and 7,460
output tokens, an estimated $0.030382050.

Including practice, **$1.329171300** covers reported usage only. The seven
unknown charges keep their full reservations, so actual total cost is
unknown. The conservative bound was **$18.027817500** after collection
and peaked at **$28.796643425** with requests in flight, within the $45
study cap. Adding the prior $10.244499650 leaves cumulative exposure of
$28.272317150 against the $100 project cap.

## Check the record

The [protocol](../blind_lab/PROTOCOL.md) and [registration](../blind_lab/registration.json)
were [published before practice](https://github.com/pranman/Harness_v_Agents/issues/111#issuecomment-7653404532).
The [record](../results/blind-click.json) includes structured actions, test and
patch selections, guest observations, independent grades and billing events.
It preserves the failed practice and marks collection incomplete.
It excludes provider credentials and raw responses. The Click code is
covered by the [Pallets licence](../public_lab/CLICK-LICENSE.txt).

From the repository root, run the first two commands with the Python
standard library. Before the third, [prepare the pinned Click trees and
WASI guest](../blind_lab/REPORTS.md#rebuild-the-inputs). The
[practice exception](BLIND_PRACTICE.md) is necessary to replay this record.
All three checks ran offline. The independent recount verified the totals from all
858 check outcomes and the full execution replay reproduced the result hash.

```sh
python -m tools.blind_practice verify
python -m unittest discover -s tests -p test_blind_record.py
python -m tools.blind_practice rerun
```

| Canonical JSON | SHA-256 |
| --- | --- |
| Registration | `030306045dd70b967e687bbc8e6c5f8562b7af54767eb1bb1a862617c3c01954` |
| Decisions frozen before grading | `939ecc3cb8c19067cb539a67e56dbcae54239fabfeeab206899533cf0601ae28` |
| Graded record | `5c9bf16b1382d17ce1d327890852455b6539f5cdb8e14e9b3983904e52807b7c` |
