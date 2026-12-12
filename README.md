**If an AI agent can solve a problem, can it also write a program that solves every subsequent instance of that problem without needing the AI agent again?**

**At what point does the investment in building that program become worthwhile?**

# Harness v Agents

You’ve just migrated 1,000 Python files to a new payments library. The tests pass. The next morning a teammate merges a branch that still uses the old library. What can you run again?

> Can you do this for me?

> **Can you build me something that means I never have to ask you to do this again?**

A patch fixes today’s checkout. A reusable program can inspect tomorrow’s branch, change the calls it understands and flag the rest. An **agent harness** gives a model context, tools and checks while it works. Sometimes the most useful thing the agent leaves behind is a program that runs on its own.

At Google, the program was a short function that ranked machines for the next job. Google DeepMind reports that deploying it recovered an average of **0.7% of Google’s worldwide computing capacity**. [How AlphaEvolve found the rule, and what happens when you change the harness](docs/RESEARCH.md) follows the evidence from production scheduling to controlled coding trials.

## When did the agent get more answers right?

We gave Luna, Terra and Sol the same 288 synthetic engineering decisions. The agent chose which evidence to inspect. The harness opened a recommended view before the first model call. Either could ask for more evidence.

On reconciliation, the Luna agent got **23 of 24** cases right against **22** for the harness. The agent made 47 calls and the harness made 24. A fixed script got all 24 right without a model call.

Across 36 task and model comparisons the agent scored higher twice, the harness 11 times and they tied 23 times. Both agent leads were one case. A collection pause accounted for both missing Terra agent answers. Every assignment counted, including failures. The harness had lower estimated model charges in all 35 comparisons with complete usage. One rejected Luna request left the remaining cost unknown.

[Explore accuracy and cost by task](site/compare.html) · [See the checks and limitations](site/guide/methods.html) · [Reproduce the evidence offline](site/guide/replicate.html)

## Which build failures still needed a model?

We gave a standalone diagnostic agent a choice of what to inspect on 60 fresh synthetic builds. Every time, it asked for the dependency trace. It made **55 correct decisions in 122 model calls**.

The specialist harness ran the trace automatically. Fixed rules handled 37 diagnoses and identified 12 gaps that needed review. On the remaining 11 builds the harness asked the same model to interpret unfamiliar messages. It made **60 correct decisions in 12 calls**. Both approaches correctly referred all 12 incomplete builds.

The five extra correct decisions fell short of the reliability target. The harness did pass a separate test for model spending, registered after practice and before the trial. Estimated model charges per correct diagnosis fell **97.2%**. Across all 60 builds the estimated difference was less than half a US cent. We still need to know what building and maintaining the tool costs.

[Compare the four approaches](site/confirmation.html) · [Read the study](docs/BUILD_CONFIRMATION.md) · [Inspect the totals](results/chapter-03-confirmation.json)

## Which error stopped the build?

The schema check failed and passed on retry. Why did the publish job still fail? The packaging step depended on the **first** attempt.

In our [first build-log trial](docs/BUILD_LOGS.md), the same model made **32 correct decisions out of 48** when the harness traced those dependencies for it, up from **8** when shown a list of errors from the right build. Both versions could ask for more lines. A script using the same dependency trace and fixed rules scored **37** without a model. The logs were synthetic. A correct decision meant identifying every cause or asking for review when evidence was missing.

Accuracy rose by **50 percentage points**, clearing the reliability threshold set before the run. The paired 95% bootstrap interval ranged from +33.3 to +66.7 points. Twelve requests returned no usable text response, nine with the error list and three with the trace. Those failures count in the results. Their cause is unknown.

In that first trial, both model approaches fell short of the 90% accuracy required to compare costs. The [published totals](results/chapter-03-live.json) support arithmetic checks. The individual decisions remain private.

## Would you roll back Click?

In Click 8.2.1, a command under test could print every line of a file and still exit with an error. Going back to 8.2.0 fixed that symptom. It also brought back a bug that silently ignored a typed boolean flag.

We [ran both commands against Click’s public Git history](chapters/15-click/README.md). Two searches over the same 35 commits found the changes in five steps each, excluding endpoint and verification checks. The later repair passed both checks. This case shows a reusable test at work on real releases. No model took part.

## What happened on the next payments ticket?

In the [payments pilot](docs/STUDY.md#live-pilot), three approaches finished 42 of 48 assignments automatically. Two flagged all six exceptions. The general agent saved a tool on its first ticket in each run and needed only two model calls in total. Its tool missed every required referral. Building the reusable programs in advance took four calls. Applying them took zero. [Compare all four approaches](#what-the-study-can-tell-us).

## Start offline

**In a browser**, open [the guide](site/index.html) from your local copy. [Review a payment change](site/review.html), [vary the costs](site/costs.html) or [find an example in the Workbench](site/workbench.html). No server or account is needed.

**In a terminal**, use Python 3.11 or newer from the folder containing this README. The examples use the standard library. Chapter 02 and the optional Click replay need Git 2.28 or newer. If needed, substitute `python3` or `py -3` for `python`.

```sh
python -m harness_lab
python -m harness_lab.confirmation
python -m harness_lab.triage
python -m harness_lab 15
python -m harness_lab 01
```

These commands list all 15 chapters, trace two independent blockers, show the original eight-line build log, open the Click brief and run two fictional payment tickets. All five work offline without a key. [Replaying the Click history](chapters/15-click/README.md#run-the-investigation) runs historical upstream code and requires an explicit choice of a local clone or a temporary download.

Check the [60-build confirmation](docs/BUILD_CONFIRMATION.md#verify-the-public-result) and the earlier 48-build trial offline.

```sh
python -m unittest discover -s tests -p test_confirmation_totals.py
python -m unittest discover -s tests -p test_triage_totals.py
```

**For a recurring task**, try [a prompt for Codex or Claude Code](docs/BUILD_YOUR_OWN.md). The worked example checks a supplier’s column names and catches a bad rename. You can run it offline with Python alone.

## Try the first ticket

Your team’s fictional payments library has changed. The old call takes an integer number of pence. The new one takes a decimal number of pounds and named arguments.

```python
# Before
payments.charge(customer, 1299, "GBP")

# After
from decimal import Decimal

payments.create_charge(customer_id=customer, amount=Decimal("12.99"), currency="GBP")
```

Assume `payments` is the imported library and `battery` is unrelated. Which of these lines would you change automatically?

```python
payments.charge(customer, 5, "GBP")
battery.charge(5)
payments.create_charge(customer_id=customer, amount=Decimal("12.99"), currency="GBP")
```

<details>
<summary>Check your reasoning</summary>

Only the first line needs migrating. Five pence becomes `Decimal("0.05")`. The battery belongs to another library and the last call already uses the new API. Reuse the existing `Decimal` import if there is one.

Check that the customer still receives exactly two charges in order, £0.05 and £12.99. Run the migration again. A second pass should produce an empty diff.

</details>

In the [hands-on walkthrough](chapters/01-payments/README.md), a late branch calls `sdk.charge(lookup(), 1, "GBP")`. Can you show that the customer lookup still happens once and the customer pays exactly one penny?

## Choose a problem like yours

Start anywhere. Run `python -m harness_lab 07` to replay a race, for example, or add `--help` after the number to see what you can vary. Each chapter includes a wrong answer worth testing.

| If your next ticket involves… | Try this check |
| --- | --- |
| [01 · Payments migration](chapters/01-payments/README.md) | Compare exact receipts and count side effects. |
| [02 · Checkout regression](chapters/02-regression/README.md) | Find the first bad commit and handle an untestable revision. |
| [03 · Build logs](chapters/03-build-logs/README.md) | Trace a failed job past an error that recovered. |
| [04 · N+1 queries](chapters/04-queries/README.md) | Cut query count while keeping orders without lines. |
| [05 · Mutation testing](chapters/05-mutation/README.md) | Break a threshold by one character. Do the tests notice? |
| [06 · API compatibility](chapters/06-api/README.md) | Replay old callers and check what they receive. |
| [07 · Intermittent bugs](chapters/07-intermittent/README.md) | Reproduce two reservations for one item. |
| [08 · Slow function](chapters/08-performance/README.md) | Preserve duplicates and order before timing the change. |
| [09 · Restartable migration](chapters/09-migration/README.md) | Interrupt a database update and account for every row. |
| [10 · Reconciliation](chapters/10-reconciliation/README.md) | Find a missing order even when totals match. |
| [11 · Release rollback](chapters/11-deployment/README.md) | Restore a simulated checkout and verify the basket total. |
| [12 · Recurring defects](chapters/12-recurrence/README.md) | Block duplicate receipts and allow approved resends. |
| [13 · Economics](chapters/13-economics/README.md) | See how ticket frequency and review time change the decision. |
| [14 · When to stop](chapters/14-judgement/README.md) | Decide which parts of your task need human judgement. |
| [15 · Click release history](chapters/15-click/README.md) | Find a regression and a separate repair between the same two releases. |

## Would you pay to build the tool?

Try the same 24 tickets at ten arrivals per month and then at one.

```sh
python -m harness_lab 13
python -m harness_lab 13 --monthly 1
```

With **illustrative prices and equal quality**, the reusable program costs £360 against £528 for the general agent. At one ticket a month, the same work stretches over two years. Maintenance pushes the program to £576. A thousand files in one batch give you one opportunity to use the tool. Each new branch gives you another.

## What the study can tell us

**Live payments pilot.** Each approach received 24 held-out fictional services in each of two runs, giving 192 assignments. Three services required review in each run.

| Approach | How it works | Automatic | Review | Failed | Unsafe |
| --- | --- | --- | --- | --- | --- |
| A · General agent | The agent can save a tool for later tickets. | 42 | 0 | 6 | 0 |
| B · Specialised harness | The same model gets a migration checklist and a call inventory on each ticket. | 39 | 1 | 8 | 0 |
| C · Agent-written program | Freeze the program built on development examples and run it without a model. | 42 | 6 | 0 | 0 |
| D · Conventional automation | A fixed script runs without a model. Its development was AI-assisted. | 42 | 6 | 0 | 0 |

All four met the stated minimum of 80% automatic completion and zero unsafe edits. A missed referral counts as a failure. The sample is small, the rules are narrow and total costs are unknown. **The comparison is inconclusive.**

Run this check on the [published totals](results/chapter-01-live.json). It verifies the arithmetic, including model calls and outcomes by run. The public summary omits individual patches, so readers cannot independently regrade the live assignments.

```sh
python -m unittest discover -s tests -p "test_study_live_totals.py"
```

**Scripted rehearsal.** The separate [practice record](results/chapter-01.json) has 72 assignments across nine fictional tickets, four approaches and two runs. Scripts supplied the decisions, with zero paid calls. Three of these nine tickets require review, putting the same 80% target out of reach. Try regrading every saved patch offline.

```sh
python -m harness_lab.study verify results/chapter-01.json
```

Read the [study report](docs/STUDY.md) for the protocol, measured results, limitations and illustrative cost assumptions.

## Where to go next

- Trace the [product requirements](docs/PRD.md) to the code and see [what remains open](docs/PLAN.md).
- The static guide is ready to host. Follow the [preview and release instructions](docs/WEBSITE.md) to serve just `site/`. Publishing is a separate step.
- Read the [contributing guide](CONTRIBUTING.md) before picking up an issue.
