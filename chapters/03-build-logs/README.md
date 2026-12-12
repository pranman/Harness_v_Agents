# 03 · Which error should you investigate first?

The publish job lost its archive. A mirror timed out, a screenshot failed,
and several jobs logged errors. You have one person available. Where do
you send them?

Run from the project root with Python 3.11+. The input is a fictional log
embedded in [the script](../../harness_lab/build_logs.py). No build runs.

```sh
python -m harness_lab.build_logs
python -m harness_lab.build_logs --truncated
```

## Read the evidence backwards

Each line gives a job, its terminal status, its prerequisites and a message.
A dash means the job has no prerequisites. Later events for the same job
replace earlier attempts in this one build.

1. **Start with publish.** Its archive comes from package. Cache recovered
   on retry, so the first error is a poor lead.
2. **Follow package.** It needs assets and schema. Assets succeeded.
   The missing client is a consequence of schema generation failing.
3. **Open line 3.** Schema reports `duplicate field order_id`. Investigate
   that field before rerunning the dependent jobs. Preview failed as
   well, but publish never requested a screenshot.

The first run reports `publish -> package -> schema`. This is an upstream
failure to investigate. You still need to locate the duplicate declaration
and verify the repair. The log alone cannot identify who introduced it.

**Try it.** The second command removes the schema event. Package still
says the client is missing. Can you infer the duplicate field? The script
reports `UNKNOWN`. Ask for the missing job output before prescribing a fix.
Then change `assets OK` to `assets ERROR` in your own copy. Both upstream
paths should appear.

## Adapt it to your own build

Collect a sanitised example with a known diagnosis. Keep the build ID,
attempt, dependency edges and original line numbers. Work from the exact
attempt each consumer used. Here the latest event is authoritative because
all retries finish before dependent jobs run. If your logs interleave
builds, partition them first.

Test recovered retries, independent blockers, missing lines and cycles.
A parser that preserves evidence and flags gaps can do the repetitive
triage. A person still decides whether a failure actually caused the
observed symptom.

## What if the retry came too late?

Run a second, offline exercise from the repository root.

~~~sh
python -m harness_lab.triage
~~~

Line 7 looks reassuring. Schema passed on its second attempt. Check
which attempt package actually read on line 6. The new log records that
edge explicitly. Compare the errors in build 42 with the records you get
by tracing the publish job's inputs. Which rows can you drop without
losing evidence? Remove line 4 and explain why a confident answer about
the missing archive would be a mistake.

The [exercise](../../harness_lab/triage/exercise.py) grades the line and
cause together. The [local rules](../../harness_lab/triage/views.py) can
ask for review if a diagnostic uses unfamiliar language. Try replacing
the duplicate-field message with a phrase from your own vocabulary.

[Read the 48-build study](../../docs/BUILD_LOGS.md) to see which failures
the same model could diagnose with each view and where fixed rules did
better.

[Local checks](../../tests/test_build_logs.py) · [Project guide](../../README.md)
