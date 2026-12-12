# Starting with the repository and the bug report

In the [previous Click comparison](../docs/PUBLIC_CLICK.md) the agent ran
every test group we offered on all 37 turns. It already had a large part
of the review workflow. For [#111](https://github.com/pranman/Harness_v_Agents/issues/111)
I want to know whether a test-first controller changes the tests a model
writes, the repairs it delivers and how often it succeeds at both.

## What the solver sees

Use the same eight historical Click parents and the same three OpenAI
models. These are repeat cases. Prior public exposure, including potential
training exposure, limits generalization. Each assignment starts a fresh
conversation with a [short description of the observed problem](reports.py),
the original repository’s root listing and generic tool instructions.
The solver can search the entire historical tree, read numbered lines and
inspect existing tests. Two JPEGs are represented by size and digest.
No one supplies source locations, curated excerpts, a reproducer from our
check suite, an upstream change or an evaluation response. A report can
contain an example or expected behavior that the reporter described.

Both workflows get the same objective and tools. Submit a module of one
to eight plain Python test functions and a production patch. The solver
can investigate, write, revise, restore or execute artifacts in one call.
It can run its own tests on the original package, on its own current patch
or on both. It can read the repository’s tests but cannot launch pytest.
Only the original tree is searchable. Each turn shows the current artifacts
and the most recent 56,000 characters of tool observations. There are up
to six lookups and 20,000 characters of results per turn. The test module
limit is 12,000 characters. Patches replace up to 32 disjoint ranges against
the original line numbers, with a maximum of 24,000 compact JSON characters.

Tests run in an isolated CPython 3.15.2 WASI guest with standard library
modules and Click. Tests within a module share that interpreter and run
in definition order. Each new test execution has a fresh guest. No model
code runs on the host. Call Click and reach a plain assertion in each test.
Uncaught exceptions count as errors. A solver may explicitly assert on
the outcome of a call that raises. The guest reports status and bounded
diagnostics. A passing guard can still check an irrelevant property. Review
the actual submissions for weak assertions, hardcoding and interference.

## Matched assignment and selection

The [registration](registration.json) pins sources, reports and tree
digests, brief hashes, job order, question and cost limits before any live
request. Run six concurrent lanes with one ledger, two lanes per model.
Each lane gets four tasks with two separate arms per task. Within each lane
each arm runs first twice. Do not share model replies or one arm’s work
with the other. There are **24 pairs, 48 independent conversations** and
at most ten model calls per conversation. Each arm may finish early.

* **Agent.** The model chooses the order of investigation, test writing
  and repair, when to run tests and which tests and patch to submit.
* **Harness.** Ask the model to reproduce the failure and check a nearby
  working case before editing. Automatically execute its suite against the
  parent and any current patch. Once the solver has a patch and its original
  run has at least one assertion failure and one pass with no other statuses,
  freeze that exact suite. It can revise tests before that point. A combined
  test and patch action can meet both conditions in one turn. After locking,
  report any lost checks, track the retained patch and accept a replacement
  only on a strict superset of passing function names. An equal set or
  trade-off keeps the earlier patch. No comparisons across changed suites.
  Remind the model to allow time for a fix from turn five if it still has
  none. Without a lock the latest artifacts still count.

Both models may explicitly finish now or submit if their current tests all
pass on their patch, which also requests that run. Otherwise review continues
until the turn limit. Omitted fields persist. A malformed action consumes
a turn and cannot replace a draft. A failed request ends its branch, with
the last selected work available for grading. Exact repeats of the same
tests and patch within a conversation reuse a local execution. Log each
decision, action, input digest, test run and stop. Freeze both artifacts
even if only one is usable.

This compares two bundles of choices. The harness changes the instruction,
execution schedule, evidence and retention. The independently sampled
conversations introduce additional variation. A win cannot identify a
single cause. These are eight related tasks in one library, with one draw
per condition. They do not support broad model rankings.

## Scoring after the freeze

Record a hash of the decisions before opening the independent grader.
Give every assignment three binary outcomes, with missing work receiving
no credit for that artifact.

1. **Clean reproduction.** At least one authored test fails by assertion
   on the historical parent and passes on the upstream fix. The complete
   suite must pass on that fix with the same test names. All parent outcomes
   must be passes or assertion failures. Report individual reproducers,
   passing guards, false failures, errors and invalid tests separately.
2. **Working repair.** A separate guest runs the same [143 checks across
   the eight tasks](../public_lab/CASES.md). All checks for the assigned
   task must pass, covering correction and preservation. This grade uses
   no authored test code. Both formerly public and withheld groups stay
   invisible during the entire repair process. The stronger contract in
   those checks may exceed what a short report makes obvious.
3. **Joint success.** Both conditions hold and the submitted test suite
   passes on the submitted patch.

For breadth, score clean suites on two [incorrect versions](variants.py)
per bug, derived independently from the upstream fix. One leaves a partial
repair and one breaks preserved behavior. Count a detection only when a
test accepting the upstream fix fails by assertion on the flawed version.
Report counts for both types across all assigned bugs. These 16 examples
are a limited sensitivity check. They do not exhaust possible wrong fixes.

Per model and outcome report both, agent-only, harness-only and neither.
Use exact empirical paired bootstrap 95% intervals for the harness minus
agent difference in percentage points. Ties can give degenerate intervals.
Keep every attempted and unstarted assignment in the denominator. Report
coverage and failures even if collection is incomplete. Do not replace
cases or change the protocol after starting.

## Cost and collection

Use the same [standard OpenAI text rates](https://developers.openai.com/api/docs/pricing)
as the preceding study, checked on 12 December 2026. Rates in USD per million
tokens follow.

| Model | Input | Cached input | 30-minute cache write | Output |
| --- | ---: | ---: | ---: | ---: |
| gpt-6-luna | 0.10 | 0.01 | 0.125 | 0.50 |
| gpt-6.1-terra | 1 | 0.05 | 1.25 | 5 |
| gpt-6.2-sol | 2 | 0.10 | 2.50 | 10 |

Use standard service, low reasoning, no stored conversation, no hosted tools,
JSON object responses, a 6,144-token output allowance including reasoning
and a 180-second socket timeout. Use up to five practice turns on the
separate help-hint case for each model. Luna and Sol use the agent workflow,
Terra uses the harness. Practice must exercise each model’s action format
and both guest targets within at least one turn. No correctness threshold.
Rebuild and verify the practice transcripts before evaluation.

The campaign limit is USD 45 including practice, failures and outstanding
reservations. Earlier work conservatively accounts for USD 10.244499650
of USD 100. The [journaled meter](meter.py) durably reserves each request
before sending. It reserves 1,050,000 input tokens at double the cache
write price and the output allowance at 1.5 times the output price with
a 10% premium on both. Settle against actual usage. Missing usage keeps
the full reserve and leaves total standard cost unknown. HTTP 400, 401,
403 or 404, settings mismatches or insufficient allowance stop new calls.
HTTP 429 delays new starts. Independent branches continue after an isolated
failure within the cap. No retries or automatic restart. Preserve interrupted
journals. Separate practice from evaluation. Report tokens, estimated cost,
request durations, guest time including queueing and concurrent wall time.
Time and compute outside collection are excluded from inference spend.

## Reproduction

From the repository root, `python -m blind_lab verify` reconstructs the
choices, scores and charges using only the archived observations and the
standard library. To execute the submissions again, install
`wasmtime==51.0.0`, run `python -m public_lab.runtime --fetch` and
`python -m blind_lab.repository --fetch` once, or supply a local full
Click clone with `--repo PATH` instead of the second fetch. Then
`python -m blind_lab rerun` checks repository lookups, prompts, local
test executions, grades and totals. The two offline execution commands
use up to three local workers. No model key is needed for replay.

The collection sequence under `python -m blind_lab` is `register`,
`check`, `practice`, `live` and offline `grade`. Only the two collection
commands accept `--allow-paid --budget-usd 45`. They require the ignored
local credential setup and python-dotenv. Private journals remain under
`.study-local/blind-trial`. An existing evaluation ledger or published
record blocks further paid collection. Publish only reviewed structured
artifacts. Never execute submitted code in the host interpreter.
