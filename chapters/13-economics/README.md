# 13 · When does the tool pay for itself?

Suppose I’ve moved checkout to a new payments API and another branch
turns up using the old one. I expect to see 24 more branches like it.
If it costs me £240 to write a program to migrate them, how long will
it take to get that money back?

I’ve used ten branches a month for the first calculation. The command
runs offline from the repository root with Python 3.11 or newer.

```sh
python -m harness_lab.economics
```

These are **illustrative costs**. I’ve used two approaches to the
[payments migration](../01-payments/README.md). A is the general agent.
C is the program frozen after the initial build. The
[scripted rehearsal](../../docs/STUDY.md) had no qualifying winner. For
this first calculation I’ve assumed both approaches complete every
ticket safely. The calculator makes no payments or model calls.

## The first 24 tickets <a id="work-through-one-ticket"></a>

At £60 an hour, reviewing a change costs £1 a minute. At ten tickets
a month, £10 a month for maintenance adds another £1 to each ticket.

| Assumed cost | A · General | C · Frozen |
| --- | --- | --- |
| Initial work | £0 | £240 |
| Execution per ticket | £4 | £0.20 |
| Review per ticket | 16 minutes | 3 minutes |
| Expected repair per ticket | £2 | £0.80 |
| Monthly maintenance | £0 | £10 |
| Running cost per ticket | £22 | £5 |

C saves £17 per ticket once built. Fourteen tickets save only £238 of
its £240 setup cost. At **ticket 15**, C costs £315 including setup and
A costs £330. At 24, the totals are £360 and £528. This projection
counts every assigned ticket, including work that fails.

## Ticket frequency and review time <a id="try-to-overturn-that-answer"></a>

```sh
python -m harness_lab.economics --tickets 14
python -m harness_lab.economics --monthly 1
python -m harness_lab.economics --review 30
python -m harness_lab.economics --against D --tickets 81
```

If the branches come in once a month, I’m spending £10 on maintenance
for each one. The same 24 migrations now cost £576 with C, against
£528 with A. If I change just the review time for C to 30 minutes,
it costs more than A on every new ticket.

I also tried comparing C with the conventional script D. C costs less
to build and £1 more to run per ticket. They tie at 80 tickets. By
ticket 81 I’d have spent less with D.

## Tickets that need review or fail <a id="put-quality-first"></a>

```sh
python -m harness_lab.economics --unsafe 1
python -m harness_lab.economics --automatic 0
python -m harness_lab.economics --automatic 20 --baseline-automatic 20
```

One unsafe charge blocks a cost recommendation. The example requires at
least 80% automatic coverage, no unsafe edits and matching completion
counts on the same workload. Other tickets can need review or fail.
Here the alternative is assumed safe. With no successes, cost per
automatic completion is undefined. With 20 successes C costs £18 per
completion, because the other four attempts still cost money.

`--help` lists the options for setup, execution, repair, monthly
maintenance, review minutes and hourly rate. For an actual comparison
I’d include failed builds, selection and debugging in setup and count
any later work on the tool when it happened. I’d want to check the
results and costs on the same tickets, see how much they varied and
find out how often the work really came in. A service with a thousand
files would still give me just one ticket.

[Read the calculator](../../harness_lab/economics.py) · [Return to the project](../../README.md)
