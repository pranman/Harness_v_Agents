# Try it on your own machine

I’d start with a build that’s failed. There are seven lines in the log. How difficult can it be to work out what went wrong?

## Get the examples

On the [GitHub project](https://github.com/pranman/Harness_v_Agents), choose **Code → Download ZIP** and unzip the download. Open a terminal in the folder containing `harness_lab`, `results` and `tests`.

If you use Git, you can get to the same point in two commands.

```sh
git clone https://github.com/pranman/Harness_v_Agents.git
cd Harness_v_Agents
```

Use Python 3.11 or later. I used 3.12.6 for the three-model comparison. If your computer uses `python3` or `py -3`, substitute that for `python`. Once you have the code, all the checks on this page run offline with the standard library. You won’t need an API key.

## Which error would you fix?

```sh
python -m harness_lab 03
```

The first error is a timeout. The last one says the archive is missing. Try following the dependencies from the last line back up the log.

<details>
<summary>What I’d look at</summary>

The cache recovered on the second attempt. To publish the archive we need the package, and to create the package we need the schema. On line 3 the schema check complains about a duplicate `order_id`. Fix that first.

In the [full exercise](../../chapters/03-build-logs/README.md) you can take that line out and see whether you still have enough evidence to answer.

</details>

The same idea works for the [other chapters](../../README.md). Try `python -m harness_lab` to list them. The Git history exercise also uses Git 2.28 or later. The [Click chapter](../../chapters/15-click/README.md#run-the-investigation) explains how to opt in to running code from a real project’s history.

## Check the three-model comparison

You can recreate the cases I gave to the agent and the harness. The seed below gives you the same 24 examples for each of 12 programming tasks, plus two observations from Click’s release history.

```sh
python -m harness_lab.matrix.trial check --seed 227642379478188
python -m unittest discover -s tests -p test_matrix_totals.py
```

Look for `"cases": 290`. Compare the two SHA-256 values with [the ones I recorded](../../docs/MATRIX.md#check-the-record-offline). The first identifies the code. The second identifies the cases and the order in which the model and harness combinations were tried.

The tests recalculate the counts, paired intervals and estimated model charges from the published totals. You should see `OK`. Now [pick a task and compare the results](../../site/compare.html). The [study method](../../docs/MATRIX.md) explains exactly what counted as a correct answer on each task.

<details>
<summary>What happened when a request failed?</summary>

A rejected request stopped my first run. I kept all 300 assignments that had started, including the four without an answer, then continued with the 1,440 that hadn’t started. You can [read what changed](../../docs/MATRIX.md#why-collection-stopped) and test the continuation rule offline.

```sh
python -m unittest discover -s tests -p "test_matrix*.py"
```

</details>

## Try the earlier experiments

**Build logs.** Look at the evidence each approach saw in the two practice examples. Then check the figures for the [first 48 builds](../../docs/BUILD_LOGS.md) and [the next 60](../../docs/BUILD_CONFIRMATION.md).

```sh
python -m harness_lab.triage
python -m harness_lab.confirmation
python -m unittest discover -s tests -p test_triage_totals.py
python -m unittest discover -s tests -p test_confirmation_totals.py
```

**Payments.** Try [reviewing a change yourself](../../site/review.html). The first command below regrades all 72 assignments in the scripted rehearsal, including the one that charged a customer twice. The second checks the totals from the separate live pilot.

```sh
python -m harness_lab.study verify results/chapter-01.json
python -m unittest discover -s tests -p test_study_live_totals.py
```

<details id="r8">
<summary>Which results can I check for myself?</summary>

For the payments study I wanted anyone to be able to rerun the checks on every saved patch. That was requirement R8. The [scripted rehearsal](../../docs/STUDY.md#find-the-double-charge) includes the patches, so you can do exactly that. For the live experiments I’ve published totals and kept individual model replies private. You can check the arithmetic and run a new experiment with your own inputs.

</details>

## Run your own comparison

I’d pick something you do often enough to be fed up with it. Write down how you’d check the answer, then put one example aside to try once you’ve finished. You can [build a small tool](../../docs/BUILD_YOUR_OWN.md) from scratch or [write a test plan](../../site/workbench.html#plan) for your own task.

If you want to send new requests to the models, the [three-model experiment](../../docs/MATRIX.md#a-new-paid-experiment) and the [payments pilot](../../docs/STUDY.md#plan-a-separate-live-pilot) each have their own setup instructions. **Both use paid API calls.** Choose a spending limit before starting either one.
