# 13 · When does the tool pay for itself?

A new branch brings back the old payments API. You expect 24 more branches
at ten per month. A colleague offers to build a reusable migration program
for £240. Would you fund it?

**Predict the first ticket where the program catches up.** Run this
offline from the repository root with Python 3.11 or newer.

```sh
python -m harness_lab.economics
```

This is an **illustrative projection**. A and C are the general approach
and frozen program from [chapter 01](../01-payments/README.md). The
[scripted rehearsal](../../docs/STUDY.md) produced no qualifying winner.
Here we ask what would happen if both options completed all assigned
tickets safely. No payment or inference occurs.

## Work through one ticket

At £60 an hour, a minute of review costs £1. Spread the monthly upkeep
across the expected number of independent arrivals.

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

## Try to overturn that answer

```sh
python -m harness_lab.economics --tickets 14
python -m harness_lab.economics --monthly 1
python -m harness_lab.economics --review 30
python -m harness_lab.economics --against D --tickets 81
```

At one arrival a month, maintenance costs £10 per ticket. C now costs
£576 over 24 arrivals. At 30 minutes of review it costs more than A on
every new ticket. Against the conventional script D, C starts cheaper
but costs £1 more per ticket. They tie at 80 and D pulls ahead at 81.
A first crossover alone can hide what happens later.

## Put quality first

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

For your own case, use `--help` to change setup, execution, repair,
monthly maintenance, review minutes and hourly rate. Count failed builds,
selection and debugging in setup. Include later tool building when it
occurs. A real decision needs recorded costs, paired grades, uncertainty
and a check that the expected work really will recur. A thousand files
in one service still make one ticket.

[Read the calculator](../../harness_lab/economics.py) · [Return to the project](../../README.md)
