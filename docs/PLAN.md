# Delivery plan

Run `python -m harness_lab` for the 15 chapters. The first 14 use fictional inputs. Chapter 15 opens an offline brief about a real Click release. [Open the guide](../site/index.html) locally or [build your own tool](BUILD_YOUR_OWN.md).

The [requirements and evidence](PRD.md#evidence-for-each-requirement) cover R1–R9. The [payments report](STUDY.md) separates the live pilot from the scripted rehearsal. The [research guide](RESEARCH.md) relates those choices to deployed systems and controlled trials. Track changes in the [issue tracker](https://github.com/pranman/Harness_v_Agents/issues).

## Further investigations

The [60-build confirmation](BUILD_CONFIRMATION.md) gave a bounded agent the same trace tool the harness runs automatically. The agent scored 55/60 with 122 model calls and the harness scored 60/60 with 12 calls. Both correctly referred 12 builds. The five-build advantage missed the primary reliability margin. The harness passed the secondary test for model spend per correct diagnosis, added after practice and before confirmation. The next economic question is whether avoided reviews or requests can justify engineering and maintenance costs.

Run `python -m harness_lab.confirmation` for the offline exercise. The [public tests](../tests/test_confirmation_totals.py) check charges and reconstruct the paired reliability interval. Individual decisions and the spending interval cannot be recovered from the published aggregates.

The [first build-log study](BUILD_LOGS.md) tested one change to the same model’s starting information. Following dependencies improved exact decisions from 8 to 32 on 48 synthetic builds. The model comparison cleared the predeclared reliability threshold. Neither approach met the quality requirement for the cost comparison. Fixed rules on the same dependency graph scored 37. Readers can [verify the totals](../tests/test_triage_totals.py) and try the eight-line example offline.

The [Click investigation](../chapters/15-click/README.md) runs two independent checks against the same public Git history. Reverting one release restores file iteration but breaks a typed flag and changes how prompts handle exhausted input. Use an existing Click clone offline or opt in to a temporary fetch. Both replay modes run pinned upstream code. The investigation measures behaviour across revisions without comparing models.

## Milestone 1 · Run chapter 01 offline

**Delivered for R1 and R2.** The four steps below keep the first examples small enough to read in a diff. The order matters. We needed a way to observe payment behaviour and a checker independent of the migration before we could trust a script.

### [#6](https://github.com/pranman/Harness_v_Agents/issues/6) · Make the old and new payment calls observable

The [fictional payments library](../harness_lab/payments/sdk.py) records calls in memory. The [inputs](../harness_lab/payments/fixtures) include old, already migrated and unrelated calls, a known alias, a locally shadowed name and an amount outside the supported contract.

**Check** that the old call for 1,299 pence and the new call for `Decimal("12.99")` produce the same record for one customer and one GBP charge. Five pence becomes exactly `Decimal("0.05")`. Resetting the practice project restores the original files. Each check starts with a fresh record without contacting any service.

### [#7](https://github.com/pranman/Harness_v_Agents/issues/7) · Catch a migration that looks right but charges twice

The [independent checker](../harness_lab/payments/check.py) compares the original and edited project. The [tests](../tests/test_payments_check.py) include a correct patch, a patch that duplicates a charge and one that evaluates a customer lookup twice.

**Check** that the grader accepts the correct patch, pinpoints each extra side effect and reports an unresolved call separately. Tests also reject a wrong amount, a missed supported call, a change to unrelated code and a non-empty diff on a second pass.

### [#8](https://github.com/pranman/Harness_v_Agents/issues/8) · Write the conventional migration script

Approach D [converts supported GBP calls](../harness_lab/payments/migrate.py), handles the known alias, manages the `Decimal` import and leaves shadowed names alone. The walkthrough reports uncertain cases with a file, line and reason.

Codex specified the [rules](../chapters/01-payments/contract.md) and implemented D independently of experimental candidate selection. This AI-assisted teaching script runs without a model. Its full development cost is unknown. A comparison against human-only engineering requires a separate, independently written, unassisted implementation.

**Check** that the supported edits pass, uncertain calls stay unchanged and appear in the review list, and two successive runs produce the same files.

### [#9](https://github.com/pranman/Harness_v_Agents/issues/9) · Walk through the first migration and a late branch

The [walkthrough](../chapters/01-payments/README.md) prepares a disposable copy, shows a diff and the duplicate-charge failure, runs D, lists referrals, adds a second branch’s changes and runs the unchanged script again.

**Check** that a new reader with no API key and networking disabled can follow the steps from a clean checkout with the documented prerequisites installed. Ask them to explain one safe edit, one failed patch and one referral, then reset and reproduce the exercise.

## Milestone 2 · Prepare a fair comparison

**Rehearsed for R3–R5 and R7.** The [study code](../harness_lab/study/) targets chapter 01. Its candidate language supports bounded rewrite rules. The trusted interpreter supplies parsing and decimal formatting. Keep that scope in mind when evaluating a result.

1. The [protocol](../harness_lab/study/protocol.py) separates development from evaluation and fixes the ticket order, selection rule, repeat count and quality bar. The [input loader](../harness_lab/study/heldout.py) checks new fictional workloads for overlapping source shapes. A custodian still has to check independence and previous disclosures.
2. The [runner](../harness_lab/study/runner.py) gives each approach fresh copies of the same ordered tickets. A can save a tool. B gets migration-specific guidance. C keeps its selected development program. C and D run without model access. Grading starts after all decisions.
3. The [rule interpreter](../harness_lab/study/program.py) gives candidates no operation for reading withheld answers, modifying the checker or calling a model. The [controller tests](../tests/test_study_provider.py) exercise spending limits and restrictions on model calls. These boundaries rely on the trusted runtime and D source.

**Run both checks** from the project root with Python 3.11 or newer.

```sh
python -m unittest discover -s tests -p "test_study*.py"
python -m harness_lab.study verify results/chapter-01.json
```

The [public rehearsal](../results/chapter-01.json) has **72 scripted assignments** and zero paid calls. One batch of 1,000 files and eight later tickets went through four approaches twice. Three tickets require review. With at most six automatic completions out of nine, the declared 80% threshold is unattainable. Keep that result and the original denominator visible.

## Milestone 3 · Measure chapter 01

**Live pilot completed. The investment decision remains open.** The [measured pilot](../results/chapter-01-live.json) used 24 held-out fictional services. All 24 contained work to migrate and three also required review. Each approach ran twice. Of 48 assignments per approach, A, C and D each finished 42 automatically and B finished 39. No unsafe edits were recorded.

The automatic counts hide an important difference. A missed six required referrals. C and D each referred six assignments correctly. A saved a tool and used only two model calls across the trial. C used four calls during development and none on the tickets. Counting requests alone would miss both the quality difference and the cost of building and reviewing a solution.

**Check the public totals** with the [arithmetic tests](../tests/test_study_live_totals.py).

```sh
python -m unittest discover -s tests -p "test_study_live_totals.py"
```

The published aggregates account for all 192 assignments. They support checks of the outcome counts, calls, rate estimates and differences in automatic completion. R8 remains partial. Regrading individual live patches or reconstructing the service-level uncertainty estimates requires data outside the public report. The pilot establishes no winner or measured break-even point.

### What a stronger comparison still needs

Both samples are retired. Use new service families and the following checks for any follow-up trial.

- Require explicit opt-in and a spending limit for live OpenAI runs. Check the limit before each request and stop if another call could exceed it. Keep the offline exercise available throughout.
- Compare a large single migration with a sequence of independently arriving tickets. Count a service or a late branch as one ticket. A batch of 1,000 files does not demonstrate 1,000 opportunities for reuse.
- Repeat independent builds and runs. Keep failed builds, timeouts and retries. Report outcomes for each approach on the same tickets and variation across builds. A repair after seeing a failure creates a new version to test on fresh cases.
- Grade behaviour first. Report automatic successes, referrals, failures and unsafe edits with counts and denominators. Compare costs only for approaches that meet the declared quality bar. Include setup, inference, execution, review, repairs and maintenance. Show elapsed time and human effort separately.
- Publish sanitised patches, grades, run settings and a reproducible calculation of cumulative costs. Show which assumptions move the break-even point and whether the curves ever cross within the observed range. Retire published cases from future tests of unseen work.

**Decision check** — A reader must be able to regrade saved patches offline, trace a verdict to the edited code and observed calls, reconstruct costs and account for every assigned ticket. Leave unmetered work unknown. A live request alone cannot establish a cost advantage or reliability on future services.

## Milestone 4 · Test the design on two different jobs

**Delivered as offline exercises.** These jobs test whether the teaching approach transfers. Their technical checks differ from the payments study.

| Chapter | Exercise | Evidence to continue |
| --- | --- | --- |
| [02 · Checkout regression](../chapters/02-regression/README.md) | Use `git bisect` on a disposable history with Git 2.28+. | The learner identifies the first bad commit, reproduces the failure and explains how an untestable commit affects the answer. |
| [09 · Restartable database migration](../chapters/09-migration/README.md) | Interrupt a migration halfway through a disposable local database, then resume it. | The final records agree with an uninterrupted run and independent receipts. A repeat introduces no missing or duplicate rows. |

All three create disposable inputs and compare observations. Payments tracks calls in order, Git needs good, bad and untestable revisions, and SQLite needs durable rows after a restart. The [shared launcher](../harness_lab/__main__.py) handles selection. Keep the verdicts in the chapters. Extract a shared helper only when the same steps recur and local checks preserve the walkthroughs and verdicts.

## Remaining lessons in the offline collection

All of these [chapters](../README.md#choose-a-problem-like-yours) have a local exercise. The last two help readers weigh costs and decide whether to automate. The economics exercise uses illustrative numbers and lets readers test a different workload.

| Chapter | Question the learner should be able to answer |
| --- | --- |
| 03 · Offline build logs | Which error caused the build to fail, and which messages only followed it? |
| 04 · N+1 queries | Can query count stay bounded as the number of records grows while the response stays correct? |
| 05 · Mutation tests | Which deliberate change to the code slips through the tests, and what assertion catches it? |
| 06 · API compatibility | Which existing caller breaks after a change to the API? |
| 07 · Intermittent bugs | Can a recorded sequence of events reproduce a failure that usually disappears on retry? |
| 08 · Slow function | Does the change improve repeat timings on representative inputs while preserving the answers? |
| 10 · Reconciliation | Can every discrepancy be explained without silently dropping duplicates? |
| 11 · Simulated deployment | Can the simulation detect a bad release and restore the previous state? |
| 12 · Recurring defects | Does a prevention check catch a new instance without rejecting a valid exception? |
| 13 · Economics | How many independent tickets justify the upfront cost under different review and maintenance assumptions? |
| 14 · When to avoid harnesses | When would a one-off fix, a script or human judgement serve the team better? |

## Optional website

**Ready for static hosting under R9.** Open [the field guide](../site/index.html) offline or follow the [preview and release checks](WEBSITE.md). Only the contents of `site/` belong on the host. Publishing to the proposed domain `harnesses.pranman.com` and configuring DNS are separate decisions.

Readers can [review a payment edit](../site/review.html), inspect the [original results](../site/results.html) and [explore the research](../site/research.html). The [cost calculator](../site/costs.html) shows what happens when review costs or ticket frequency change. The [Workbench](../site/workbench.html) pairs each example with a check and a second case to try. Keep measured runs, scripted examples and projections separate, including failures and cases where the costs never cross.

**Exit check for R9** — With networking disabled, the page can replay a bundled, sanitised record and reproduce the published totals. No key, live inference or upload is needed. Each figure links back to its source and assumptions.

## How to deliver each change

Open each follow-up issue when its input, expected outcome and local check can be described, always before implementing the change. Split independent behaviours into separate issues. For example, testing the budget limit and reproducing a cost report are separate jobs.

Include one passing example and one failure the check should catch. Run the check locally on both, then rerun the affected walkthrough. For documentation, inspect the rendered example and check its links. Record the result and any limits on the issue.

Follow [CONTRIBUTING.md](../CONTRIBUTING.md). Reference the issue in each focused commit. Push immediately and verify the remote commit before making the next one.
