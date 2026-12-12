**If an AI agent can solve a problem, can it also write a program that solves every subsequent instance of that problem without needing the AI agent again?**

**At what point does the investment in building that program become worthwhile?**

# Harness v Agents

Imagine you’ve just migrated 1,000 Python files to a new payments library. The tests pass. The next morning a teammate merges a feature branch that still uses the old library. What can you run again?

This project explores that question through engineering tasks you can try yourself. A **harness** is the code around an agent that gives it tools, guides its work and checks the result. Sometimes the most useful thing an agent can leave behind is a program that runs on its own.

> Can you do this for me?

> **Can you build me something that means I never have to ask you to do this again?**

**Try it offline** with Python 3.11 or newer. Run `python -m harness_lab.payments` from this directory or follow the [Chapter 01 walkthrough](chapters/01-payments/README.md) to inspect and edit each patch. This is a teaching example. The live comparison is still open.

## Try the first ticket

Your team’s fictional payments library has changed. The old call takes an integer number of pence. The new one takes a decimal number of pounds and named arguments.

```python
# Before
payments.charge(customer, 1299, "GBP")

# After
from decimal import Decimal

payments.create_charge(customer_id=customer, amount=Decimal("12.99"), currency="GBP")
```

Now review three lines from the late branch. Which would you change automatically?

```python
payments.charge(customer, 5, "GBP")
battery.charge(5)
payments.create_charge(customer_id=customer, amount=Decimal("12.99"), currency="GBP")
```

<details>
<summary>Check your reasoning</summary>

Only the first line needs migrating. Five pence becomes `Decimal("0.05")`. The battery belongs to another library and the last call already uses the new API. Reuse the existing `Decimal` import if there is one.

Check that the same customer is charged exactly once for the same amount. Run the migration again. A second pass should produce an empty diff.

</details>

## What will we compare?

| Approach | What happens when the next branch arrives? |
| --- | --- |
| A · General agent | The agent can use tools it saved from earlier work. |
| B · Specialised harness | The same model works through a task-specific process with built-in checks. |
| C · Agent-written program | We freeze the generated program before testing and run it without a model. |
| D · Conventional automation | A script follows rules an engineer specified in advance. |

First check which approaches preserve behaviour. Then count the time and money spent building, running, reviewing and repairing each one. A thousand edits in one batch give us only one migration. The next branch tests reuse.

## Where to go next

- Read the [product requirements](docs/PRD.md) for the rules of a fair comparison.
- Follow the [delivery plan](docs/PLAN.md) to see how the first offline exercise will work without an API key.
- Read the [contributing guide](CONTRIBUTING.md) before picking up an issue.
