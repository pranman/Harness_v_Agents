# 14 · Which decisions would I leave to a person?

When the checkout gets a price wrong, I can put the same basket through
a copy of the service and compare the result with the price I expected.
I can reuse that check even if a different change caused the problem
this time. I’m less sure how much of the investigation I can reuse.

Run the exercise offline from the repository root with Python 3.11 or newer.

```sh
python -m harness_lab.judgement
python -m harness_lab.judgement --rule exact
python -m harness_lab.judgement --impact irreversible
```

In the first example I can check the answer, the work recurs and I can
undo any changes to the copy. I’d try comparing an agent with a script.
With `--rule exact` I’ve said the steps are always the same, so I’d
try the script on its own first. With `--impact irreversible` the
decision might involve moving money. I’d want someone to approve it
before it happened.

## Checking a settlement export <a id="bring-a-ticket-of-your-own"></a>

`--task` starts a new example with all four answers unknown. In the
second command I’ve filled them in for one part of the job.

```sh
python -m harness_lab.judgement --task "Check settlement exports"
python -m harness_lab.judgement --task "Check settlement exports" --recurrence recurring --impact reversible --check independent --rule exact
```

| Question | Evidence to look for | If it is missing |
| --- | --- | --- |
| Will it recur? | Dates of independently arriving tickets | Keep a checklist and record the next arrival |
| Can mistakes be undone? | A tested restore on a disposable copy | Keep a human decision before any consequential action |
| Can someone else grade it? | A known good result and a believable failure a separate check catches | Resolve disagreements before automating |
| Is the solution already a rule? | An explicit mapping with named exceptions | Compare a guided agent and a script on held-out work |

I can write a rule to find duplicate settlement IDs in a copy of the
export. I’d need more information to say whether two identical rows
represented a duplicate payment or a legitimate split. I could use
the report to investigate either case without authorising a refund.

## How often the job comes up <a id="try-a-counterexample"></a>

```sh
python -m harness_lab.judgement --recurrence once
python -m harness_lab.judgement --recurrence rare
python -m harness_lab.judgement --check ambiguous --rule exact
```

For a one-off job I’d keep the acceptance test. For an occasional
ticket I might stick with a checklist until I knew how much upkeep
the tool would need. In the third example I’ve got an exact rule,
but there’s still disagreement about how to check its answers. I’d
want to settle that before relying on it.

The [decision logic](../../harness_lab/judgement.py) reports the first
reason to stop. Once that changes, rerunning the command checks the
remaining conditions.

For a trial I’d keep a fresh service aside, agree in advance what
would rule the tool out and count every attempt. I’d compare the
results before looking at [cost](../13-economics/README.md). I’d
still review a change to the live service separately.

[Return to the project](../../README.md)
