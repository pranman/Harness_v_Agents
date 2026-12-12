# Harness v Agents · Product requirements

**Live studies and historical replay** · [Original brief](https://github.com/pranman/Harness_v_Agents/issues/4) · [Project overview](../README.md) · [Delivery plan](PLAN.md)

## The decision

A team has migrated one checkout service to a new payments SDK. Three more
services need the same change. Next month, an old branch might bring the old
API back. Should the team give each ticket to an agent, improve the way the
agent works, or invest in a migration tool?

> If an AI agent can solve a problem, can it also write a program that solves every subsequent instance of that problem without needing the AI agent again?
>
> At what point does the investment in building that program become worthwhile?

“Every” is the ambition. A successful experiment can establish how often a
particular program worked on fresh examples within a stated scope. A single
in-scope failure disproves perfect coverage for that version.

## Who this is for

| Reader | What they should be able to do |
| --- | --- |
| Junior engineer | Run a small ticket offline, predict which calls should change, read the diff and explain why one call needs review. |
| Practising engineer | Compare options for a recurring ticket, change the expected workload and cost assumptions, and decide when to invest. |
| Contributor | Add a new failure case, reproduce a published grade and challenge a conclusion using the same rules. |

The product is a public teaching repository. Its goals are to make the
engineering choices visible, measure their consequences and show when the
evidence is too weak to recommend one. Production payment processing, a
general-purpose agent platform and a model leaderboard are outside scope.
The original four-way comparison covers one fictional Python SDK migration.
The [first build-log trial](BUILD_LOGS.md) tests which records a model
receives first. The [follow-up](BUILD_CONFIRMATION.md) asks what work
remains for a model when code traces dependencies and handles familiar
diagnostics. The [Click replay](../chapters/15-click/README.md)
uses public releases to check behaviour over time. Each has a different
success condition.

## Evidence for each requirement

The [live pilot](../results/chapter-01-live.json) assigned 24 held-out
fictional services to four approaches twice, for 192 assignments. All four
met the declared minimum of 80% automatic completion and zero unsafe edits.
A, C and D each finished 42 of 48 automatically. A missed six required
referrals. C and D each referred six assignments correctly. The [study
report](STUDY.md) explains why this limited sample leaves the comparison
inconclusive.

The separate [scripted rehearsal](../results/chapter-01.json) covers 72
assignments with no paid calls. It supplies public patches for practising
independent grading. The live studies publish aggregate figures only.

On 48 synthetic builds, the dependency trace led to 32 exact decisions
against eight for the error list. The [first build-log study](BUILD_LOGS.md)
met its reliability threshold for that comparison. The fixed script
scored 37. Neither model approach met the quality bar for comparing cost.

On [60 fresh synthetic builds](../results/chapter-03-confirmation.json),
a bounded agent chose the trace every time. It got 55 decisions right
in 122 model calls. The specialist harness got all 60 right in 12 calls.
Both totals include 12 correct referrals. The gap fell short of the
10-point reliability requirement. Estimated model spending per correct
diagnosis fell 97.2%, clearing a secondary test added after practice
and before evaluation. The [public checks](../tests/test_confirmation_totals.py)
reconstruct the reliability interval. Overall costs remain unknown.
The payments comparison and its acceptance checks below are unchanged.

| Requirement | What a reader can verify | Limits |
| --- | --- | --- |
| R1 · Offline lesson | Run `python -m harness_lab 01` or [edit the practice files](../chapters/01-payments/README.md). | The first 14 [chapters](../README.md#choose-a-problem-like-yours) use fictional inputs. Chapter 15 opens an offline brief. A full replay executes historical Click code. |
| R2 · Contract | Compare the [supported forms](../chapters/01-payments/contract.md) with the [recorded effects](../harness_lab/payments/sdk.py). | Ambiguous payment calls need review. Known unrelated calls stay untouched. |
| R3 · Four approaches | Inspect [how choices are made](../harness_lab/study/decisions.py) and [what each arm reuses](../harness_lab/study/runner.py). | The [conventional script](../chapters/01-payments/contract.md#inspect-d-on-one-file) was AI-assisted. Human-only effort is unknown. |
| R4 · Fresh tickets | Check the [workload and stopping rules](../harness_lab/study/protocol.py) and [service family checks](../harness_lab/study/heldout.py). | The 192 pilot assignments cover only 24 distinct services. Both samples are retired. |
| R5 · Grading | Follow the [checker](../harness_lab/payments/check.py), [ticket verdicts](../harness_lab/study/grading.py) and [paired analysis](../harness_lab/study/analysis.py). | The live report gives counts by run. The public data cannot reproduce the service-level uncertainty estimates. |
| R6 · Cost | Compare build and ticket model calls in the [pilot](../results/chapter-01-live.json), then vary [review time and frequency](../chapters/13-economics/README.md). | Total engineering, review and maintenance costs remain unknown. The [forecast](../harness_lab/study/forecast.py) uses illustrative prices. |
| R7 · Controls | Inspect the [bounded rule language](../harness_lab/study/program.py) and [spending checks](../tests/test_study_provider.py). | Candidates can declare rewrite rules only. Arbitrary generated Python would require separate isolation. |
| R8 · Reproduction | [Check the pilot arithmetic](../tests/test_study_live_totals.py) or [regrade the scripted patches](STUDY.md#find-the-double-charge). | Partly met. Readers cannot independently regrade the 192 live assignments from aggregates. |
| R9 · Static guide | Open [the guide](../site/index.html) locally and follow the [release checks](WEBSITE.md). | Hosting and DNS are separate decisions. |

## R1 · Make the first lesson work offline

From a clean checkout with the documented prerequisites, a reader must be
able to run the example locally without credentials, network access or paid
inference. Show the ticket, starting code, proposed patch, checks and review
decisions together. Let the reader change a call and rerun the checks.

Include a correct edit, a plausible but unsafe edit that the checks catch,
and a case left for a person. Label teaching examples, recorded runs and
live runs distinctly. A replay tests the saved output. It cannot establish
that the agent would produce that output again.

## R2 · Define what a correct migration means

The fictional v1 SDK takes an integer number of pence. Version 2 takes an
exact decimal number of pounds and named arguments.

```python
# Before
payments.charge(customer, 1299, "GBP")

# After
from decimal import Decimal

payments.create_charge(customer_id=customer, amount=Decimal("12.99"), currency="GBP")
```

The contract concerns behaviour. Equivalent safe code is acceptable.

| Situation | Required behaviour |
| --- | --- |
| A known SDK call, including an unambiguous import alias | Migrate it. Preserve the customer, currency and exact amount, including one penny and whole pounds. Avoid floating-point conversion. |
| A local object named `payments`, another library's `charge`, a string or a comment | Leave it alone. Resolve what a name refers to before changing it. |
| Arguments with side effects | Preserve evaluation order and evaluate each expression once. Flag the call if this cannot be guaranteed. |
| An ambiguous target or an amount or currency outside the published contract | Leave it unchanged and report its location and the reason for review. |
| An already migrated service | Make no further edits. A second application of a successful migration must produce an empty diff. |

Publish the supported forms and the cases that require review before
evaluation. Use a fake SDK that records calls so a reader can see, for
example, whether a harmless-looking edit charged the customer twice.

## R3 · Compare four ways to do the work

A **harness** is the software around a model that supplies context, runs
tools and decides how to check progress. The key distinction for the reader
is when each approach needs the model.

| Arm | How it works | Model use on fresh tickets |
| --- | --- | --- |
| A · General | A general coding agent handles each ticket. It may save and reuse tools it writes. | Allowed. Record actual use, including tickets solved entirely by a saved tool. |
| B · Specialised | The same model works with a migration-specific harness that can guide discovery, editing and validation. | Allowed. Record the extra work of building the harness. |
| C · Frozen | An agent writes a reusable program during development. Fix its code, rules and dependencies before testing. | Zero model calls, local or remote. |
| D · Conventional | An engineer specifies the rules up front. Implement the script independently of C, using the same development examples and no model-driven search for candidate programs. Freeze it as for C. | Zero model calls. |

Record who specified D, who implemented it, any development assistance and
the actual time and cost of that work. The offline lesson may use a clearly
labelled AI-assisted script. Only a separate, independently written,
unassisted implementation can support claims about human-only performance
or cost.

Keep a record of what each arm carries from one ticket to the next. If A
builds a tool as good as C, that is a useful finding. If D wins, show the
human effort it took to get there.

## R4 · Test the next ticket fairly

- Count **one independently arriving service or late branch as one ticket**.
  A hundred files in one checkout measure scale. They do not represent a
  hundred opportunities to reuse the tool. Report file and call counts separately.
- Give all arms the same specification, development examples, visible checks
  and ordered fresh tickets in separate clean workspaces. Use the same model
  version for A, B and the build of C. Declare tool access, resource limits,
  stopping rules and permitted human help before running.
- Separate development and evaluation by service family so near-copies cannot
  cross the split. Fix the builds, selection rule and evaluation protocol
  before revealing fresh cases. Keep expected answers and hidden checks out
  of every solver workspace. Withhold grading feedback until the run ends.
- Preserve every build attempt, failure, timeout and retry. Repeat independent
  builds and runs so readers can distinguish a lucky build from reliable reuse.
  A repair after seeing a failure starts a new version and needs fresh cases.

## R5 · Grade safety and coverage independently

An independent grader checks the patch against the contract, runs the
service tests with the fake SDK, compares observable effects, checks
unrelated code and applies the migration again. A solver cannot change
the grader or declare itself successful.

Report fully automated completions, safe referrals for review, failures and
unsafe edits separately. An incorrect edit remains unsafe even if the tool
also requests review. Count missed in-scope edits and unnecessary referrals.
Show human-assisted completions separately from the automatic result.

Publish counts and denominators across all assigned tickets, paired
differences on the same tickets, variation across builds and uncertainty
at the service level. For small samples, show individual outcomes and say
when a difference is inconclusive. A cheap run that silently changes a
payment cannot qualify as a safe recommendation.

## R6 · Show when the investment pays off

Before testing, declare the workload, quality bar, resource limits and
what difference would matter in practice. Compare the same held-out tickets.

| Claim | Decision rule |
| --- | --- |
| Faster | At matched quality, less end-to-end elapsed time for the workload, including setup, failed attempts, review and repair. |
| Cheaper | At matched quality, lower total cost divided by the number of successfully completed tickets. Include the cost of failures. With zero successes the ratio is undefined and the approach cannot win on cost. |
| More reliable | Under matched limits, a higher fraction of all assigned tickets completed safely without human help. Referrals, failures and unsafe edits remain in the denominator. |

Report observed differences even when small. Claim a win only when the
evidence clears the declared threshold after accounting for uncertainty.
Otherwise label the comparison inconclusive.

For each arm, let readers inspect and change the assumptions behind

```text
total cost through ticket N = initial investment
                            + sum of execution, review, repair and maintenance costs through N
```

Include setup, failed builds, selection and debugging in the investment.
Record later tool building when it happens. Keep model charges, computing
costs, human minutes and elapsed time visible. State prices, dates and the
hourly rate used to convert labour to money. Missing costs stay unknown.

Compare approaches that meet the same declared quality bar. Show the first
ticket where cumulative cost catches up with each alternative and whether
the saving lasts. If costs never cross in the observed workload, say so.
Label forecasts separately and show how a change in review time, ticket
frequency or maintenance alters the decision.

## R7 · Keep execution local and spending deliberate

Run checks locally. Do not use GitHub Actions. Execute candidate code in
disposable, resource-limited workspaces without secrets or network access.
Use fictional data only. Enforce and record the absence of model access
for C and D during evaluation.

Live OpenAI inference requires explicit opt-in and a user-set spending
limit. Keep credentials outside candidate workspaces and public records.
The runner must refuse to start without a budget and stop before a call
could exceed the remaining allowance. An offline run must never fall back
to a paid call.

## R8 · Make results inspectable

Publish a sanitised record linking each claim to the ticket set, source and
tool versions, model settings, budgets, attempts, patches, grades, timings
and cost assumptions. Include instructions for regrading saved patches
offline. Remove secrets and identifying data before publication. Retire
published test cases from future claims about unseen work.

Publish negative and inconclusive results alongside successes. Clearly
mark missing comparisons. Illustrative numbers and fixtures must never
appear as measured results.

## R9 · Keep the optional site small

The static companion presents the ticket, a readable diff, outcomes and a
cost comparison. Keep each result linked to its versioned evidence and the
local walkthrough. Distinguish teaching examples, scripted records, live
trials and cost projections. The site must work without accounts, API keys
or live inference. Publishing to the proposed host `harnesses.pranman.com`
is a separate release decision.

## How we know the product works

- A new reader can complete the offline lesson, identify an unsafe edit
  and explain why a referral is different from an automatic fix.
- A reviewer can reproduce grades from saved patches, verify zero model
  use for frozen execution and account for every assigned ticket and attempt.
- A practising engineer can trace the cost comparison to its inputs,
  change a workload assumption and explain why the recommendation changes
  or stays the same.
- A complete four-way report meets these checks even when the frozen
  program loses or the evidence supports no winner.
