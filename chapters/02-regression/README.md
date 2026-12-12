# 02 · Which change broke free delivery?

A £50 basket used to qualify for free delivery. Now checkout adds £3.99.
I’ve put seven revisions in this example. The most recent change was to
the wording of the order confirmation. I used `git bisect` to find the
one that changed the price.

Run these commands at the project root with Python 3.11+ and Git 2.28+
on your path. They use a fictional history with no remote. Each run
constructs and removes a temporary repository. Your working tree and
Git settings stay untouched.

```sh
python -m harness_lab.regression
python -m harness_lab.regression --gap
```

## A basket worth exactly £50 <a id="turn-a-complaint-into-a-test"></a>

I used a basket worth exactly 5,000 pence. A larger basket would qualify
for free delivery under either rule. The [probe](../../harness_lab/regression/probe.py)
sits outside the checkout so Git runs the same test at each step.
Revision 1 charges 5,000p and revision 7 charges 5,399p. The exit codes
tell `git bisect run` what to do with the revisions in between.

| Probe exit | Evidence | Decision |
| --- | --- | --- |
| 0 | Total equals 5,000p | Mark good |
| 1 | Checkout ran and charged a different total | Mark bad |
| 125 | A known dependency is missing | Skip this revision |
| 128 | The probe itself failed unexpectedly | Abort and fix the test |

Revision 4 is missing a module. If I’d treated every error as a failed
test, I’d have blamed that revision even though checkout never ran.
Revision 5 still gives free delivery. The first run identifies **v6**,
tests its parent again and shows the one-character change.

```diff
-    if basket >= 5000:
+    if basket > 5000:
```

## What does the skipped revision change?

In the second run the missing dependency moves to v5. The last known
good revision is v4. The first confirmed failure is v6. Either v5 or v6
could have introduced the defect. I’d need the dependency or a faithful
substitute to narrow it down any further.

At 4,999p and 5,001p both revisions of the rule agree. At 5,000p the
original gives free delivery and the new one adds £3.99. I’d keep all
three cases as regression tests when restoring the equality check.

## Running git bisect in a separate checkout <a id="use-the-idea-on-your-own-history"></a>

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

I’d keep the log and the cases that reproduce the problem before
and after a fix. I can reuse the test next time, including the check
for a missing dependency.

[History generator](../../harness_lab/regression/__main__.py) ·
[Local checks](../../tests/test_regression.py) · [Project guide](../../README.md)
