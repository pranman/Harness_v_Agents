# Replicate

You can check both runs on eight bugs in Click, try a change to a delivery quote and recreate the 290 cases I used in an earlier comparison. You can do all three offline with Python once you’ve downloaded the repo. Running the Click tests and patches takes a few extra downloads. None of these checks needs an API key.

## Get the examples

On the [GitHub project](https://github.com/pranman/Harness_v_Agents), **Code → Download ZIP** gives you a copy of the repo. Unzip it and open a terminal in the folder containing `harness_lab`, `results` and `tests`.

To get the code with Git, run these two commands.

```sh
git clone https://github.com/pranman/Harness_v_Agents.git
cd Harness_v_Agents
```

The examples need Python 3.11 or later. I used 3.12.6 for the comparison. On some systems the command is `python3` or `py -3` in place of `python`.

## Eight repairs to Click {#click-repairs}

I gave Luna, Terra and Sol the same eight bugs in [Click](https://github.com/pallets/click). I included a failing example and numbered extracts from the relevant files. Each model could ask to see more of the code. I’d already narrowed down where to look, and the models may have seen these public fixes before.

For each bug I took the model’s first attempt and tried two ways of reviewing it. In one, the agent chose which checks to run and which patch to submit. In the other, the harness ran all the public checks. It kept the earlier patch unless the new one passed every check the earlier one passed and at least one more.

To check [the scores](../../site/compare.html#click-repairs) from [the saved record](../../results/public-click.json), run this from the root of the repo.

```sh
python -m public_lab verify
```

Look for `Verified from the record`, a hash and one line for each model. Read across from `first` to `agent` and `harness` to see how many repairs worked at each stage. The last few counts tell you when both approaches succeeded, when just one did and when neither did.

This command uses the stored test outcomes to check the choices, scores and estimated model charges. It leaves the patches unexecuted. I’ve also published [the order, model settings and original failures](https://github.com/pranman/Harness_v_Agents/blob/f18ed0d4193309887bbf032f26ce4bc92b26a6f2/public_lab/registration.json) I recorded before asking for a repair.

### Run the patches yourself {#click-setup}

I used WebAssembly to run each patch in a fresh copy of Python with no network access. You’ll need Git and a Python environment that supports Wasmtime. The next three commands install Wasmtime, download Python for WebAssembly and fetch [the versions of Click I used](https://github.com/pranman/Harness_v_Agents/blob/76c91f6c02b8b2793a578ff125ad74a489138e82/public_lab/pins.json).

```sh
python -m pip install wasmtime==51.0.0
python -m public_lab.runtime --fetch
python -m public_lab.cases --fetch
```

If you already have a full clone of Click, you can replace the last command with `python -m public_lab.cases --repo ../click`. The downloads stay in `.study-local/wasi` and `.study-local/public-click`. From here you can disconnect.

```sh
python -m public_lab.cases --check
python -m public_lab rerun
```

The first command checks my examples against Click just before and just after each fix. Look for `maps {'base': 9, 'fixed': 19}`. Nine calls already worked. The fix got the other ten working too. You can [try a change that only fixes some of them](../../chapters/15-click/README.md#try-a-repair). The separate `hint` example was for practice.

Across the eight bugs, the original code passed 58 checks and failed 85. The upstream fixes passed all 143. I wrote these checks for the comparison. Click’s own test suite covers more ground.

The second command runs the saved patches and compares the results with the record. I kept 52 examples of the bugs and 40 examples of working behaviour out of the review. A patch had to pass those as well as all the public checks for its ticket. Look for `Verified in WASI` and the same hash you got from `verify`. Neither command asks a model for another answer.

## When the models wrote their own tests {#self-tests}

I tried the same eight bugs again. This time I gave each model the repo as it stood before the fix and a [short bug report](https://github.com/pranman/Harness_v_Agents/blob/5aa331240e65fab5de6979bc084aebc7de11c7e1/blind_lab/reports.py). I left out my checks and the extracts that showed where to look. The models could read Click’s existing tests. They could run only the tests they wrote themselves, on the original code and their own changes.

I adapted the reports to the versions of Click I’d picked. In [one issue](https://github.com/pallets/click/issues/2745) the author had supplied one word for a pair of values. I used two words so I could check what the pair should be. The reports and fixes are public. A model may already know them.

The two approaches started from scratch in separate conversations, with [up to ten turns each](https://github.com/pranman/Harness_v_Agents/issues/111#issuecomment-7653404532). The agent chose when to test and what to submit. The harness ran the model’s tests after each edit. It kept the tests fixed once it had a patch, a failed assertion and a passing test on the original code, with no errors. To replace the patch, a later one had to pass every test the earlier one passed and at least one more. I waited until the submissions were final before running my 143 checks across the eight bugs.

You’ll see a message about a [practice exception](https://github.com/pranman/Harness_v_Agents/issues/111#issuecomment-7654210042) when you replay this run. Terra’s only request on the separate practice bug failed. I couldn’t tell what it cost, so I kept the full $2.938188 reservation against the $45 limit. I kept the failure in the record and didn’t retry it. Before sending any of the eight bugs, I checked that the harness could read a sample reply offline.

From the root of the repo, check [the figures](../../site/compare.html#self-tests) against [the saved decisions, tests and patches](../../results/blind-click.json).

```sh
python -m tools.blind_practice verify
```

This replays the choices and totals from the saved outcomes. It runs no submitted code. Expect `complete False`. Of 260 requests during the comparison, six ended in provider errors and two returned incomplete replies. Each failure ended that attempt. I graded whatever the model had saved up to that point.

All 48 attempts count. I had both tests and a patch for 39, tests alone for three and neither for six. Read the next three counts for each model and workflow separately.

- `clean` counts suites that fail at least one assertion on the original code, run without errors and pass every test on Click’s own fix.
- `solved` counts patches that pass all my checks for that bug.
- `joint` requires both, and the model’s tests must pass on its own patch too.

I also tried each clean suite on two deliberately flawed fixes. `partial` counts the suites that caught an incomplete repair. `regression` counts those that caught a change to something that already worked. Both counts require a failed assertion.

### Run the submitted tests and patches {#self-tests-setup}

You’ll need Git. Skip the first two commands if you’ve already installed Wasmtime and downloaded Python for the earlier run.

```sh
python -m pip install wasmtime==51.0.0
python -m public_lab.runtime --fetch
python -m blind_lab.repository --fetch
```

With a full clone of Click you can use `python -m blind_lab.repository --repo ../click` for the last step. This prepares the original files for browsing as well as the code to run. Now you can disconnect.

```sh
python -m tools.blind_practice rerun
```

This rebuilds the prompts, repeats the recorded test runs and grades the submissions again in WebAssembly. Look for the same hash as `verify`. To see what two passing tests can miss, [try the pair of words and a book title](../../chapters/15-click/README.md#self-tests). That example runs on its own.

## <a id="repair"></a>The delivery quote

The [practice ticket from chapter 06](../../chapters/06-api/README.md#repair) has five examples of existing calls and eight more checks I used to try out a repair.

```sh
python -m repair_lab
```

The command prints the ticket and runs two versions of the pricing rule. With the arguments swapped, all five original checks pass, along with two of the extra eight. The reference version passes all 13.

<details>
<summary>Two more attempts at the same change</summary>

From the root of the repo, `python` opens a prompt where you can paste this example.

```python
from repair_lab.compat import PRACTICE, assess, demo

for fault in ("swap", "boundary", "default", ""):
    plan = demo(PRACTICE, fault)
    result = assess(PRACTICE, plan)
    counts = f"{fault or 'reference'} {result.visible} {result.probes}"
    print(f"{counts} {result.feedback}".rstrip())
```

An empty line after the loop runs it. The first number counts the original five checks that passed. The second counts the extra eight. The last line is the working version.

```text
swap 5 2 probe quote(2, 3) expected 305, got 270
boundary 5 7 probe quote(10, 2, tracked=True) expected 750, got 650
default 5 6 probe quote(6) expected 315, got 390
reference 5 8
```

The command `exit()` closes the Python prompt.

</details>

I used four different pricing rules in the experiment. This command checks the examples and the code I used to grade them.

```sh
python -m unittest discover -s tests -p test_repair_compat.py
```

The tests include an example that passes all 13 checks and fails on a fresh call. They run locally without asking a model to write or repair anything.

### Regrade the models’ proposals

I had 12 changes to try with three models. I wanted to see whether running the extra checks automatically made any difference when the model could already ask for them.

```sh
python -m repair_lab check
python -m repair_lab verify
python -m repeat_lab check
python -m repeat_lab verify
```

The first command checks that I can recreate the same tasks, model assignments and grading calls. The second replays [my first run](../../results/repair.json). A timeout interrupted it after 25 of the 36 assignments had finished. I’ve kept the timed-out request and the ten assignments I never started in the record.

For [the second run](../../results/repair-repeat.json) I used 12 fresh changes and allowed longer for a response. All 36 assignments finished. The third command checks the new sample and the fourth replays both runs. Each `verify` command prints `Verified` and a hash for each result it reproduces.

I kept 60 calls per ticket out of the repair process. Once I’d chosen the proposals, I graded them on the original five examples, 40 fresh calls checking the old prices and 20 using the new option.

On the second run, 32 proposals worked first time. I got two more after telling the model that I couldn’t run its answer. All 34 working proposals came with a request for the extra checks. Running them automatically made no difference here.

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

For the delivery quotes I’ve published the pricing rules I could run, along with the decisions and scores. I recorded a failed validation for proposals I couldn’t run. The original text of each reply stays private.

For the earlier live experiments on build logs, payments and the 290 cases, I published the totals. You can check the arithmetic, but you’d need the individual replies to regrade each answer.

</details>

## A new comparison {#run-your-own-comparison}

For a job like checking a supplier’s price list, I’d put one file aside and write down what I expected to change. Once I’d [built the tool](../../docs/BUILD_YOUR_OWN.md) using other files, I’d have a fresh example to try it on.

The [three-model experiment](../../docs/MATRIX.md#a-new-paid-experiment) and the [payments pilot](../../docs/STUDY.md#plan-a-separate-live-pilot) have separate instructions for sending new requests. **Both use paid API calls.** Set a spending limit before starting either one.
