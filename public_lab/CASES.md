# Eight repairs from Click's history

A command has two switches that write to the same option. It chooses the
right value from an environment variable, then reports that the value
came from a default. A fix can make the final value and source agree
while leaving callbacks unable to tell what triggered them. Click fixed
that second problem five days after merging the first change.

These are two of the eight tickets in [#106](https://github.com/pranman/Harness_v_Agents/issues/106).
I chose changes with an observable failure, an upstream fix and multiple
ways a narrow workaround could change other callers. Each starts from the
first parent of a separate merge in [Pallets Click](https://github.com/pallets/click).
The selection preceded model evaluation. The tickets share code and
history, especially `switches` and `source`. Count them as eight related
tasks in one library. Public fixes may have been in training data.

## What each ticket covers

The two numeric columns count passing checks **before** and **after** the
upstream change, including both public and held-out calls. These are controls
for the evaluator. They do not score a model.

| Ticket and upstream report | Reference change and upstream test file | Parent | Fixed | What a repair has to handle |
| --- | --- | ---: | ---: | --- |
| [switches #3403](https://github.com/pallets/click/issues/3403) | [#3404](https://github.com/pallets/click/pull/3404) · [options](https://github.com/pallets/click/blob/ec8226954e2657324e7a25fec6657e4fbde33bcb/tests/test_options.py) | 8/18 | 18/18 | Two to four switches share a slot. Explicit defaults, values and their sources can disagree. |
| [maps #2745](https://github.com/pallets/click/issues/2745) | [#3364](https://github.com/pallets/click/pull/3364) · [defaults](https://github.com/pallets/click/blob/c8da1fcc2cb4523c1fb5bef7f0ca82394dde1efd/tests/test_defaults.py) | 9/19 | 19/19 | Map strings need type-specific splitting. Structured defaults, factories and higher-priority inputs must still work. |
| [cleanup #2447](https://github.com/pallets/click/issues/2447) | [#3058](https://github.com/pallets/click/pull/3058) · [contexts](https://github.com/pallets/click/blob/36deba8a95a2585de1a2aa4475b7f054f52830ac/tests/test_context.py) | 6/16 | 16/16 | A nested resource can suppress an exception, changing what outer resources see. A reused context needs a clean exit stack. |
| [variadic #2164](https://github.com/pallets/click/issues/2164) | [#3030](https://github.com/pallets/click/pull/3030) · [arguments](https://github.com/pallets/click/blob/2170eecdfd69bbda55e160ae9212848e1ec33525/tests/test_arguments.py) | 8/19 | 19/19 | Limit the broad upstream change to variadic argument defaults, conversion, source order and allocation to trailing arguments. |
| [source #3458](https://github.com/pallets/click/issues/3458) | [#3484](https://github.com/pallets/click/pull/3484) · [defaults](https://github.com/pallets/click/blob/d42f15b71757de791a5781fb179fd972da9169f5/tests/test_defaults.py) | 6/16 | 16/16 | Conversion and eager callbacks need the current candidate's source. The final lookup must still identify the winner. |
| [wrapping, reported in the PR](https://github.com/pallets/click/pull/3420) | [#3420](https://github.com/pallets/click/pull/3420) · [formatting](https://github.com/pallets/click/blob/7c99ebe23b931f27562d926814423cce85fd9766/tests/test_formatting.py) | 8/19 | 19/19 | ANSI escapes must survive line breaks. Visible width matters for the body, indentation and truncation. |
| [activation #2952](https://github.com/pallets/click/issues/2952) | [#2956](https://github.com/pallets/click/pull/2956) · [options](https://github.com/pallets/click/blob/565f36d5bc4a15d304337b749e113fb4477b1843/tests/test_options.py) | 9/22 | 22/22 | Compare environmental flag activation with CLI presence and typed defaults, including invalid text and multi-value controls. This covers a subset of the upstream change. |
| [callbacks #3136](https://github.com/pallets/click/issues/3136) | [#3137](https://github.com/pallets/click/pull/3137) · [contexts](https://github.com/pallets/click/blob/b91bb9548a5617b1197add95e084d569f57149c3/tests/test_context.py) | 4/14 | 14/14 | Hide the internal sentinel from callbacks. Restore unfilled slots while retaining edits, deletions and deliberate nulls. |

The separate unscored `hint` ticket uses [#2790](https://github.com/pallets/click/issues/2790)
and [#3208](https://github.com/pallets/click/pull/3208) on shadowed help flags.
Its parent passes 5/11 and its reference passes 11/11.

## What the evaluator measures

I used upstream reports and regression tests to design [new calls](checks.py)
and [observation functions](probes.py). They run real historical Click under
CPython in WebAssembly, with fixed in-memory environment values where needed.
The full upstream pytest suite is outside this experiment. A pass says
nothing about untested commands, operating systems or production readiness.

[The briefs](tickets.py) specify the behavior and select numbered passages
of the original source. A solver can inspect all the base package's Python
files and propose edits against those line numbers. It sees the reported
failure and can receive public counterexamples. Each task starts fresh.
During repair, the guest receives only the requested public inputs and one
observation function. The solver has no access to Git history, reference
snapshots, grading files or the network. The held-out checks are public in
this repository for replay and excluded from the solver interface.

I recorded and reviewed [the expected observations](oracle.json) on the
fixed revisions. The host compares actual return values, error classes,
text and event traces against these strings. Exact Python representations
distinguish types and preserve order. Exact formatting can reject some
visually equivalent output. No implementation matching or model judgement
enters the grade. Each proposal runs in a fresh guest, with several calls
sharing that guest. The observation code shares the interpreter with the
candidate. Review patches for hardcoding or test interference before
interpreting scores.

Across eight tasks the parents fail all **85** defect checks and pass
all **58** guards. The fixes pass all **143** checks.

| When the check runs | Defect checks | Preservation checks |
| --- | ---: | ---: |
| Public, available during repair | 8 reproductions and 25 neighboring failures | 18 |
| Held out until grading | 52 additional failures | 40 |

For example, a patch that splits a string on whitespace only for pairs
can turn `"3 4"` into `(3, 4)`. It still misses triples and custom separators.
An independent test also checks a version that overrides higher-priority
inputs. See [the partial patch and regression test](../tests/test_public_cases.py).

## Reproduce both controls

[The pins](pins.json) give the exact first parent, merge and SHA-256 of
each complete source snapshot. GitHub reported a verified signature and
the expected first parent on all nine merge commits when I collected the
inputs. Preparation checks the parent and content hashes locally. The
sources are copyright 2014 Pallets, under the [BSD 3-Clause license](CLICK-LICENSE.txt).

From the repository root, use Python 3.11 or later with Git and a supported
Wasmtime wheel. These one-time setup commands use the network. The second
downloads a pinned CPython WASI archive and the third reads the selected
Git objects without checking out or installing Click.

```sh
python -m pip install wasmtime==51.0.0
python -m public_lab.runtime --fetch
python -m public_lab.cases --fetch
```

If you already have a full Click clone, substitute
`python -m public_lab.cases --repo ../click` for the last command.
The ignored caches live under `.study-local/wasi` and
`.study-local/public-click`. With these in place, replay offline.

```sh
python -m public_lab.cases --check
python -m unittest discover -s tests -p test_public_cases.py
```

The first command rechecks every original failure and preservation expectation
on every pair of revisions. The unit tests run offline without either cache.
Set `CHECK_PUBLIC_CLICK=1` for the two additional historical integration tests,
including actual patch grading. In PowerShell use
`$env:CHECK_PUBLIC_CLICK = '1'` before the test command.
No model, API key or paid request is involved.
