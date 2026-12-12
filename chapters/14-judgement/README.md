# 14 · Should you build a harness for this?

A checkout regression keeps returning. The team can reproduce it on a
disposable copy, and a known basket has an exact expected price. The cause
varies between tickets. Would you pay for an agent on every investigation?

Run the exercise offline from the repository root with Python 3.11 or newer.

```sh
python -m harness_lab.judgement
python -m harness_lab.judgement --rule exact
python -m harness_lab.judgement --impact irreversible
```

The first case supports a small trial. If the solution always follows
an exact rule, try a simple script first. If the task changes to actually
moving money, a person should review the action before it happens.
Frequency alone cannot make a risky decision safe.

## Bring a ticket of your own

Write down one unit of work, a plausible error and who would notice it.
Run the first command below. A new task starts with unknown answers.
The second command supplies evidence about a particular version of it.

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

For example, reporting duplicate settlement IDs in a copy can be a simple
rule. Deciding whether two identical rows represent a duplicate payment
or a legitimate split may require another source of evidence. Refunding
the customer changes the consequences again. Split the task so the
report can help a person without silently making that decision.

## Try a counterexample

```sh
python -m harness_lab.judgement --recurrence once
python -m harness_lab.judgement --recurrence rare
python -m harness_lab.judgement --check ambiguous --rule exact
```

A one-off can justify a useful acceptance test. A rare ticket might
justify a checklist until you measure the cost of upkeep. A precise
rule still needs an independent way to tell when it went wrong.
The [decision logic](../../harness_lab/judgement.py) shows the first
reason to stop. Reassess the remaining questions when that reason changes.

If a trial looks worthwhile, reserve a fresh service before changing the
tool. Declare unacceptable outcomes, count every attempt and compare
quality before [cost](../13-economics/README.md). A trial is permission
to learn on copies. Production changes need their own review.

[Return to the project](../../README.md)
