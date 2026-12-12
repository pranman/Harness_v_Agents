# 01 · A second charge for £12.99

I wanted to check that a change of payments SDK would leave each customer
paying the same amount, in the same currency, exactly once for each charge.
A patch can convert all the amounts correctly and still charge someone
twice. I also wanted to know if it did an extra customer lookup.

From the repository root, use Python 3.11 or newer. Substitute `python3`
or `py -3` if needed. Everything runs with the standard library, offline,
with fictional data. No account or key is needed.

```sh
python -m harness_lab.payments
```

The command runs a scripted example in a temporary directory and removes
it afterwards. One proposal fails, two checks pass and the final diff is
empty. There’s no agent involved. These are the steps to run separately.

## 1 · Review a plausible patch

```sh
python -m harness_lab.payments start
python -m harness_lab.payments bad
python -m harness_lab.payments diff
python -m harness_lab.payments check
```

`start` creates a disposable `.payments-lab/` in the current directory.
If you already started, use `reset` instead. Open its `checkout.py` in an
editor. The new method, argument names and decimal point all look right.
It was the number of receipts that gave the problem away.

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
the supported edits and a clean second pass. Two calls still need review.

| What you see | What to decide |
| --- | --- |
| `checkout.py` | Only one £12.99 charge. One lookup precedes the £0.05 charge. |
| `renewal.py` | The alias resolves to the SDK. The £7.50 charge and existing import survive. |
| `exceptions.py:13` | I need the contract for `quote()` to tell me which units it returns. |
| `exceptions.py:14` | I need to see which object is passed in as `gateway`. |

I’d include the time it takes to look into those two calls in any estimate
of what the script saves.

Two small changes to `.payments-lab/checkout.py` show what the checker
picks up. Replacing `"0.05"` with `"0.50"` changes the second receipt.
Undoing that edit and adding a standalone `lookup()` at the end leaves
the receipts unchanged and doubles the number of lookups. Run `check`
after each edit and undo the last one before continuing.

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
ticket without inference. Codex wrote and tested the script
from the rules for this example. See the [development notes](contract.md#inspect-d-on-one-file).

Run `python -m harness_lab.payments reset` to restore the original files
and remove the simulated branch. Receipts exist only during each check.
Repeat from `bad`, or remove the practice directory when you are finished.

## A similar check for shipments <a id="apply-this-to-a-ticket-of-your-own"></a>

For a similar change to a shipping service, I’d want to know that each
submitted order still creates one shipment. I’d use a fake service to
record the shipments and check that sending the same one twice failed
the test. That would give me a way to try out the rules for which calls
the script could change and which it should leave for review.

I’d keep a second service aside until I’d settled on those rules. A large
directory would tell me how the script coped with lots of files. The
second service would tell me how much of the work I could reuse. I’d
compare the time I spent building, running and reviewing the tool with
the time the two tickets would otherwise have taken.

To inspect the local checks, run
`python -m unittest discover -s tests -p "test_payments*.py"`.
Return to the [project guide](../../README.md).
