# Delivery plan

Start with [the payments ticket](../README.md#try-the-first-ticket). The first milestone gives a new engineer a way to spot an unsafe migration and try a repeatable fix on their own machine. The comparison between agents and programs comes later.

This is proposed work. The [product requirements](PRD.md) define success for R1–R9. Use the [issue tracker](https://github.com/pranman/Harness_v_Agents/issues) for live status.

## Milestone 1 · Run chapter 01 offline

Work through these four issues in order. Keep the first examples small enough to read in a diff.

### [#6](https://github.com/pranman/Harness_v_Agents/issues/6) · Make the old and new payment calls observable

**Depends on** the migration contract in R2. Build a tiny Python project with two versions of a fictional payments library. Record calls in memory. Include old, already migrated and unrelated calls, a known alias, a locally shadowed name and an amount outside the supported contract.

**Done when** the old call for 1,299 pence and the new call for `Decimal("12.99")` produce the same record for one customer and one GBP charge. Five pence becomes exactly `Decimal("0.05")`. Resetting the project restores the original files and an empty record without contacting any service.

### [#7](https://github.com/pranman/Harness_v_Agents/issues/7) · Catch a migration that looks right but charges twice

**Depends on** #6. Write an independent checker for the edited project. Give it a correct patch, a patch that duplicates a charge and one that evaluates a customer lookup twice. Include an unresolved call that needs review.

**Done when** the checker accepts the correct patch, pinpoints each extra side effect and reports the unresolved call separately. Tests also reject a wrong amount, a missed supported call, a change to unrelated code and a non-empty diff on a second pass.

### [#8](https://github.com/pranman/Harness_v_Agents/issues/8) · Write the conventional migration script

**Depends on** #6 and #7. For approach D, have an engineer specify the rules before implementation. Convert supported GBP calls, handle the known alias, manage the `Decimal` import and leave shadowed names alone. Report uncertain cases with a file, line and reason.

Develop the script independently of the experimental model runs and candidate selection. Record the effort and any AI assistance. An AI-assisted teaching script can support the walkthrough. A comparison against human-only engineering requires a separate, independently written, unassisted implementation.

**Done when** the checker passes the supported edits, the out-of-scope call stays unchanged and appears in the review list, and two successive runs produce the same files. The script runs offline without a model.

### [#9](https://github.com/pranman/Harness_v_Agents/issues/9) · Walk through the first migration and a late branch

**Depends on** #6, #7 and #8. Document the tested local steps to prepare a disposable copy, inspect a diff, see the duplicate-charge failure, run D, inspect referrals, add a second branch’s changes and run the unchanged script again.

**Done when** a new reader with no API key and networking disabled can follow the steps from a clean checkout with the documented prerequisites installed. They can explain one safe edit, one failed patch and one referral, then reset and reproduce the exercise. Link the walkthrough from the README.

## Milestone 2 · Prepare a fair comparison

Start after the walkthrough works. Keep this code in chapter 01 until another chapter demonstrates a need for it. Follow R3–R5 and R7.

1. Split development and evaluation by service family. Freeze the evaluation rules, input versions, permitted tools and stopping conditions before revealing fresh tickets.
2. Give each approach clean copies of the same ordered tickets. Record what carries forward. A can save tools. B uses the same model with specialised guidance and checks. The same model builds C. Freeze C and the conventional script D before evaluation. Run both without model access.
3. Test the controls locally with scripted responses. Check that a missing budget, a request above the limit, a read of a withheld answer, an edit to the checker and attempts to call a model from C or D are all blocked. Keep the checker and answers outside the writable project.

**Exit check** — The local rehearsal demonstrates each boundary, records failures and can be repeated from clean inputs. Its records are labelled as rehearsals and excluded from benchmark results.

## Milestone 3 · Measure chapter 01

Start after the rehearsal passes. Use R4–R8 to decide what can be claimed.

- Require explicit opt-in and a spending limit for live OpenAI runs. Check the limit before each request and stop if another call could exceed it. Keep the offline exercise available throughout.
- Compare a large single migration with a sequence of independently arriving tickets. Count a service or a late branch as one ticket. A batch of 1,000 files does not demonstrate 1,000 opportunities for reuse.
- Repeat independent builds and runs. Keep failed builds, timeouts and retries. Report outcomes for each approach on the same tickets and variation across builds. A repair after seeing a failure creates a new version to test on fresh cases.
- Grade behaviour first. Report automatic successes, referrals, failures and unsafe edits with counts and denominators. Compare costs only for approaches that meet the declared quality bar. Include setup, inference, execution, review, repairs and maintenance. Show elapsed time and human effort separately.
- Publish sanitised patches, grades, run settings and a reproducible calculation of cumulative costs. Show which assumptions move the break-even point and whether the curves ever cross within the observed range. Retire published cases from future tests of unseen work.

**Exit check** — A reader can regrade saved patches offline, trace one verdict to the edited code and observed calls, reconstruct its cost and account for every assigned ticket. If paid runs have not been authorised, leave the comparison open.

## Milestone 4 · Test the design on two different jobs

Once chapter 01 has a working offline exercise and a defined comparison, build chapter 02 and then chapter 09. Both can progress while live runs are pending.

| Chapter | Exercise | Evidence to continue |
| --- | --- | --- |
| 02 · Checkout regression | Use `git bisect` on a local history with a known regression. | The learner identifies the first bad commit, reproduces the failure and explains how an untestable commit affects the answer. |
| 09 · Restartable database migration | Interrupt a migration halfway through a disposable local database, then resume it. | The final records agree with an uninterrupted run. A repeat introduces no missing or duplicate rows. |

Compare all three chapters before extracting shared code. Record the duplicated steps and where the chapters differ. Extract one shared helper at a time only when local checks show it preserves the existing walkthroughs and verdicts. Leave task-specific checks in their chapters.

## Later chapters

Choose the next issue from a question the completed exercises leave open. Give each chapter a small offline example, a plausible wrong answer and a check the learner can explain. Defer the two synthesis chapters until there is evidence to discuss.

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

After a reviewed chapter 01 example is available, try a static explanation for the proposed host `harnesses.pranman.com`. Publishing it is a separate decision. The repository remains usable on its own.

Let readers step through the original ticket, edits, checks and late branch. Show the cumulative cost curves beside the replay. Let readers vary the number of tickets and the cost of review, with a table of the underlying values. Label measured runs, scripted examples and projections separately. Show failures and a possible absence of break-even.

**Exit check for R9** — With networking disabled, the page can replay a bundled, sanitised record and reproduce the published totals. No key, live inference or upload is needed. Each figure links back to its source and assumptions.

## How to deliver each change

Open each follow-up issue when its input, expected outcome and local check can be described, always before implementing the change. Split independent behaviours into separate issues. For example, testing the budget limit and reproducing a cost report are separate jobs.

Include one passing example and one failure the check should catch. Run the check locally on both, then rerun the affected walkthrough. For documentation, inspect the rendered example and check its links. Record the result and any limits on the issue.

Follow [CONTRIBUTING.md](../CONTRIBUTING.md). Reference the issue in each focused commit. Push immediately and verify the remote commit before making the next one.
