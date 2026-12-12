# When does choosing the evidence help?

[Compare tasks and models](../site/compare.html) · [Inspect the aggregate data](../results/matrix.json)

**12 December 2026.** On 24 reconciliation cases, the Luna agent
identified every discrepancy on 23 cases. The harness did so on 22,
using 24 calls to the agent's 47. The fixed reconciliation script got
all 24 right with no model calls. If this is your recurring task, test
the script against your own exports first.

Across 12 synthetic tasks and three models, the agent scored higher
in two comparisons, the harness in 11 and the two tied in 23. Both
agent leads were one decision with Luna. On API compatibility, the
other lead, it scored 13 to 12. On receipt handling, the Sol harness
scored 23 to the agent's 20. Choosing evidence can change which cases
fail even when totals match. On mutation testing both Sol approaches
scored 23 but missed different cases.

## Synthetic cases by model

Each row covers the same 288 cases, including 12 requiring review. Exact
decisions include correct reviews. Automatic solutions exclude them.
Prices include failures and refer to model requests only.

| Model | Approach | Exact / 288 | Automatic | Correct reviews | Calls | Estimated USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Luna | Agent | 245 | 234 | 11 | 596 | Unknown |
| Luna | Harness | 256 | 244 | 12 | 317 | 0.0410135 |
| Terra | Agent | 286 | 274 | 12 | 612 | 0.248919 |
| Terra | Harness | 288 | 276 | 12 | 332 | 0.181638 |
| Sol | Agent | 281 | 269 | 12 | 594 | 0.322202 |
| Sol | Harness | 286 | 274 | 12 | 306 | 0.201442 |

**The two missing Terra agent answers both came from the collection
pause.** Its backfill and rollback assignments had started but never
reached a decision. The same happened once on Luna rollback. A rejected
Luna mutation request lacked usage, leaving USD 0.0551484 in measured
synthetic agent charges plus one unknown.

All six combinations answered both historical Click questions correctly.
The harness had lower estimated model charges in all 35 fully priced
synthetic comparisons and all three Click comparisons. On 846 of 864
synthetic model and case pairs, the agent inspected the same view the
harness supplied automatically.

The agent made 812 exact decisions in 1,802 calls across those 864
pairs. The harness made 830 in 955 calls. Adding Click takes the call
counts to 1,814 and 961 respectively. Each model needed four agent calls
and two harness calls across the two Click questions.

**How much could failures matter?** The agent gave no final answer ten
times, the harness four. As a sensitivity check after the trial, even
crediting all ten missing agent answers would bring its synthetic total
to 822 against 830. That would erase the entire Terra gap. Individual
tasks can be much more sensitive. On Luna API compatibility, five agent
and four harness answers were missing. The one-case lead is fragile.

## What changed between the two approaches?

Think of an engineer investigating a failed build. They can read every
error in the build or ask for the dependency chain ending at the failed
job. Both tools are available to both approaches.

- The **agent** gets the task, the names of the evidence views and a
  recommended first view. It can answer immediately or choose a view.
- The **harness** opens the recommended view automatically before the
  first model call. The model can answer or ask for other evidence.

For example, on the build task both approaches can ask for the full log.
The harness starts with the publish dependencies. When the agent asks
for that view first, the two models see the same question and evidence
at the point of decision. The agent has already spent one call.

This is a test of one design choice. The model makes bounded engineering
decisions. It cannot run arbitrary code, change its tools or learn from
earlier cases. These scores cannot tell you how often a coding agent
would finish a complete migration or repair a production incident.

## Try one decision

Here is a separate practice example. Delivery should be free on a
2,521-pence basket. A change introduced a lasting overcharge. The
recommended view shows the totals at the exact threshold, in order.

| Revision | Total in pence |
| --- | ---: |
| r388 | Could not run |
| r955 | 2,521 |
| r867 | 2,521 |
| r842 | 3,054 |
| r931 | Could not run |
| r266 | 2,999 |

Which two adjacent revisions pin down the change? The last good one
was r867. The first bad one was r842. Its extra charge was 3,054 minus
2,521, or **533 pence**. The answer is `r867 r842 533`. The two missing
probes sit outside that pair. If r867 were missing instead, the first
bad revision would be uncertain and the right response would be `REVIEW`.

Regenerate the full practice example and check that answer offline.

```sh
python -c "from harness_lab.matrix.tasks_a import cases; c = next(x for x in cases(531, 6) if x.chapter == '02'); print(c.tools[c.recommended]); print(c.check('r867 r842 533'))"
```

## What counted as correct?

Each of chapters 01–12 has 24 fresh, seeded cases. We ran the same cases
with each model and approach. Checkers compare the full answer to the
task contract, accepting alternatives where the task allows them. No
model saw the checker, the fixed script's answer or grading feedback.

| Task | What the checker requires | Separate script |
| --- | --- | --- |
| 01 · Payments | List every eligible source line in order with the correct decimal pounds, or refer the entire batch. | Run the existing migration and inspect the resulting edits. |
| 02 · Regression | Identify both sides of the transition and the overcharge in pence, or refer when probes cannot pin it down. | Scan threshold probes for adjacent good and bad revisions. |
| 03 · Build logs | Identify every root line and category on the exact attempts, or refer when a required attempt is missing. | Apply the earlier build-log rules. |
| 04 · Queries | Select all SQLite plans within the statement budget that preserve the ordered response, including duplicates and empty orders. | Compare each measured read with the per-order query. |
| 05 · Mutation tests | Choose a smallest suite that exposes all four faulty rules and give the right charges. | Search suites in increasing order of size. |
| 06 · API compatibility | Classify every incompatible caller and proposal by argument binding, exception or changed type or value. | Replay the calls in Python. |
| 07 · Reservations | Give the successful writers in order and final stock under each policy. SQLite replays both schedules. | None |
| 08 · Performance | Preserve all lines and duplicates, then choose the lowest weighted median score. The times in this puzzle are synthetic. | None |
| 09 · Backfill | Predict inserts and missing IDs after restart and a second retry. The actual SQLite worker supplies the reference. | None |
| 10 · Reconciliation | Find every mismatch by ID, including duplicate and offsetting entries. | Run the chapter's reconciliation function. |
| 11 · Rollback | Apply the decision rule at three simulated sites using version, settings, health and basket totals. | None |
| 12 · Recurrence | Decide whether to queue, skip or refer every arrival, accounting for prior events and approvals. | Replay the event stream in the chapter's outbox. |
| 15 · Click | For each of two known changes, identify the originating commit and merge using recorded probes from 13 snapshots. | None |

The two Click observations come from one history. They illustrate reading
a commit graph and do not constitute independent discoveries or fresh
unseen bugs. The experiments use previously captured observations, so
checking these inputs does not execute historical code. Chapters 13 and
14 address costs and judgement. Neither has a single answer to grade.

An **exact decision** is an automatic solution or a correct request for
human review. Four cases apiece in chapters 01, 02 and 03 require review.
All other cases require an answer. An unnecessary referral, a guess on
a gap, an incorrect answer and a missing answer all score zero. Every
assignment stays in the denominator. A correct referral still costs
human time. Look at automatic solutions separately when planning a queue.

The scripts got 24 of 24 decisions right in seven of the eight tasks
where we had one. The exception was build logs. The rules got 16 right,
including all four necessary reviews, and referred eight solvable cases.

The script column identifies an additional model-free comparison. Its
answer was generated once per case and is repeated for convenience in
each model row. These scripts use domain knowledge and some share code
with the evidence tools. Development was AI-assisted. A high score is
evidence for that narrow rule on these inputs. We did not measure the
cost of building it.

## How to read a paired difference

Compare the two approaches **on the same cases and model**. Count cases
where only the harness was correct and subtract cases where only the
agent was correct. Divide by the number of cases and multiply by 100 to
get the harness advantage in percentage points. Negative values favour
the agent. On 24 cases a single decision moves the difference by 4.17
points. Tied totals can hide failures on different cases.

The 95% interval takes the exact 2.5th and 97.5th percentiles of repeatedly
drawing 24 pairs with replacement from that row. We enumerate the
distribution exactly. When every pair agrees,
the interval collapses to zero because resampling cannot invent a
disagreement. The method cannot account for new task designs, a repeat
call, a different service version or a different case mix. There is no
interval for the two linked Click observations.

We made 39 descriptive comparisons. No multiplicity adjustment or
superiority claim was planned. The three model rows repeat the same
cases. A summary across tasks describes this particular workload.

## How we ran it

We fixed the [protocol](https://github.com/pranman/Harness_v_Agents/issues/66#issuecomment-7641552336)
and [sample hashes](https://github.com/pranman/Harness_v_Agents/issues/66#issuecomment-7641592724)
before evaluation. Within each synthetic task, each of the six conditions
appeared four times in each position. Each ordered pair of conditions
also appeared four times in adjacent positions. The two Click cases used
opposite orders. Ten cases could run concurrently, with the six conditions
run serially within a case. The server could reuse cached inputs.

All requests used OpenAI Responses, standard service, low reasoning
effort, no stored conversation and no hosted tools. The same three-call
limit, 1,024 output tokens per call including reasoning, and 45-second
socket timeout applied to both approaches. The model can return a short
answer or ask for one named view. Local code assembles the next prompt.
An invalid inspection, missing response or exhausted limit ends the
assignment without another attempt. A fixed fruit question tested each
model before the trial.

### Why collection stopped

A Luna request returned HTTP 400. The original collector stopped new
requests. The service had accepted 152 previous Luna requests and three
more already in flight using the same settings. Error bodies were
discarded, so the reason is unknown.

We [amended the stopping rule](https://github.com/pranman/Harness_v_Agents/issues/66#issuecomment-7641663480)
before grading or inspecting any answers. The first 300 assignments
stayed as recorded, including four without a final answer. Only the 1,440
assignments with no request were eligible to continue. We kept the same
cases, order within case, settings, limits and cumulative ledger. An
isolated further rejection would end that assignment. Two rejections on
one model without 20 intervening HTTP successes, or eight additional
rejections overall, would halt new requests. We verified the two journals
against the original assignment order and charged each attempt once.

No further requests were rejected. Across 2,775 evaluation requests,
nine replies were incomplete and one had no usable final text. These
and the four assignments affected by the stop left 14 assignments
without a decision. Active collection took 434.938 seconds across two
periods, excluding the pause, setup and grading.

## What the prices cover

Standard text prices on 12 December 2026, in USD per million tokens,
come from [OpenAI pricing](https://developers.openai.com/api/docs/pricing).
The model IDs were available to this account. No dated snapshots were
listed for these IDs. Repeating a request can give a different answer.

| Model ID | Ordinary input | Cache read | 30-minute write | Output |
| --- | ---: | ---: | ---: | ---: |
| `gpt-6-luna` | 0.10 | 0.01 | 0.125 | 0.50 |
| `gpt-6.1-terra` | 1.00 | 0.05 | 1.25 | 5.00 |
| `gpt-6.2-sol` | 2.00 | 0.10 | 2.50 | 10.00 |

Subtract cache reads and writes from total input before charging ordinary
input. Count each cache token at its own rate. Output already includes
reasoning. Multiply tokens by the applicable rates, add the charges and
divide by one million. The JSON uses integer nanodollars, one billion
per USD. `cost_nanos` is null if a request lacks usage. `metered_nanos`
includes the known subtotal only. Missing usage never becomes a free
request. A price per automatic solution uses all the arm's charges
divided by its automatic successes. With zero successes or any unmetered
call, that price is unavailable.

Before each request we reserved 1,050,000 input tokens at twice the
cache-write rate plus 1,024 output tokens at 1.5 times the output rate,
then added 10% to both. This covers long-context and regional premiums.
We applied the same inflated rates to measured tokens at settlement and
kept the whole reserve on unknown usage. A shared lock includes every
outstanding request in the USD 75 limit.

The 2,774 metered evaluation requests totalled USD 1.0575401 at standard
rates. There were no cache reads or writes. The three practice calls
added USD 0.0001612. That makes **USD 1.0577013 in known estimates plus
one unknown**. The ledger retained USD 0.2895948 for the unmetered Luna
request. The full conservative bound including practice and that reserve
was **USD 2.791446075**.

These estimates cover model requests. Actual billing, engineering,
maintenance, computing and human review costs are unknown. Assignment
timings include local waiting and overlap with other assignments. They
cannot be added to reconstruct wall time or used to claim an end-to-end
speed advantage.

## Check the record offline

Use Python 3.12.6 for the closest reproduction. From the repository root,
run the following commands. They require no API key or network access.

```sh
python -m unittest discover -s tests -p test_matrix_totals.py
python -m harness_lab.matrix.trial check --seed 227642379478188
python -m unittest discover -s tests -p "test_matrix*.py"
```

The first check independently reconstructs the paired intervals, costs,
counts and aggregate checksum. The second regenerates the ordered
workload. The last also exercises task checks, spending stops and the
continuation rule. The sealed trial code is at commit
`77321a1b08113b8f2f2444b8968d978467335ace`. The continuation is at
`2500cb5974dd106c7a6d78f630c2359050145f20`. Compare these SHA-256 values
with the regenerated record.

| Digest | Expected value |
| --- | --- |
| Source under `harness_lab` | `c553337da07e8007ca088c8767549d9e669052d46f541305869dc0a325bd4863` |
| Ordered sample | `1cc566fb9fc9d4ed60a8eff8354e92d2e5692d41c9ef92f48661faaeb531c713` |

The aggregates allow arithmetic checks. Individual replies stay private,
so readers cannot regrade each answer. The sample is retired.

## A new paid experiment

**Optional. These commands spend API credits.** Start in a clean checkout.
Check the current model prices and availability before using this runner.
Install `python-dotenv` in your own Python environment. Verify the root
`.env` is ignored and untracked, then put your own `OPENAI_API_KEY` there.
Never put credentials in the prompts or in a command line. Choose your own
limit, no more than USD 75, and use it for both paid commands. The example
uses the original limit. A small cap may halt the run because pending
requests also need their full reserves.

```sh
python -m pip install python-dotenv
git check-ignore -v -- .env
git ls-files -- .env
```

The first Git command should show an ignore rule. The second should
print nothing. When both checks pass, configure the key in `.env` and
run the practice check and preparation.

```sh
python -m harness_lab.matrix.practice --allow-paid --budget-usd 75
python -m harness_lab.matrix.trial prepare
```

Record the new seed and hashes before evaluation. Preparation is offline.
The next live command charges the same ledger. The summary runs offline.

```sh
python -m harness_lab.matrix.trial live --allow-paid --budget-usd 75
python -m harness_lab.matrix.summary
```

Results and journals stay under the ignored `.study-local/matrix` directory.
The continuation utility is specific to the original stopped journal.
The new experiment will generate new synthetic cases. It will retain
the same two historical observations.
