# 15 · Both records arrived. Why did the command fail?

A command reads a file from standard input and prints one line for each
record. In a test, the two lines come back exactly as expected.

```text
red
blue
```

With Click 8.2.1 the command still exited with an error. I wanted to
see what would happen if I went back to 8.2.0. The file test passed
there, but that version could ignore a `--trace` flag. I followed
both changes through the same stretch of Click’s history.

## Reading a file and answering a prompt <a id="set-the-conditions-for-a-repair"></a>

The [probe](../../harness_lab/_click_probe.py) passes `-` to a
`click.File("r")` argument and sends `red\nblue\n` through Click’s
`CliRunner`. I checked three things.

- A file may end after its final line, even without a trailing newline.
  The reader should finish normally. An empty file is valid too.
- A prompt asking for a batch name offers `daily` as a default. Pressing
  Return accepts it. If the input runs out before the answer, the
  command should abort. The same rule applies when the answer is hidden.
- I compared standard output, standard error and exit status separately.
  A command could print both records and still fail.

The second command has a single flag, `--trace`, declared with
`is_flag=True`, `type=click.BOOL` and `default=False`. Running without
the flag should print `False`. Passing it should print `True`. Either way
the command should exit successfully.

## Run the investigation

The first command prints the brief offline with Python 3.11 or newer.

```sh
python -m harness_lab 15
```

The equivalent command is `python -m harness_lab.click_case`. Both
entry points accept the same options.

The following alternatives **execute historical Click code**. Use Git
2.28 or newer and a source you trust. No package installation, model
account or upstream test suite is required. A fresh Python process with
site packages disabled keeps local imports out of the probe. The process still runs
with your user permissions.

For an offline replay with an existing full Click clone, pass its root
or a bare repository containing the releases and repair.

```sh
python -m harness_lab.click_case --repo ../click
```

To download from the public Pallets repository into temporary storage
for this run, opt in explicitly.

```sh
python -m harness_lab.click_case --fetch
```

The [history reader](../../harness_lab/_click_history.py) works in a
temporary bare repository. It reads Git objects directly, leaving the
source checkout, index, local edits and hooks alone. It copies only
regular Python files from `src/click`, capped at 40 files and 2 MB per
snapshot. Each probe gets five seconds. Each shallow fetch gets a minute.
Missing history, a timeout, inconsistent runs or an unexpected response
stop the search as inconclusive.

## What changed between releases?

In the [upstream report](https://github.com/pallets/click/issues/2939),
the command fails after consuming its input. On Python 3.12.6 and Git
2.46.2 for Windows, the independent probe returned these values.

| Revision | Standard output | Standard error | Exit | Prompt with no answer |
| --- | --- | --- | ---: | --- |
| [8.2.0](https://github.com/pallets/click/commit/219206a18666624072fdbb803901e5eb7ce575a1) | `red\nblue\n` | Empty | 0 | Accepted `daily` |
| [8.2.1](https://github.com/pallets/click/commit/fd183b2ced1cb5857784fe7fb22f4982f671f098) | `red\nblue\n` | `\nAborted!\n` | 1 | Aborted |
| [Parent of repair](https://github.com/pallets/click/commit/36deba8a95a2585de1a2aa4475b7f054f52830ac) | `red\nblue\n` | `\nAborted!\n` | 1 | Aborted |
| [Repair](https://github.com/pallets/click/commit/2a0e3ba907927ade6951d5732b775f11b54cb766) | `red\nblue\n` | Empty | 0 | Aborted |

The file columns describe one invocation. The prompt is a separate
command. An explicit blank line selected `daily` at all four revisions.
Supplying `weekly` selected `weekly`. Ordinary and hidden prompts agreed.

### Two searches in a history of 35 commits

The range `219206a..fd183b2` contains 35 commits, including side branches
and merges. After checking the two releases, the [runner](../../harness_lab/click_case.py)
uses `git rev-list --bisect` to choose a revision from the remaining
history. One search looks for the first failure on the two-record file.
The second looks for the first **success** on the typed flag. The
other inputs serve as independent checks on the explanation.

| Probe | File search | Exit | Flag search | With `--trace` |
| ---: | --- | ---: | --- | --- |
| 1 | `937c68d` | 0 | `937c68d` | False |
| 2 | `884af5c` | 0 | `884af5c` | True |
| 3 | `f3a4363` | 0 | `9ce34f2` | False |
| 4 | `80efdf6` | 1 | `011b9f9` | False |
| 5 | `cfa6f4a` | 0 | `4fd2fea` | True |

The [first failure](https://github.com/pallets/click/commit/80efdf6c10c51884416d11b3b575f61157af77fa)
occurred on a branch. Its [parent](https://github.com/pallets/click/commit/cfa6f4ad3e0078db43f866246b483544afa33ed3)
passed. The [merge into Click](https://github.com/pallets/click/commit/262bdf02288daf9a37b9e815b44acafd62b5c6fe)
has a different commit ID and the same `src/click` tree. The runner
checks that relationship after searching.

The searches diverged at the second probe. At `884af5c`, the flag
already worked but file iteration still succeeded. The flag search
went back to earlier commits. The file search went forward.
Each took five decisions, excluding endpoints and verification. The
two shared decisions left eight distinct intermediate revisions.
With both releases, the upstream repair and its parent, the probe ran
against **12 commits**, each in two fresh Python processes. Bisection
assumes one transition per behaviour in the interval. It cannot rule
out a temporary change on a skipped revision.

### Two meanings of an empty stream

The earlier change fixed a real problem. A prompt with no input could
keep asking for an answer. Click’s test runner started turning the
iterator’s `StopIteration` into `EOFError`. That told prompts to abort.
It also meant a normal loop over a file could never finish cleanly.
One test in the merge even discarded the last two output lines,
including the abort message.

[The upstream repair](https://github.com/pallets/click/pull/2940) moved
the conversion into the two prompt handlers. File iteration once again
ended normally. Rolling back restores the file behaviour too, but the
old prompt silently treats exhaustion as consent to the default.

### The cost of rolling back

In [Click #2897](https://github.com/pallets/click/issues/2897) the
program exited successfully with the wrong flag value. Click was
choosing the value of a flag inside the code that infers its type.
Specifying the type skipped both steps. The [repair on the branch](https://github.com/pallets/click/commit/4fd2fea0db423d242aedcae0a5f664efe0a93484)
separated the two decisions. Its [parent](https://github.com/pallets/click/commit/9ce34f20d2370f2e298268227edf0ffce6b9725f)
still ignored the flag. The [merge](https://github.com/pallets/click/commit/884af5c20fdc95c9c7352df35c37273391464fb9)
contains the same Click source as the branch repair.

| Revision | No flag, tracing off by default | `--trace`, typed | `--trace`, inferred type | `--trace`, typed and on by default |
| --- | --- | --- | --- | --- |
| 8.2.0 | False | **False** | True | True |
| 8.2.1 | False | True | True | False |
| Parent of input repair | False | True | True | True |
| Input repair | False | True | True | True |

The final column tracks a separate change. When tracing was on by
default, passing the typed flag turned it off in 8.2.1. By the time of
the input repair, passing it left tracing on. That behaviour was already
present in the repair’s parent. It plays no part in locating the fix for
the default-off case.

Checking only the printed records would have cleared both releases.
Checking only the file exit status would have favoured rollback.
At the later repair, the command reads the entire file, an unanswered
prompt aborts and the explicit flag can turn tracing on.

This is a replay of public history with independently written probes.
The issue and repair were known when the experiment was designed.
The probes cover these specific commands under `CliRunner`. They give
no estimate of model accuracy, engineering time saved or total cost.
