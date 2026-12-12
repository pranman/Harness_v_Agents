**If an AI agent can solve a problem, can it also write a program that solves every subsequent instance of that problem without needing the AI agent again?**

**At what point does the investment in building that program become worthwhile?**

# Harness v Agents

You’ve just migrated 1,000 Python files to a new payments library. The tests pass. The next morning a teammate merges a branch that still uses the old library. What can you run again?

> Can you do this for me?

> **Can you build me something that means I never have to ask you to do this again?**

A patch fixes today’s checkout. A reusable program can inspect tomorrow’s branch, change the calls it understands and flag the rest. An **agent harness** gives a model context, tools and checks while it works. Sometimes the most useful thing the agent leaves behind is a program that runs on its own.

## Start offline

**In a browser**, open [site/index.html](site/index.html) from your local copy. Step through the payment change, try the cost calculator and download a test plan for your own ticket. No server or account is needed.

**In a terminal**, open the folder containing this README. Use Python 3.11 or newer with its standard library. Chapter 02 also needs Git 2.28+ on your path. If needed, substitute `python3` or `py -3` for `python`.

```sh
python -m harness_lab
python -m harness_lab 01
```

The first command lists 14 lessons. The second runs two fictional tickets in a temporary folder. Look for `UNSAFE` when a patch charges twice, `REVIEW` when the tool needs help and `Empty diff.` when a repeat makes no further edits. All numbered demos run offline without a key.

**Want to write one?** [Build a small tool and a test that catches a bad answer](docs/BUILD_YOUR_OWN.md). You’ll rename a supplier’s column, protect a near match and extend the rules for a second supplier.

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

## Would you pay to build the tool?

Try the same 24 tickets at ten arrivals per month and then at one.

```sh
python -m harness_lab 13
python -m harness_lab 13 --monthly 1
```

With **illustrative prices and equal quality**, the reusable program costs £360 against £528 for the general agent. At one ticket a month, the same work stretches over two years. Maintenance pushes the program to £576. A thousand files in one batch give you one opportunity to use the tool. Each new branch gives you another.

## What the study can tell us

| Approach | What happens when the next branch arrives? |
| --- | --- |
| A · General agent | The agent can use tools it saved from earlier work. |
| B · Specialised harness | The same model gets a migration checklist and an inventory of calls. |
| C · Agent-written program | Freeze the program the agent built during development. Run it unchanged without a model. |
| D · Conventional automation | A script follows fixed rules without calling a model. Its development here was AI-assisted. |

The [scripted rehearsal](results/chapter-01.json) has **72 assignments** across nine fictional tickets, four approaches and two repeats. Scripts supplied the decisions, with zero paid calls. Three tickets require review, so even a perfect tool can finish only six of nine automatically. The declared 80% target is out of reach on this mix. That finding matters before anyone compares costs.

```sh
python -m harness_lab.study verify results/chapter-01.json
```

This command regrades the saved work offline. The rehearsal cannot establish a live winner or a human-only baseline. Read the [study and evidence](docs/STUDY.md) for the protocol, limitations and status of separate live trials.

## Where to go next

- Trace the [product requirements](docs/PRD.md) to the code and see [what remains open](docs/PLAN.md).
- The static guide is ready to host. Follow the [preview and release instructions](docs/WEBSITE.md) to serve just `site/`. Publishing is a separate step.
- Read the [contributing guide](CONTRIBUTING.md) before picking up an issue.
