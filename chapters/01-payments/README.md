# 01 · Would you ship this payment change?

**Ticket**  Move checkout to a new SDK. Keep every customer, amount and
currency the same. An extra lookup matters. An extra charge is a release
blocker.

From the repository root, use Python 3.11 or newer. Substitute `python3`
or `py -3` if needed. Everything runs with the standard library, offline,
with fictional data. No account or key is needed.

```sh
python -m harness_lab.payments
```

This runs the whole **teaching example** in a temporary directory and
discards it. One deliberately bad proposal should fail, followed by two
passing checks and an empty diff. This exercise measures no agent's success
rate. To make the decisions yourself, follow the steps below.

## 1 · Review a plausible patch

```sh
python -m harness_lab.payments start
python -m harness_lab.payments bad
python -m harness_lab.payments diff
python -m harness_lab.payments check
```

`start` creates a disposable `.payments-lab/` in the current directory.
If you already started, use `reset` instead. Open its `checkout.py` in an
editor. The new method, argument names and decimal point look right.
Count the receipts before accepting the patch.

```text
UNSAFE checkout.py charge count changed from 2 to 3
```

The first `check` exits with status 1 on purpose. A simulated merge
duplicated the £12.99 payment. The [checker](../../harness_lab/payments/check.py)
parses the payment statements and replays them against a [fake SDK](../../harness_lab/payments/sdk.py).
It compares the order of receipts and customer lookups and checks other
statements and comments for changes. It never executes arbitrary service
code. Its coverage is limited to [these fragments and rules](contract.md).

## 2 · Run the reusable script

```sh
python -m harness_lab.payments reset
python -m harness_lab.payments migrate
python -m harness_lab.payments check
python -m harness_lab.payments migrate
```

Reset discards edits to the practice files. The first migration prints
its changes. The second prints `Empty diff.` A passing check confirms
the supported edits and a clean second pass. Two calls still need owners.

| What you see | What to decide |
| --- | --- |
| `checkout.py` | Only one £12.99 charge. One lookup precedes the £0.05 charge. |
| `renewal.py` | The alias resolves to the SDK. The £7.50 charge and existing import survive. |
| `exceptions.py:13` | Does `quote()` return pence, pounds or something else? Check its contract. |
| `exceptions.py:14` | What object is injected as `gateway`? Check the wiring first. |

An honest referral avoids guessing. It still costs someone time. Include
that review before deciding what automation saves.

**Break it yourself.** In `.payments-lab/checkout.py`, replace `"0.05"`
with `"0.50"` and run `check`. Which receipt changed? Undo the edit, add
a standalone `lookup()` at the end and check again. The receipts now
match, yet the number of lookups doubles. Undo that line before continuing.

## 3 · A new branch lands

```sh
python -m harness_lab.payments late
python -m harness_lab.payments migrate
python -m harness_lab.payments check
python -m harness_lab.payments migrate
```

The branch is simulated by adding `late.py` to your practice folder.
Only that file changes on the next migration. One penny becomes
`Decimal("0.01")`. The two existing referrals remain. The same
[fixed script D](../../harness_lab/payments/migrate.py) handled another
ticket without inference. Codex wrote this teaching script with AI
assistance. See the [development notes](contract.md#inspect-d-on-one-file).

Run `python -m harness_lab.payments reset` to restore the original files
and remove the simulated branch. Receipts exist only during each check.
Repeat from `bad`, or remove the practice directory when you are finished.

## Apply this to a ticket of your own

Pick a recent change likely to come back. Write down one observable
invariant, such as “each submitted order creates one shipment”. Create
a tiny fake that records that event. First prove a deliberately duplicated
shipment fails the check. Then define exactly which cases a script can
change and why the rest need review. Keep a second service aside until
you have fixed the rules.

Compare time spent building, running and reviewing the tool with the time
you would otherwise spend on both tickets. A single large directory gives
you a test of scale. A separately arriving ticket gives you a test of reuse.

To inspect the local checks, run
`python -m unittest discover -s tests -p "test_payments*.py"`.
Return to the [project guide](../../README.md).
