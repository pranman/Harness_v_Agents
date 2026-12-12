# Replicate

I’ve included the code to recreate the 290 cases I used for the three-model comparison and to check the figures I published. The commands on this page run offline once you’ve downloaded the code. They use the Python standard library and don’t need an API key.

## Get the examples

On the [GitHub project](https://github.com/pranman/Harness_v_Agents), **Code → Download ZIP** gives you a copy of the repo. Unzip it and open a terminal in the folder containing `harness_lab`, `results` and `tests`.

To get the code with Git, run these two commands.

```sh
git clone https://github.com/pranman/Harness_v_Agents.git
cd Harness_v_Agents
```

The examples need Python 3.11 or later. I used 3.12.6 for the comparison. On some systems the command is `python3` or `py -3` in place of `python`.

## A seven-line build log {#which-error-would-you-fix}

```sh
python -m harness_lab 03
```

This prints the log and traces the jobs that the failed publish step depended on. The first error is a timeout. The last says the archive is missing.

<details>
<summary>Why the trace ends on line 3</summary>

The cache timed out on line 1 and recovered on line 4. The publish job also needed a package. That job failed because the schema check on line 3 found a duplicate `order_id`.

In the [build logs chapter](../../chapters/03-build-logs/README.md) I’ve included a second run with line 3 missing. There’s still a record of the package failing, but I can no longer tell what happened in the schema job.

</details>

`python -m harness_lab` lists [all 15 chapters](../../README.md). The Git history example needs Git 2.28 or later. The [Click chapter](../../chapters/15-click/README.md#run-the-investigation) has a separate option to run code from Click’s release history.

## Check the three-model comparison

I used this seed to generate 24 cases for each of 12 programming tasks. There were also two questions about Click’s release history.

```sh
python -m harness_lab.matrix.trial check --seed 227642379478188
python -m unittest discover -s tests -p test_matrix_totals.py
```

The first command prints `"cases": 290` and two SHA-256 values. I’ve [recorded both values](../../docs/MATRIX.md#check-the-record-offline) so you can compare them. One identifies the source code. The other identifies the cases and the order in which I tried the different combinations of model and harness.

The second command recalculates the counts, paired intervals and estimated model charges from the published totals. A successful run ends with `OK`. I’ve published the [results for each task](../../site/compare.html) and described [how I scored the answers](../../docs/MATRIX.md).

<details>
<summary>Where the first run stopped</summary>

A rejected request stopped my first run. I kept all 300 assignments that had started, including the four without an answer, then continued with the 1,440 that hadn’t started. I’ve written up [what changed](../../docs/MATRIX.md#why-collection-stopped). The tests below check that the second run could only start the outstanding assignments.

```sh
python -m unittest discover -s tests -p "test_matrix*.py"
```

</details>

## Earlier experiments {#try-the-earlier-experiments}

**Build logs.** The first two commands show what each approach could see in the practice examples. The tests check the figures for [the first 48 builds](../../docs/BUILD_LOGS.md) and [the next 60](../../docs/BUILD_CONFIRMATION.md).

```sh
python -m harness_lab.triage
python -m harness_lab.confirmation
python -m unittest discover -s tests -p test_triage_totals.py
python -m unittest discover -s tests -p test_confirmation_totals.py
```

**Payments.** I’ve included [a patch that charges a customer twice](../../site/review.html). The first command regrades all 72 assignments in the scripted rehearsal. The second checks the totals from the separate live pilot.

```sh
python -m harness_lab.study verify results/chapter-01.json
python -m unittest discover -s tests -p test_study_live_totals.py
```

<details id="r8">
<summary>Which answers can I check again?</summary>

For the [scripted rehearsal](../../docs/STUDY.md#find-the-double-charge), I saved the patches so that anyone could rerun the checks on each one. That was requirement R8.

For the live experiments I’ve published the totals and kept the individual model replies private. You can check the arithmetic, but you’d need the replies to regrade each answer.

</details>

## A new comparison {#run-your-own-comparison}

For a job like checking a supplier’s price list, I’d put one file aside and write down what I expected to change. Once I’d [built the tool](../../docs/BUILD_YOUR_OWN.md) using other files, I’d have a fresh example to try it on. I’ve included [a test plan](../../site/workbench.html#plan) for a longer comparison.

The [three-model experiment](../../docs/MATRIX.md#a-new-paid-experiment) and the [payments pilot](../../docs/STUDY.md#plan-a-separate-live-pilot) have separate instructions for sending new requests. **Both use paid API calls.** Set a spending limit before starting either one.
