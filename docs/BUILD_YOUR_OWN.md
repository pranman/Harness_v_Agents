# A prompt for Codex or Claude Code

For a weekly report, a recurring edit or a build that keeps failing, I’d like to come away with a command I can run next time.

I’d keep one example and the answer I expect outside the agent’s workspace. That gives me something fresh to try at the end. Here’s the prompt I’d use with a copy of the project in Codex or Claude Code.

```prompt
Help me automate a recurring job. Ask me for an example, the result I expect, what must stay unchanged and when a person should decide. Wait for my reply.

Work on copies in a separate writable folder. Reuse existing code and tests. Give me a local command for the repeatable steps. Flag ambiguous cases for review. Where would a model help, if anywhere?

Show that a new test catches a plausible mistake and passes on a known good example if available. Keep the expected results fixed. Rerun all the tests after each edit. Keep the earlier version if a change breaks something that worked.

Leave time and budget for a final independent check. Show me what passed, what’s uncertain and the command to try on a fresh example.
```

## An example from a supplier’s price list

The importer expects a column called `quantity`. One supplier calls it `qty`. A search and replace would also rename `qty_note`, a separate field that the importer needs.

To try this example, start in an empty folder with Python 3.11 or newer. Here’s how I’d reply to the prompt.

```reply
I check the column names on incoming price lists. For sku,qty,qty_note I want sku,quantity,qty_note. Only change an exact match for qty. Keep the order, spelling and case of everything else.

Write propose(header) in rename_column.py. Take a tuple of names and return the decision and a tuple. Return "change" for one qty or "keep" for one quantity. If neither appears or there’s more than one across both names, return "review" with the original header.

Use the Python standard library. Work with tuples in memory. Leave the files from suppliers alone.
```

## Checking the answer

I’d write down these five decisions independently so I can check the agent’s code against them.

| Header | Decision | Proposed header |
| --- | --- | --- |
| `sku,qty,qty_note` | Change the exact match | `sku,quantity,qty_note` |
| `sku,quantity` | Keep it | `sku,quantity` |
| `sku,qty,quantity` | Ask which column is authoritative | Original header |
| `sku,qty,qty` | Ask why the column appears twice | Original header |
| `sku,qty_note` | Ask where the required quantity is | Original header |

If you’ve used an agent, review its `rename_column.py` before running it. To follow along entirely offline, save this version as `rename_column.py`.

```python
def propose(header):
    if header.count("qty") + header.count("quantity") != 1:
        return "review", header
    if "quantity" in header:
        return "keep", header
    updated = tuple("quantity" if name == "qty" else name for name in header)
    return "change", updated
```

Save this as `check.py` beside it. This is the test harness. It supplies the headers, compares what comes back with the table and runs each proposed header through the function again.

```python
from rename_column import propose

cases = [
    (("sku", "qty", "qty_note"), "change", ("sku", "quantity", "qty_note")),
    (("sku", "quantity"), "keep", ("sku", "quantity")),
    (("sku", "qty", "quantity"), "review", ("sku", "qty", "quantity")),
    (("sku", "qty", "qty"), "review", ("sku", "qty", "qty")),
    (("sku", "qty_note"), "review", ("sku", "qty_note")),
]

for before, decision, expected in cases:
    actual = propose(before)
    if actual != (decision, expected):
        raise SystemExit(f"FAIL {before} gave {actual}, expected {(decision, expected)}")
    second = "review" if decision == "review" else "keep"
    if propose(expected) != (second, expected):
        raise SystemExit(f"FAIL second pass on {expected}")
    print(decision, ",".join(expected))
```

Run `python check.py` in that folder. You should get these five lines.

```text
change sku,quantity,qty_note
keep sku,quantity
review sku,qty,quantity
review sku,qty,qty
review sku,qty_note
```

Three of the five headers still need a person to look at them. This check says nothing about the values in the rows.

## When the check fails

I’d like to know whether the check would catch an accidental rename. I kept the working version and tried a search and replace in a separate copy. I changed the `updated =` line to `updated = tuple(name.replace("qty", "quantity") for name in header)` and ran `python check.py` again. It stopped on the first case. Here’s the feedback I’d give the agent.

> The first case returned `quantity_note` where I expected `qty_note`. Match the whole column name. Keep the expected answers as they are and run the check again.

Restoring the original line makes all five checks pass again. A second pass alone would have missed this bug. After the first rename there’s a `quantity` column, so the function leaves the incorrect header alone.

## The next file

For the next supplier, the quantity comes first. Once the five checks pass, you can try a different header with one command.

```sh
python -c "from rename_column import propose; print(propose(('qty', 'sku', 'price')))"
```

This prints `('change', ('quantity', 'sku', 'price'))`. Python can make that decision without another model call.

<details>
<summary>What if a supplier calls the column units?</summary>

Once a supplier confirms that `units` also means quantity, add these entries inside the `cases` list. Run `python check.py` before changing the tool.

```python
    (("sku", "units"), "change", ("sku", "quantity")),
    (("qty", "units"), "review", ("qty", "units")),
    (("units_note", "units"), "change", ("units_note", "quantity")),
```

The first new case fails because the old rule sends `units` for review. Here’s one way to extend `propose` in `rename_column.py`.

```python
def propose(header):
    aliases = {"qty", "units"}
    matches = sum(name in aliases or name == "quantity" for name in header)
    if matches != 1:
        return "review", header
    if "quantity" in header:
        return "keep", header
    return "change", tuple("quantity" if name in aliases else name for name in header)
```

One tempting fix is to replace the old alias `qty` with `units` in the rule. That would handle the new supplier and break the first file I tried. I’d keep the original until I had a version that passed the old checks as well. With the function above, `python check.py` prints the same five lines followed by these three.

```text
change sku,quantity
review qty,units
change units_note,quantity
```

</details>

## Trying it on your own work

For a failed build, I’d give the agent a short, anonymised log and the line I think caused the failure. I’d ask it to trace the steps the failed job depended on and pull out those lines. If the reason still needs interpreting, those lines could go to a model. That’s the idea behind the [build log experiment](../site/confirmation.html).

I’d leave enough time to run the command myself on a copy of the example I kept back. Did the output match the answer I wrote down? Did the tool flag the cases I wanted to review? If it missed one, I’d add that example to the regular checks and keep a different one aside for the next attempt.

For a longer trial, use the [test plan](../site/workbench.html#plan) to compare the old and new approaches on the same jobs. Include time spent on setup, reviews and repairs in the [cost comparison](../chapters/13-economics/README.md). If the expected answer is hard to agree on, [chapter 14](../chapters/14-judgement/README.md) looks at decisions that need human judgement.

<details>
<summary>A worksheet for a longer trial</summary>

```text
One ticket arrives when ...
Today a person or agent has to ...
Given ... the tool may propose ...
It must preserve ... and ask for review when ...
A plausible wrong answer is ... My independent check catches it by ...
The person who can approve an actual change is ...
Before seeing ... I will freeze ...
I will stop the trial if ...
I expect ... tickets per month. Setup takes ... minutes.
Per ticket I will record the decision, errors, review time and repairs.
```

</details>

[Back to the Guide](../README.md)
