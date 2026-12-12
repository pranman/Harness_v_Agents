# Can the migration tool handle the next branch?

[Try the payment change](../chapters/01-payments/README.md) · [Live totals](../results/chapter-01-live.json) · [Rehearse offline](#scripted-rehearsal) · [Read the protocol](../harness_lab/study/protocol.py)

## Live pilot

**12 December 2026 · 24 synthetic services · inconclusive.** The general
controller A wrote a tool on the first ticket in each repeat and saved
it. Just **two model calls** covered 48 assignments. That matched the
frozen program C on automatic completions. The difference emerged on the
six assignments that needed review. C and D flagged all six. A left the
uncertain work without the required referral, so those assignments failed.

| Arm | Automatic in each repeat | Automatic | Review | Failure | Unsafe | Model calls |
| --- | --- | --- | --- | --- | --- | --- |
| A · General | 21, 21 | 42/48 | 0 | 6 | 0 | 2 on tickets |
| B · Specialised | 20, 19 | 39/48 | 1 | 8 | 0 | 64 on tickets |
| C · Frozen | 21, 21 | 42/48 | 6 | 0 | 0 | 4 during builds |
| D · Conventional | 21, 21 | 42/48 | 6 | 0 | 0 | 0 |

An independent custodian [committed to the sample](https://github.com/pranman/Harness_v_Agents/issues/38#issuecomment-7639859982)
before evaluation. The [final source freeze](https://github.com/pranman/Harness_v_Agents/issues/38#issuecomment-7640069742)
records the three pre-trial QA fixes. The sample used a separate random
seed, stratified service sizes, random ordering and controls against
repeated shapes. Each repeat assigned the same 53 files and 298 call
sites across 24 services. All services needed at least one rewrite.
Three also required review. The 192 assignments represent 24 distinct
experimental units. These cases are retired from future unseen tests.

The standard OpenAI Responses model was `gpt-6-luna` with reasoning off
and a 1,024-token output limit. A, B and the build of C wrote ordered
rules for the [bounded interpreter](../harness_lab/study/program.py).
The interpreter supplies parsing and precise decimal formatting. These
results concern that constrained task. They cannot establish how well
a general coding agent would work on production services. D was written
with AI assistance. It provides no unassisted human baseline.

B made a decision on every ticket. Its 64 attempts included 22 rejected
attempts. Across both repeats, B missed 44 supported calls and five
required referrals. Those counts can overlap on one ticket. C used two
independent builds, with four attempts including two rejections. Neither
C nor D used a model during ticket execution. Human reviewers completed
none of the referrals.

### What clears the bar?

All four arms reached the predeclared minimum of 80% automatic completion
and zero observed unsafe changes across their 48 assignments. That bar
allows missed referrals. It also cannot rule out unsafe changes on future
work. A team that requires every referral should make that an explicit
condition before its own trial.

B completed 81.25% automatically against C's 87.5%. The paired difference
for B minus C was −6.25 percentage points. Its descriptive 95% interval,
resampling whole services with both repeats together, ran from −16.67
to 0. This falls short of demonstrating a ten-point advantage. A, C and
D agreed on which services finished automatically. A zero-width interval
on those observed differences gives no guarantee about other services.
Changing the mix of ambiguous calls may change the apparent ranking.

### What did the pilot cost?

The complete run took **76.39 seconds** including grading and analysis.
This table separates time spent requesting and selecting rules from
applying them twice and grading. It excludes earlier engineering effort
and later human work.

| Arm | Build decisions (s) | Ticket decisions (s) | Execution (ms) | Grading (ms) | Estimated model USD |
| --- | --- | --- | --- | --- | --- |
| A | 0 | 1.817 | 23.1 | 112.2 | 0.00018130 |
| B | 0 | 67.472 | 20.4 | 114.1 | 0.00629504 |
| C | 6.435 | 0 | 21.1 | 112.8 | 0.00029000 |
| D | 0 | 0 | 64.5 | 110.1 | 0 |

The 70 pilot calls used 48,288 input tokens and 4,029 output tokens.
At the [published standard text rates](https://developers.openai.com/api/docs/models/gpt-6-luna)
the estimate is USD 0.00676634, including retries. The calculation treats
1,184 cached reads and 1,184 cache writes as separate input categories.
The conservative token allowance charged to the runner's ledger was
USD 0.016603125. Both numbers exclude the separate development preflight.
Provider billing, compute, maintenance and engineering, review and repair
time remain unverified. There is no measured total cost per success,
break-even point or demonstrated speed or cost winner.

### Check the public totals

From the repository root, use Python 3.11 or newer. This command is offline.

```sh
python -m unittest discover -s tests -p test_study_live_totals.py
```

The [published pilot report](https://github.com/pranman/Harness_v_Agents/blob/348e037f07840742be1a8c21495c158cf5bd8ee1/results/chapter-01-live.json)
contains **aggregates only**. The [checks](../tests/test_study_live_totals.py)
recompute the digest, outcome totals, completion differences, call counts
and rate estimates. One unit in `standard_estimate_nanos` represents one
billionth of a US dollar. The report's canonical SHA-256 is
`53cdcc2c273016d2bc875e579704e0bab9786f702f8c94faf962f496a0f0e18a`.

All 192 live assignments were regraded offline against the retained
private record. The public report omits individual inputs, programs,
attempts and patches. Readers cannot independently reconstruct the live
grades or bootstrap intervals from the totals. The public live pilot
therefore only partially meets [R8](PRD.md). The scripted rehearsal below
provides the complete patch-by-patch exercise.

## Scripted rehearsal

[Inspect the scripted record](../results/chapter-01.json)

**Scripted rehearsal · 12 December 2026 · inconclusive.** We ran four
controllers on the same fictional payments work. Scripts supplied every
candidate decision. We measured local execution and checked the resulting
files. Nobody asked a model to solve these tickets. Keep these examples
separate from the live pilot above.

## Find the double charge

Use Python 3.11 or newer from the repository root. All commands in this
section work offline with the standard library.

```sh
python -m harness_lab.study verify results/chapter-01.json
python -m harness_lab.study report results/chapter-01.json
```

Expect `Verified 72 assignments offline (rehearsal).` The verifier rebuilds
the assignments, prompts, selected tools, both passes, grades and totals.
It also checks each distinct saved patch directly against the fake SDK.
To inspect one failure, paste this into a Python prompt.

```python
import json
from pathlib import Path

record = json.loads(Path("results/chapter-01.json").read_text(encoding="utf-8"))
row = record["rows"][40]
patch = record["patches"][row["patches"][0]]
print(row["ticket"], row["arm"], row["repeat"], row["grade"])
print(patch["before"], patch["after"], sep="\n")
print(patch["verdict"]["before"], patch["verdict"]["after"], sep="\n")
print(patch["verdict"]["errors"])
```

The result is `harbour A 2 unsafe`. A one-penny payment made one customer
lookup. The edit made two lookups and charged twice. Its second pass was
clean. That makes the check for repeated edits useful but insufficient.
Try `rows[15]` instead. D refers the unknown amount in `station` to a person
and safely converts the other charge. A referral can be the right answer.

## Count tickets before comparing arms

One checkout containing 1,000 files is **one** opportunity to use a tool.
The batch uses ten templates repeated 100 times. Eight further services
arrive one by one, including a late branch. Each repeat therefore has nine
tickets, 1,009 files and 2,015 call sites, counting already migrated and
unrelated calls. All four arms receive those files in the same order in
each of two repeats. The batch stresses scale. The later tickets probe reuse.
These are constructed exercises with limited variety.

| Scripted controller | Automatic in each repeat | Automatic | Review | Failure | Unsafe | Assigned |
| --- | --- | --- | --- | --- | --- | --- |
| A · General | 6, 5 | 11 | 6 | 0 | 1 | 18 |
| B · Specialised | 6, 6 | 12 | 4 | 1 | 1 | 18 |
| C · Frozen | 3, 6 | 9 | 6 | 3 | 0 | 18 |
| D · Conventional | 6, 6 | 12 | 6 | 0 | 0 | 18 |

The contract requires a reviewer for `station` (a variable amount),
`donation` (EUR) and `studio` (an ambiguous receiver). At most **6 of 9**
tickets can finish automatically. Our declared requirement of 80% automatic
completion across all assignments with zero unsafe edits is unattainable
here. We retain the denominator. Counting only eligible tickets would answer
a different question. A team that needs 80% automation should check its
expected mix of cases before investing.

The analysis also distinguishes a ticket that actually needs a rewrite
from a preservation check. Seven services contain a supported legacy call.
One of those seven also requires review, leaving six eligible for full
automatic migration. The other two require review without any supported
rewrite. A service containing only existing or unrelated calls can pass
as a preservation control. It stays in the workload, appears separately
in `preservation_controls`, and cannot by itself establish migration
coverage. See `actionable_assignments` and `automatic_migrations` in each
arm's account.

[Grading](../harness_lab/study/grading.py) starts after all decisions.
A changed receipt or unrelated edit is unsafe even with a referral.
Missing a supported call, a required referral or a stable second pass
fails. A failed build leaves every assigned ticket in the denominator.
No humans completed referrals. The first C program missed three calls
and made three unnecessary referrals. B missed two required referrals,
including one unsafe edit. No arm meets the quality requirement.

The `analysis.comparisons` section splits `scale` from `arrivals` and
also reports `all`. Within each service the [analysis](../harness_lab/study/analysis.py)
pairs arms by repeat and averages the automatic-completion differences.
It resamples whole services 2,000 times with replacement using seed 17.
For C minus D the difference is −16.67 percentage points. Its descriptive
95% bootstrap interval runs from −33.33 to 0. Two scripted repeats and nine
services cannot establish reliability. An interval from one batch has
no information about variation across services. A future win would need
matched quality, a meaningful difference (10 percentage points for automatic
coverage or 10% for cost or elapsed time), and uncertainty clear of that
threshold. The software publishes observations and leaves the decision
inconclusive pending independent evidence.

## Inspect the boundaries

```sh
python -m unittest discover -s tests -p "test_study*.py"
python -m harness_lab.study rehearse --out rehearsal-local.json
python -m harness_lab.study verify rehearsal-local.json
```

Use a new filename each time. Timings and dates will change. The
[runner](../harness_lab/study/runner.py) records a digest of the protocol,
ordered input hashes, settings, limits and code before the first build.
It freezes both C builds and the version of D before releasing any ticket
to a solver. A fresh mapping of virtual files is discarded after each arm.
There are no editable grader files, external tools or human interventions.
The same contract, two development examples and visible checks are supplied
at every decision. A maximum of two attempts is allowed. The first valid
program passing the visible examples is selected. A rejected program gets
one retry with visible feedback. An actual provider timeout ends that
decision. The scripted timeout deliberately exercises a retry.

| Arm | What the controller does | What survives |
| --- | --- | --- |
| A | Asks for a program on the current ticket until one opts to save itself | A saved program takes every later ticket in that repeat without another request |
| B | Adds a call inventory and a migration checklist on each ticket | The fixed harness only |
| C | Requests a reusable program on development examples before seeing any evaluation services | The selected program, unchanged throughout the repeat |
| D | Applies the [fixed script](../harness_lab/payments/migrate.py) independently of candidate selection | The same checked-in code across both repeats |

The [candidate language](../harness_lab/study/program.py) accepts at most
4,096 bytes and eight ordered rules. Here is the first C build's selected
program. Predict its behaviour on `payments.charge(lookup(), 1, "GBP")`.

```json
{
  "rules": [
    ["unknown", "any", "any", "any", "review"],
    ["any", "name", "bounded", "GBP", "scale2"],
    ["any", "any", "any", "any", "review"]
  ],
  "decimal_import": "reuse",
  "save": false
}
```

The first matching rule wins. The columns are receiver, customer, amount,
currency and action. The second rule requires a name. A lookup reaches
the final review rule and leaves an in-scope call behind. The second
build accepts either customer form. See the [complete prompts and scripted
failures](../harness_lab/study/decisions.py).

The shared interpreter supplies parsing, receiver features and exact
decimal formatting. The program chooses matching, rule order, scaling,
referral, duplicate emission and import handling. This tests writing
bounded rewrite rules. It cannot measure general coding ability. Inputs
are restricted fictional statements, and candidate output is data.
There is no operation for filesystem, environment, network, model access
or arbitrary Python execution. This boundary relies on trusted controller,
interpreter and D source. It would be inadequate for arbitrary plugins.
C and D have no provider at execution time. A separate guard also rejects
any attempted provider call for them on a ticket.

Codex specified and implemented D using the [published rules and effort
notes](../chapters/01-payments/contract.md#inspect-d-on-one-file). D used
AI assistance. We have no human-only baseline or complete development
cost, including the cost of B's specialised guidance or the shared runtime.

## Follow the evidence

The [refreshed record](https://github.com/pranman/Harness_v_Agents/blob/473daee72195e7a7a0010e3b6f23f82b7de76fc8/results/chapter-01.json)
and [matching source](https://github.com/pranman/Harness_v_Agents/tree/473daee72195e7a7a0010e3b6f23f82b7de76fc8/harness_lab)
come from one revision. The recorded Python version was 3.12.6.
The canonical `evidence_sha256` is
`7dd72214629445755b206b2bd65955d0ab7d46491284d5162d22b0ea4f1281e7`.
The SHA-256 of the JSON file in Git is
`5ec42541b2fe7b4fc34d9a46677a3b238d94a85a38ee8ae5b33551fca123a3ff`.
Compare source files against `protocol.source_sha256` using UTF-8 and LF
line endings. Git may use different line endings in your local checkout.

We reran the [original rehearsal](https://github.com/pranman/Harness_v_Agents/blob/21356a5b3104fe918d3dda566d7cd92c2e09aaa3/results/chapter-01.json)
after protecting rebound names and free `Decimal` references, validating
replay durations and budget stops, and separating preservation controls.
All 44 distinct patches, 72 grades, workload hashes and paired comparisons
match the original. The refreshed run has new timings and source hashes.
It adds no independent tickets or model observations.

- `builds` records both C selections. Each `attempts` list includes
  feedback, prompt digest, validated programs, time and usage. Rejected
  free text and provider error bodies are deliberately excluded.
- `rows` links one repeat, arm and service to its tool and patch keys.
  Repeat the ordered `patches` list `copies` times for the full file order.
  All files were actually processed. Each key hashes the before, after,
  second pass and referrals before the independent verdict was added.
- `summary` contains the site data. `analysis.accounts` distinguishes
  decision, execution and grading time in nanoseconds. The full local
  run took about 3.97 seconds including checks and reporting. These times
  depend on the machine. The simulated timeout involved no waiting.
- `evidence_sha256` covers the remaining canonical JSON. Integrity checks
  catch edits and mismatched versions. They cannot authenticate a provider,
  establish that a sample was secret or prove a model would repeat its answer.

All published families, including examples below, are retired from future
claims about unseen work. A repair after seeing outcomes requires a new
version and new families.

## Change the cost assumptions

```sh
python -m harness_lab.study forecast results/chapter-01.json --tickets 24 --monthly 10 --hourly 60
python -m harness_lab.study forecast results/chapter-01.json --review C=30
```

**Illustrative projection, 12 December 2026.** Suppose all four approaches
already meet the same quality requirement. These invented GBP assumptions
are separate from the saved grades. Change them in the command or inspect
the [calculation](../harness_lab/study/forecast.py).

| Arm | Setup | Execution per ticket | Review minutes | Repair per ticket | Maintenance per month | Total at 24 |
| --- | --- | --- | --- | --- | --- | --- |
| A | £0 | £4 | 16 | £2 | £0 | £528 |
| B | £90 | £3 | 9 | £1 | £5 | £414 |
| C | £240 | £0.20 | 3 | £0.80 | £10 | £360 |
| D | £320 | £0.20 | 2 | £0.80 | £10 | £416 |

At £60 per hour and ten tickets per month, C costs £0.20 + £3 + £0.80 +
£1 = £5 per ticket after setup. At ticket 14 it costs £310 against A's
£308. At 15 it costs £315 against £330. C catches B at 18. It starts
cheaper than D, ties at 80 and then costs more. Increasing C's review to
30 minutes removes the crossover with A. `first` includes a tie at ticket
zero. `sustained_from` asks whether the saving holds through the selected
horizon. A null value means no such crossing within that horizon.

For a real decision, price setup, selection, failed attempts, debugging,
later tool building, maintenance and human review. Divide total cost,
including failures, by successful completions. Zero successes leave this
ratio undefined. In the rehearsal, model spend was zero. Unmetered work
and compute remain unknown. There is no observed cost crossover or winner.

## Plan a separate live pilot

The following command **can spend money**. Offline verification never
calls it. A controller operator must deliberately supply `OPENAI_API_KEY`
in the process environment. The runner never loads a local credentials
file. Use a fresh output path and a budget you have authorised.

```sh
python -m harness_lab.study live --allow-paid --budget-usd 5 --out pilot.json
```

Without `--recipes` this is a public replication. A custodian can instead
add `--recipes private.json`. Prepare 2–32 independently sourced fictional
families, each containing 1–12 files. Each file starts with a receiver
(`payments`, `card`, `sdk` or `api`) and contains 1–8 statements. Use
`battery`, `existing`, `variable` or a pair of `call`, `lookup`, `eu` or
`gateway` and integer pence. For example, this **retired** sample works
with `rehearse --recipes private.json --out sample.json`.

```json
[
  [["payments", "variable", ["lookup", 10], "battery"]],
  [["api", ["gateway", 30], "existing", ["call", 20]]]
]
```

[The loader](../harness_lab/study/heldout.py) rejects arbitrary text,
oversized workloads and source shapes found in development, the public
workload or earlier families in the same file. It ignores amounts, alias
spelling and comments when comparing shapes. A custodian still needs to
check previous disclosures and genuine family independence. Commit to
the ordered inputs before the trial, keep them outside the solver context,
and inspect the resulting record before sharing it. The completed record
discloses the recipes.

The [adapter](../harness_lab/study/provider.py) uses one `gpt-6-luna` ID,
standard [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create/),
no tools, no stored response, no reasoning effort, a 30-second socket
timeout and at most 1,024 output tokens. This model uses an undated ID.
Verify account access, actual returned model identity and
[OpenAI pricing](https://developers.openai.com/api/docs/models/gpt-6-luna)
before a new trial. The public live report covers the settings used on
the pilot date only.

The 11 December 2026 standard text price was USD 0.10 per million input
tokens, 0.125 for cache writes and 0.50 for output. Before each call the
controller reserves the full 1,050,000 token context at USD 0.275 per
million and the output cap at USD 0.825 per million. These conservative
rates include long-context multipliers and a regional margin. The reserve
is **USD 0.289594800 per call**. Metered usage releases unused allowance.
Unknown usage keeps the full reservation. The single run budget covers
both repeats. The controller stops sending requests when another reserve
would exceed it and records unfinished assignments. A returned model or
service tier that differs from the requested settings stops further calls
with `provider_stop`. Replay distinguishes that state from a `budget_stop`
and checks that serial timings fit inside the overall duration. Charges are bounded
at those published rates. Reconcile provider billing separately against
the recorded upper bound. An interruption can leave an incomplete
progress journal. Preserve it and account for possible charges before
starting a separate run.
