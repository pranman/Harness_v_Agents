# Can a review loop rescue a Click patch?

For [#107](https://github.com/pranman/Harness_v_Agents/issues/107) the unit of
comparison is a **bug and model pair**. The earlier delivery quotes left
little room for a second attempt. Here a proposal edits real Python files,
and callers exercise the edited package inside WebAssembly. A tie, a loss
or another ceiling is a result worth reporting.

## What the solver sees

[Eight Click changes and one separate practice case](CASES.md) come from
real upstream history. All three models get the same eight cases. Each starts
with a fresh conversation, a written behavior contract, a failing reproduction,
selected numbered excerpts and a list of files. The excerpts give substantial
localization help. The task measures repair once someone has narrowed the
search. It does not test issue discovery or navigating an unrestricted checkout.
The model can request literal searches and line ranges across all original
Click Python files in the snapshot. There are up to three lookups per turn,
160 lines per range and 8,000 characters per result.

The model returns a JSON action with up to 32 simultaneous edits against
the original source, or selects an earlier turn to try its patch again.
The serialized edit list has a 24,000 character limit. Both arms can run the
same public groups. They cover the reproduction, neighboring cases and
preservation. Tests cost no extra model turn. Neither arm can see later
commits, the solution, reference observations outside public feedback,
the held-out inputs or any other assignment. The host keeps credentials
and expected outputs outside the guest. There are no hosted tools.

## What changes after the first proposal

Each model proposes **one shared initial patch** per bug. The same response,
including any failure, starts both arms. Each arm gets up to three more
calls. A pair shares identical prompts and caches identical edit lists with
the same ordered suite selection. The first prompt illustrates all three
checks. This makes choosing full coverage easy.

* **Agent.** The model chooses any subset of checks, including all or none.
  It receives each requested outcome and the input, expected result and
  observed result of failures. It can submit immediately, finish on a pass
  of a nonempty requested set, or request another review even after a pass.
  Its last patch choice stands, including an explicit return to an earlier
  patch.
* **Harness.** The controller runs every public check on every patch. It
  groups counterexamples by behavior, tracks which previously passing checks
  now fail, records new successes and names the retained turn. The first
  patch becomes the incumbent. A later patch replaces it only if it passes
  every previously passing check and at least one additional check. Ties
  and trade-offs keep the incumbent. Full public success ends the review.
  Otherwise the next turn sees the evidence, even after an attempted early
  submission. The retained patch stands at the limit.

An invalid action uses one turn and gets a generic correction prompt. It
cannot replace a prior selection. Invalid edits fail execution checks.
On a failed request the branch stops and keeps any prior selection. An arm
without a selection receives no credit. Both arms see the same source,
can request identical tests and have the same model-call ceiling. Their
post-initial prompts can differ even on the same failures. This design tests
the combination of coverage, feedback, stopping and retention. It cannot
isolate which component caused a difference. Independent later generations
also introduce sampling noise.

## Freeze, measure and replay

[The registration](registration.json) records normalized source and task
digests, original public outcomes, brief hashes, settings, rates, limits and
the exact order. Three lanes run concurrently, one per model. Each follows
a rotated case order. Each arm starts four pairs per lane. Do not replace
cases, retune settings or retry requests after collection begins.

Freeze all decisions, canonical actions, public results, timings and bills
before grading. The primary outcome is **complete acceptance** of the
selected patch. It must pass every public check and both unseen groups,
correction and preservation. A fresh guest executes the complete test set
once per distinct task and edit list after freeze. Record a bit per check.
Also score the untouched source, shared first attempt and last attempt.
The untouched source must fail every correction and pass every guard. The
upstream fixed revisions must pass all checks in the separate controls.
All eight assignments stay in each model’s denominator. Mark interrupted
work and failed requests explicitly. A partial collection cannot establish
a model ranking.

Report both-pass, agent-only, harness-only and neither counts by model.
Report gains and losses from the first attempt, including solved revisions
discarded and regressions avoided by retaining an earlier patch. Give the
exact empirical paired bootstrap 95% interval for harness minus agent in
percentage points. It can collapse on ties. These eight selected issues
include related parts of one library. They may have been seen in training.
The 24 pairs are not 24 independent bugs. Passing a bounded set of authored
callers says little about untested behavior, patch quality or acceptance by
maintainers. This is a descriptive comparison.

## Calls and accounting

Use the OpenAI Responses API with standard service, low reasoning effort,
no stored conversation, JSON object output and 6,144 output tokens including
reasoning. The socket timeout is 180 seconds. These are [standard rates on
12 December 2026](https://developers.openai.com/api/docs/pricing) in USD per
million tokens.

| Model | Input | Cached | 30-minute write | Output |
| --- | ---: | ---: | ---: | ---: |
| gpt-6-luna | 0.10 | 0.01 | 0.125 | 0.50 |
| gpt-6.1-terra | 1 | 0.05 | 1.25 | 5 |
| gpt-6.2-sol | 2 | 0.10 | 2.50 | 10 |

One locked ledger per phase reserves the entire 1,050,000-token context
at twice the write rate and the output allowance at 1.5 times the output
rate, both with a further 10% allowance. A durable reservation precedes
each request. Settlement uses provider token counts. Missing usage keeps
the full reserve and leaves the standard cost unknown. A transport failure
does not replace the case or prevent unrelated pairs from running within
the budget. Settings mismatches, HTTP 400, 401, 403 or 404, or insufficient
allowance stop new requests. HTTP 429 delays subsequent starts. No retries.
A crash leaves the journal in place and blocks a restart.

The campaign cap is USD 35 including three unscored practice calls and up
to 168 evaluation calls. Previous work accounts for a conservative
USD 9.352991725 of the project’s USD 100 allowance. Practice uses only the
separate help-hint ticket. Each model must return a parseable edit action
before evaluation. There is no correctness threshold for practice.

Physical totals count requests once and split practice from evaluation.
Standalone arm totals charge shared calls to each arm in full and reuse
measured durations for identical checks. Do not add arm totals to estimate
spend. Request times include ledger waits. Guest timings include any wait
for a serialized guest. Evaluation wall time covers collection, excluding
setup, practice and subsequent grading. Prices are estimates from usage.
Neither engineering time nor local compute has been priced.

## How to check the evidence

From the repository root, `python -m public_lab verify` recomputes
assignments, decisions, reservations, scores, intervals and totals from the
published observations with standard-library Python. It does not run model
patches. For an execution replay, first prepare the [pinned Click and WASI
inputs](CASES.md), then run `python -m public_lab rerun`. This checks
the prompts, runs the public tests and independently recomputes all masks
inside fresh guests. Neither replay uses an API key.

The original sequence was `register`, `check`, `practice`, `live`,
`grade`, `verify`, `rerun` under `python -m public_lab`. Only the two
collection phases accept `--allow-paid --budget-usd 35`. They also require
the ignored local credential setup and python-dotenv. An existing published
record blocks payment. The private folder is `.study-local/public-trial`.
Publish only reviewed canonical actions and sanitized evidence. Never run
patch text in the host interpreter.
