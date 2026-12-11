# The payments ticket

Keep the customer, exact value, currency and order of every charge. A lookup
also has a cost. Call it exactly once, where it happened before. Preserve all
other code, including text that only *looks* like a payment.

These are small service fragments. The [fake SDK](../../harness_lab/payments/sdk.py)
records receipts in memory. The lesson supplies a customer, a lookup that
records each use, and other objects. No money moves. Read the
[original files](../../harness_lab/payments/fixtures) as inputs to the lesson.

| File | Decision | Why |
| --- | --- | --- |
| `checkout.py` | Convert both calls | 1,299 pence is £12.99. Keep the lookup in place and convert 5 pence to £0.05. |
| `renewal.py` | Convert only the first call | `pay` is an import alias. Reuse the existing `Decimal` import. |
| `exceptions.py` | Preserve the battery calls, comment and string | The parameter named `payments` receives a battery. |
| `exceptions.py` | Refer the last two calls for review | Check whether `quote()` always returns integer pence. Find out what `gateway` points to. |
| `late.py` | Convert the one-penny call | This file arrives on the next ticket. |

## Rules fixed before writing the teaching script

1. In these fragments a supported call is a standalone, top-level statement
   with a single, unambiguous `import payments` or `import payments as name`
   above it. The receiver uses that import. No rebinding or wildcard imports.
2. Require three positional arguments. The customer is a name or `lookup()`.
   The amount is a literal integer from 0 to 999,999,999 pence. The currency
   is the literal `"GBP"`. This is a deliberately narrow exercise.
3. Use `create_charge` with named arguments. Convert pence directly to an
   exact decimal amount, including pennies and whole pounds. Reuse or add
   `from decimal import Decimal`. Never overwrite an existing binding.
4. Report uncertain calls with a line number and a reason. Leave the source
   for those calls untouched. Known battery calls and local parameter uses
   are unrelated. A second pass over the edited files must change nothing.

This is the rule sheet for approach D, specified by Codex from the project
requirements and [issue #8](https://github.com/pranman/Harness_v_Agents/issues/8).
It is an AI-assisted teaching example. The project has no unassisted human
baseline from this exercise.
