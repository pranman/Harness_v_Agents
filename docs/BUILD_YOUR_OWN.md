# Build a tool you can hand to a teammate

A supplier sends a price list with a `qty` column. Your importer expects `quantity`. You fix Monday’s file by hand. On Tuesday another supplier sends `sku,qty,qty_note`. A global replacement would silently rename the notes column too.

**Your job is to propose a new header and decide when to stop.** Work in a new scratch folder with Python 3.11 or newer. The examples use tuples, which keep column names in order and preserve duplicates. No files are imported into a shop.

## 1. Write down the decision

| Header | Decision | Proposed header |
| --- | --- | --- |
| `sku,qty,qty_note` | Change the exact match | `sku,quantity,qty_note` |
| `sku,quantity` | Keep it | `sku,quantity` |
| `sku,qty,quantity` | Ask which column is authoritative | Original header |
| `sku,qty,qty` | Ask why the column appears twice | Original header |
| `sku,qty_note` | Ask where the required quantity is | Original header |

The rule covers **one** quantity column. Preserve every other name and position. Spelling and case matter. This check says nothing about values in the rows.

If you use an agent, give it this table and ask for a function named `propose`. Require it to return a decision (`change`, `keep` or `review`) and a tuple of headers. Keep file access and imports out of the function. Review any generated code before running it. You can do the whole exercise offline with the version below.

## 2. Save the reusable part

Create `rename_column.py` in your scratch folder.

```python
def propose(header):
    if header.count("qty") + header.count("quantity") != 1:
        return "review", header
    if "quantity" in header:
        return "keep", header
    updated = tuple("quantity" if name == "qty" else name for name in header)
    return "change", updated
```

Only the header goes in. The function can propose a change without writing to anyone’s file. A colleague can call it tomorrow without starting an agent.

## 3. Give the tool a test it can fail

Create `check.py` beside it. The expected answers come from the table. Calculating them with `propose` itself would let the same mistake appear on both sides of the comparison.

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

Run `python check.py` from that folder. Compare all five lines with this output.

```text
change sku,quantity,qty_note
keep sku,quantity
review sku,qty,quantity
review sku,qty,qty
review sku,qty_note
```

Three referrals passed their tests. They still need a person. Counting five automatic imports would be wrong.

**Prove the check works.** In `rename_column.py` replace the `updated =` line with `updated = tuple(name.replace("qty", "quantity") for name in header)`. Run the check again. It should stop on the first case with `quantity_note` in the actual answer. Undo that one edit and run the check again. A clean second pass alone would have missed this bug.

## 4. Try the next supplier

Keep the tool unchanged. Predict what it will do with a column in a different position. Try this command in the scratch folder.

```sh
python -c "from rename_column import propose; print(propose(('qty', 'sku', 'price')))"
```

Expect `('change', ('quantity', 'sku', 'price'))`. This is a practice case. You can already see the answer.

**Your turn.** A supplier confirms that `units` also means quantity. Add these entries inside the `cases` list, then run `python check.py` before changing the tool.

```python
    (("sku", "units"), "change", ("sku", "quantity")),
    (("qty", "units"), "review", ("qty", "units")),
    (("units_note", "units"), "change", ("units_note", "quantity")),
```

The first new case fails because the old rule sends `units` for review. Make the smallest change that passes all eight cases. Which rule prevents two columns from being renamed to the same thing?

<details>
<summary>Check one solution</summary>

Replace the function in `rename_column.py` with this version.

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

Counting matching positions catches repeated names as well as mixed aliases. Run `python check.py` again and check the final three lines.

```text
change sku,quantity
review qty,units
change units_note,quantity
```

</details>

## 5. Take the idea to work

The tool proposes. The test harness supplies examples, checks the answers and runs the tool again. An agent harness can also supply context and tools to a model while it works. For this exact rule a script and tests are enough.

For an honest trial, ask a teammate to reserve a different supplier’s fictional format and write the expected decision first. Keep it outside the development examples and the agent’s workspace. Freeze the tool and the checks, then compare the old process and the tool on separate copies. Have your teammate grade both. A fix after seeing the result creates a new version that needs another fresh case.

Copy these prompts or fill in the [test plan in the local field guide](../site/workbench.html#plan).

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

Count each independently arriving job once. Record the time spent on failures and referrals too. Stop on an unsafe edit and find out why it slipped through. If quality matches, vary the costs in [chapter 13](../chapters/13-economics/README.md). If nobody can agree on the expected answer, start with [chapter 14](../chapters/14-judgement/README.md).

[Back to the lesson index](../README.md)
