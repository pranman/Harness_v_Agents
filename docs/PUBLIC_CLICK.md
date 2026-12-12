# What happened when the models patched Click?

The models solved **15 of 24** assignments on the first attempt. After
checking and revising their patches, the agent solved **22** and the
harness solved **21**. The two approaches ended with the same pass or fail
on 23 assignments. The one difference favored the agent.

The earlier [delivery quote replication](REPAIR_REPEAT.md) gave Terra and Sol
12 out of 12 on the first attempt. These eight real changes gave both
models some room to improve. A command could choose the right value while
reporting the wrong source. A cleanup routine needed to pass exceptions
through nested resources, even when an inner resource suppressed one.
The models edited historical Click source and ran real callers in isolated
Python guests. See [the original reports, fixes and 143 checks](../public_lab/CASES.md).

| Model | First patch | Agent | Harness | Both passed | Agent only | Harness only | Neither |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna | 3/8 | 7/8 | 6/8 | 6 | 1 | 0 | 1 |
| Terra | 7/8 | 8/8 | 8/8 | 8 | 0 | 0 | 0 |
| Sol | 5/8 | 7/8 | 7/8 | 7 | 0 | 0 | 1 |
| All assignments | 15/24 | 22/24 | 21/24 | 21 | 1 | 0 | 2 |

The 24 assignments reuse eight related bugs from one library. Each model
had one sampled trajectory per policy on each bug. The exact paired
bootstrap 95% interval for harness minus agent was −37.5 to 0 percentage
points for Luna. All ties give a collapsed interval of 0 to 0 for Terra
and Sol. A small, selected sample cannot establish equivalence or a
general ranking.

## What the comparison actually tested

Each model started with a written contract, a failing example, **259 to
552 numbered lines** from relevant parts of the original files, and a
search and read tool for the full base package. That narrows the search
considerably. The model still had to write the entire change against the
original line numbers. Neither branch got the reference change, later
history or the withheld calls. Public history may have appeared in training.

The branches shared the initial patch. The agent could pick checks, stop,
revise or choose an earlier patch. The harness always ran all three public
groups, organized counterexamples by behavior, and tracked regressions.
It replaced its retained patch only when the new one passed every previously
passing check and at least one more. A clean public run stopped the harness.
Each branch had at most four calls including the shared first one.

The example action in the prompt listed **all three groups**. The agent
asked for all of them on **37 of 37** turns, including every first attempt.
Automatic checking added no coverage to that choice. The review prompts,
stopping and retention rules still differed, and later replies were sampled
separately. The extra turns produced seven additional solves for the agent
and six for the harness. Neither lost an initial solve. These observations
support giving a solver feedback and another chance on this sample. They
do not establish a benefit from the extra controller or separate the effect
of feedback from the extra generation budget.

## What escaped the tests

Both approaches passed every public check on 23 of 24 final patches.
Acceptance also required every hidden correction and preservation check.

* **Luna, colored wrapping.** Both second patches passed all six visible
  checks. With a width of eight and a colored truncation marker, Click
  should shorten `alpha beta gamma` to the single visible line `alpha!`.
  The harness patch printed three lines ending in `gamma!`. The agent
  passed all 19 checks. The harness passed 18. Both selected their second
  patch, so the retention rule did not cause the difference.
* **Sol, parameter sources.** Both branches stopped on the same first
  patch. It passed the six public calls and all six hidden corrections.
  One of four hidden preservation checks caught a callback that inserted
  the value `manual`. The value survived, but Click reported no source
  where the original returned `DEFAULT`. Both finished at 15/16.
* **Luna, flag activation.** Both missed cases involving defaults and
  environment variables. The agent passed 18/22. The harness retained its
  first patch at the limit and passed 15/22. Its final attempt would also
  have passed 15. This was the only earlier selection at the end of a
  branch. No complete solve was rescued or rejected by it.

One useful revision came on Luna’s parameter-source task. Its first patch
passed 13/16. The harness passed all 16 on turn two. The agent dropped
to 1/16 on turn two and passed all 16 on turn three. The case illustrates
why checking existing behavior matters even when both final scores agree.

These are bounded, authored checks. After scoring, a separate example
showed that Luna and Terra could pass all 19 map checks yet change how
a repeated option handled an invalid single text default. Both split
`plain text` where the original and fixed revisions rejected it. This
shows a difference on invalid configuration. That later example
is outside the registered result. A pass does not certify a general fix,
the upstream test suite or readiness to merge.

## Cost and time

Each branch gets the full charge for the 24 shared calls and its own 13
later calls in this table. Timings sum the measured durations in each
trajectory. Request time includes controller waits, and local checks include
any wait for the guest. The model lanes ran concurrently.

| Model and policy | Calls | Input tokens | Output tokens | Estimated USD | Request seconds | Local test seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna agent | 17 | 94,287 | 14,081 | 0.018825 | 89.208 | 15.156 |
| Luna harness | 17 | 92,833 | 12,918 | 0.018062 | 80.355 | 15.628 |
| Terra agent | 9 | 44,216 | 6,477 | 0.087648 | 102.379 | 8.895 |
| Terra harness | 9 | 44,193 | 6,901 | 0.089740 | 108.048 | 8.178 |
| Sol agent | 11 | 55,527 | 8,725 | 0.226051 | 107.390 | 9.636 |
| Sol harness | 11 | 55,654 | 10,664 | 0.245759 | 129.220 | 8.465 |

The agent’s attributed cost was **$0.332524350** and the harness’s was
**$0.353559850**. The shared calls cost **$0.246534650**. Count those
once and the 50 evaluation requests cost **$0.439549550** in 173.196
seconds of wall time. Three unscored practice requests brought the total
to **$0.451730225**, with a conservative bound of **$0.891507925**.
All 53 requests returned metered responses. There were no retries or
unstarted assignments.

Sol’s first wrapping action had overlapping edits, so both branches had
to replace it. Its next harness response was malformed and used one turn.
Both ultimately passed. The separate practice format check accepted
three JSON actions, including one from Terra with a reversed line range.
Practice tested the response shape and carried no score.

## Reproduce the result

The [registration](../public_lab/registration.json) and
[protocol](../public_lab/PROTOCOL.md) were [published before model calls](https://github.com/pranman/Harness_v_Agents/issues/107#issuecomment-7652614041).
The [record](../results/public-click.json) contains canonical patch edits,
check selections, public feedback, individual pass bits, timings and the
metering journal. It excludes raw provider responses and credentials.
Click source is distributed under the [Pallets license](../public_lab/CLICK-LICENSE.txt).

From the repository root run `python -m public_lab verify` to reconstruct
the choices, scores and costs from that record. For a second check, run
`python -m unittest discover -s tests -p test_public_record.py` to recount
the outcomes and bills independently. To execute the actual patches,
prepare the [Click snapshots and WASI runtime](../public_lab/CASES.md#reproduce-both-controls)
and run `python -m public_lab rerun`. The archived replay and the full
execution replay both reproduced the result digest. No API calls are
needed for either check.

| Canonical JSON | SHA-256 |
| --- | --- |
| Registration | `f31eac7127a88fe7403bc7a85742d63e72f435118db95227aca3ab4dc16971b0` |
| Decisions frozen before grading | `f8d75cd435b68aacab60353e8f68718e12d1681e8689b2de6e52bb755be587fa` |
| Graded record | `0a4cc119cef89b1153b82dfd0860b0617fae081fe1838085f813656124010b01` |
