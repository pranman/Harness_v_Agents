# Comparing two ways to check an adapter

This is the protocol for [#100](https://github.com/pranman/Harness_v_Agents/issues/100).
I want to know whether running a set of compatibility checks automatically
changes the number of working adapters I get. I’m also interested in what
happens when a second attempt fixes one problem and introduces another.

## Cases and order

I’ll use 12 fresh fictional changes to a delivery quote, three from each
of four pricing families in [the task generator](compat.py). The same 12
go to Luna, Terra and Sol. The practice ticket has a separate specification.
Each ticket includes five existing examples. The solver only receives the
contract, those examples, its own proposals and public feedback. It can
submit a bounded JSON expression. It cannot execute Python or use the
network, see the checker or access another ticket.

Before the evaluation I’ll record the source, ordered sample and held-out
call digests and the public seed. A separate random seed sets the held-out
calls. I’ll disclose that seed with the frozen record. The 12 cases are
shuffled and the six permutations of model order each occur twice. Each
model starts with each repair policy six times. Requests run serially.
No tuning or replacement cases after the first evaluation request.

## Three outcomes from the same initial answer

- **First** is the initial plan, before any feedback. This is a one-call
  comparison with no repair opportunity.
- **Optional** runs eight extra public checks when the model requests them.
  Each proposal includes a boolean `probe` choice. Asking consumes no
  additional turn.
- **Automatic** runs the same checks on every valid plan, whatever the
  model chose. The prompt and the choice field are identical.

The five original checks always run on a valid adapter. A failure returns the first public
mismatch in the same order in both arms. A probe is informative here if
the five examples pass but the extra suite finds a failure. Each suite
contains witnesses for deliberately faulty adapters. Each witness has to
pass on a correct example and fail on the intended defect. The supplied
correct plan encodes the reference contract directly, so I use it to
test the checks and exclude it from the solver comparison.

Each arm can make three calls including the first. Stop on a public pass,
submission after declining extra checks and passing the originals, a
repeated failing plan, a failed provider call or the turn limit. A malformed
submission gets a generic validation error and can be replaced within the
same limit. An invalid submission at the limit fails. Each fresh prompt
contains the ticket, earlier canonical proposals and the first failure
from each. When both branches have identical prompts for the same ticket
and model they use **the same response**, including failures. The physical
ledger counts it once. Each arm’s standalone usage includes the shared
calls in full. Its elapsed time sums those request durations including
controller waits and journal writes. Wall time covers physical collection
and local checks, excluding practice, preparation and grading. Local suite
counts refer to decisions in each branch.

**Primary comparison.** Compare the last submission in each policy on
the same ticket and model. This measures the two policies as assigned.
People cannot infer the effect of a probe from comparing the cases where
the model volunteered to run one with the cases where it didn’t.

**Separate selection comparison.** For each trajectory run a further
public verification on every valid submission. Retain the first valid
one. Replace it only if the new plan passes every check the incumbent
passed and at least one more. Retain the incumbent on a tie, regression
or invalid submission. This selection happens after proposal generation.
It gives neither branch feedback. It costs extra local checks and no model
calls. Record each switch and rejection. Compare the retained candidate
with the last submission on the very same sequence. Report both blocked
regressions and useful changes rejected. There is no selection using
held-out scores.

## Acceptance and uncertainty

Freeze all answers and choices before grading any. Preservation requires
the five originals plus 40 fresh calls with the new option absent or
false. Feature acceptance requires 20 fresh calls with the option enabled.
The independent price calculation and the interpreter must agree on the
integer result for every call. A binding error, runtime error or wrong
type fails that check. **Complete acceptance** requires both groups.

Report all 12 assignments per model, including invalid answers, failures
and technical stops. An unstarted assignment gets no credit. A failed
request is a failed last submission. Retention can still keep an earlier
valid plan. If collection stops before all requested calls, mark the
whole study incomplete. Report the paired counts and gains and losses
against the initial answer. Show the exact empirical 95% paired bootstrap
interval for automatic minus optional percentage points. It can collapse
to zero on all ties. There are 12 tasks shared across models and one
sampled trajectory per condition. These are descriptive comparisons.
I won’t claim superiority, reliability on other tasks or savings in total
cost or engineering time.

## Limits and records

The three OpenAI Responses IDs are `gpt-6-luna`, `gpt-6.1-terra` and
`gpt-6.2-sol`. All use standard service, low reasoning effort, no stored
conversation or hosted tools, a 45-second socket timeout and 1,024 output
tokens including reasoning per call. The existing [meter](../harness_lab/matrix/meter.py)
also limits final text to 1,024 characters. The [standard rates](https://developers.openai.com/api/docs/pricing)
on 12 December 2026 in USD per million tokens are as follows.

| Model | Ordinary input | Cached input | 30-minute write | Output |
| --- | ---: | ---: | ---: | ---: |
| Luna | 0.10 | 0.01 | 0.125 | 0.50 |
| Terra | 1 | 0.05 | 1.25 | 5 |
| Sol | 2 | 0.10 | 2.50 | 10 |

A single USD 15 ceiling includes three separate unscored practice requests.
The 36 model and ticket pairs have at most five requests apiece after
sharing the first proposal. In this protocol later prompts coincide until
one policy stops, bringing the maximum down to three physical requests
per pair, or 108 for evaluation. There are no transport retries. The
previous conservative allowance used was USD 3.438721825 under a USD 100
aggregate cap. Before contacting the provider, the ledger durably reserves
the entire 1,050,000-token context at twice the write rate and the output
limit at 1.5 times the output rate, with 10% extra on both. It settles
against metered usage. Exhausted allowance, settings or account errors
and missing usage stop new calls. An unmetered attempt retains its full
reserve and leaves the total standard estimate unknown. Interrupted
journals stay in place. No automatic restart or replacement.

The CLI defaults to the offline example. Only `practice` and `live`
accept `--allow-paid --budget-usd 15`. Both require explicit opt-in, the
same ceiling, the existing private credential setup and `python-dotenv`.
An unsuccessful practice schema check blocks evaluation. The separate
`prepare` step fixes the sample. Run `check` to verify the digests, then
`grade` only after the live command has finished and the freeze hash is
recorded. The ignored `.study-local/repair` folder holds the run journals.
Only a reviewed record of validated canonical plans, choices, usage,
timings and grades may be published. The offline `verify` command replays
the public record and recomputes the totals. I’ll retire the sample after
this run.
