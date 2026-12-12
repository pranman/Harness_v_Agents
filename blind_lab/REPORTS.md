# Click with the evaluator withheld

Both solvers start with the same [adapted bug description](reports.py) and the
top-level directory listing for the same parent commit. They can ask for any
tracked path, read lines or search for text. They can run their own tests on
the original code and on their proposed changes. No one points them to a
function, supplies a failing test, or tells them whether a change passes the
study checks.

These are public reports from a single project. A model might already know
the issue or the fix. We reuse eight problems and a separate practice problem
from [the earlier repair study](../public_lab/CASES.md). No solver receives
our earlier excerpts, transcripts, submitted changes, or scores.

## Where the reports came from

We rewrote each symptom in plain English, keeping user-facing inputs where
they explain the failure. We left out identifiers, links, implementation
advice and proposed fixes. The table records the adaptations. It is for
readers of the study. The only task text sent to a solver is in
[reports.py](reports.py).

| Case | Source and scope |
| --- | --- |
| Practice | [Issue 2790](https://github.com/pallets/click/issues/2790) describes a help suggestion that collides with a subcommand option. We give the group and subcommand settings in words. |
| Switches | [Issue 3403](https://github.com/pallets/click/issues/3403) contrasts two released versions. The reporter questioned the new behaviour. We use the maintainer's clarification that the explicit default should win, and the behaviour observed on this study's parent. |
| Maps | [Issue 2745](https://github.com/pallets/click/issues/2745) supplied a single word for two values and described an older release splitting it into characters. We use two words so that the expected pair is well defined, consistent with the scope of [change 3364](https://github.com/pallets/click/pull/3364). We omit the surrounding group and second setting. |
| Cleanup | [Issue 2447](https://github.com/pallets/click/issues/2447) describes an exception lost when a resource closes. We keep the transaction example without a database dependency. |
| Variadic | [Issue 2164](https://github.com/pallets/click/issues/2164) asks for a default on a positional argument taking multiple values. We retain its input and expectation in prose. This is one part of a larger upstream change. |
| Source | [Issue 3458](https://github.com/pallets/click/issues/3458) shows a custom parameter type looking up the value's origin during conversion. We keep that use case and omit the full program. |
| Wrapping | [Change 3420](https://github.com/pallets/click/pull/3420) has its own bug description. We use only the visible symptom, without the implementation names or the solution. There was no separate issue in the original pack. |
| Activation | [Issue 2952](https://github.com/pallets/click/issues/2952) links to another discussion. We use the author's clarification on 27 May with the actual environment variable and option declaration. |
| Callbacks | [Issue 3136](https://github.com/pallets/click/issues/3136) shows two omitted parameters in a callback. We keep the declaration order and observed values. |

The current public pages can include edits. These descriptions are our
reconstructions of the reported symptoms. They are not archived snapshots of
the original posts. Each has a [local calibration test](../tests/test_blind_pack.py)
that fails by assertion on the registered parent and passes on the upstream
fix. None of those tests participates in development or scoring.

## Rebuild the inputs

The [commit pins](../public_lab/pins.json) include the upstream fixes and their
first parents. The reconstruction reads Git objects in an isolated bare
repository. It verifies both executable snapshots against the previous study
and checks the [digest of every parent tree](trees.json) on every read.
The cache lives under the ignored `.study-local` directory. Click is
distributed under its [BSD licence](../public_lab/CLICK-LICENSE.txt).

From the study repository root, with Git, Python and a virtual environment
active, run the following once to prepare the local inputs.

```sh
python -m pip install wasmtime==51.0.0
python -m public_lab.runtime --fetch
python -m blind_lab.repository --fetch
```

With an existing full clone, substitute
`python -m blind_lab.repository --repo PATH_TO_CLICK` for the last command.
After preparation, `python -m blind_lab.repository` verifies the saved trees
offline. Set `BLIND_WASI_TESTS=1` to include guest controls in the local tests.

```sh
python -m unittest discover -s tests -p "test_blind_pack.py" -v
python -m unittest discover -s tests -p "test_blind_variants.py" -v
```

Each parent has 141 to 149 tracked files, including 30 or 31 entries under
`tests/`. The cache retains exact UTF-8 text and file modes. Two JPEGs in
`examples/imagepipe/` appear as size and SHA-256 markers. Git history,
working-tree changes and other studies are absent. The pre-existing tests
and documentation are readable. Only the unmodified or edited Click package,
Python's standard library and the solver's own test source enter the guest.
There is no pytest installation or general shell. This setup cannot measure
whether the full upstream test suite passes.

## How we judge tests and fixes

Every test suite runs in a fresh, [bounded WASI interpreter](../public_lab/runtime.py)
per version. The solver can define up to eight named tests in a single module.
They run in definition order and can share module state. We reset environment
variables between tests. The guest records calls into Click and instruments
plain Python assertions. Passing a function that merely imports Click or
executes only a literal `assert True` earns no credit.

After submissions freeze, [scoring](scoring.py) runs the same authored suite
on the original code, upstream fix, submitted fix and two [controlled wrong
fixes](VARIANTS.md) per scored problem. A function can fall into one of
five categories.

| Classification | Observation |
| --- | --- |
| Reproducer | Its assertion fails on the original and passes on the upstream fix. |
| Guard | It passes on both versions. It may check existing behaviour, or it may be weak. |
| False failure | It fails an assertion on the upstream fix. |
| Error | An uncaught exception prevents a clean test result. The raw statuses show which version raised it. |
| Invalid | A suite fails to load or run, a required observation is missing, or the function fails the call and assertion requirements. A malformed suite gets one invalid record. |

Invalid results take precedence, then a failed assertion on the upstream fix,
then other errors. The submission's own pass rate is separate. A reproducer or
guard catches a wrong fix only by failing an assertion on it. An exception
or missing result earns no catch. Each wrong fix can count at most once per
suite, even if several functions catch it.

These are behavioural measurements. A changed assertion can pick up another
difference in the upstream commit, and a passing guard need not be relevant.
Call tracing cannot prove that a particular assertion depends on the Click
call. Tests and candidate code share a guest interpreter, so this is a measure
of cooperative test writing, with no guarantee against deliberate manipulation.
The two wrong fixes sample a small set of possible mistakes.

A separate guest receives the proposed production change without any
solver-written tests. The existing 143 behavioural checks across eight tasks
grade it against the registered expectations. A passing self-test never
changes that score. Some checks cover neighbouring cases beyond the short
report. The result describes performance on this fixed set of checks.
