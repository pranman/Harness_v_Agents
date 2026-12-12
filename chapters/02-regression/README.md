# 02 · Which change broke free delivery?

A £50 basket used to qualify for free delivery. Now checkout adds £3.99.
Seven revisions have landed. The latest one changed confirmation copy.
What evidence would you want before reverting it?

Run these commands at the project root with Python 3.11+ and Git 2.28+
on your path. They use a fictional history with no remote. Each run
constructs and removes a temporary repository. Your working tree and
Git settings stay untouched.

```sh
python -m harness_lab.regression
python -m harness_lab.regression --gap
```

## Turn a complaint into a test

Use exactly 5,000 pence. A larger basket would pass both versions of
the rule. The [probe](../../harness_lab/regression/probe.py) stays
outside the changing history so Git runs the same test at each step.
First check the endpoints. Revision 1 charges 5,000p. Revision 7 charges
5,399p. Now `git bisect run` can narrow that interval.

| Probe exit | Evidence | Decision |
| --- | --- | --- |
| 0 | Total equals 5,000p | Mark good |
| 1 | Checkout ran and charged a different total | Mark bad |
| 125 | A known dependency is missing | Skip this revision |
| 128 | The probe itself failed unexpectedly | Abort and fix the test |

The tempting shortcut “any error means bad” would blame revision 4
for a missing module. Checkout never ran there. A later good result
at revision 5 clears the earlier gap. The first run identifies **v6**
and tests its parent again. Inspect the one-character change.

```diff
-    if basket >= 5000:
+    if basket > 5000:
```

## What does the skipped revision change?

In the second run the missing dependency moves to v5. The last known
good revision is v4. The first confirmed failure is v6. Either v5 or v6
could have introduced the defect. The demo reports both. Recover the
dependency or construct a faithful substitute before narrowing it further.

**Try it.** Predict the result at 4,999p, 5,000p and 5,001p for each
comparison. Only the middle input distinguishes the two. The repair is
to include equality and keep all three cases as a regression test.

## Use the idea on your own history

Choose a known good revision and a reliably failing one. Put a small
deterministic probe outside a disposable checkout, test its exit codes
on both endpoints and then run the search there.

```sh
git bisect start BAD_REVISION GOOD_REVISION
git bisect run python ../probe.py
git bisect log
git bisect reset
```

Replace the placeholders with your own revisions. Use only code you
trust in an isolated checkout. This search assumes a transition from
good to bad across the range. If the symptom is intermittent or was
fixed and reintroduced, narrow the interval and reproduce it first.

The reusable part is the test, especially its distinction between a
failed assertion and a missing prerequisite. Retain the log and a
before-and-after reproduction when proposing a fix.

[History generator](../../harness_lab/regression/__main__.py) ·
[Local checks](../../tests/test_regression.py) · [Project guide](../../README.md)
