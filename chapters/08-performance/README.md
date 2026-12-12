# 08 · Is a faster filter worth keeping?

A shipment request lists product IDs. Keep every eligible line in its
original position relative to the others. Two lines with the same ID
must both survive. Is it worth building a set for every request?

Run from the project root with Python 3.11+. The [local experiment](../../harness_lab/performance.py)
uses the standard library. It measures your machine each time.

```sh
python -m harness_lab.performance
python -m harness_lab.performance --samples 15
```

## Reject a tempting shortcut

For request `[3, 1, 3, 9]` and eligible IDs `[1, 2, 3]`, the answer is
`[3, 1, 3]`. A sorted intersection produces `[1, 3]`. It both reorders
and loses a line. There is no reason to time that proposal.

The second proposal builds a set **only for membership tests** and
continues to iterate over the original lines. The demo compares each
ordered response with the simple list scan before collecting timings.

| Input | What the comparison exposes |
| --- | --- |
| Four lines and three eligible IDs | The cost of creating a set for a tiny request |
| 200 matches at the first position | A list scan can stop immediately |
| 200 matches at the last position | Every list lookup reaches the end |
| 200 missing IDs | Every lookup must establish absence |
| A mix of hits, misses and repeats | A different balance of setup and lookup work |

## Read the timings

Each sample times ten complete calls and divides by ten. The output
gives the median and the observed minimum and maximum in microseconds
per call. The order of methods alternates. Both receive prepared inputs.
Building the set happens inside each timed call. The range describes
these samples and provides no guarantee for future traffic.

**Try it.** Compare first and last hits. The request sizes are identical.
Does the same method win both? Increase the sample count and check how
stable that answer is. Close unrelated heavy applications if the ranges
vary widely.

## Apply the comparison to your own code

Choose representative sizes and match rates from your workload. Check
exact results first. Include any setup that happens on each request.
If an index can be reused, time that as a separate design and account
for memory and invalidation. Weight the results by actual request mix,
then measure the complete endpoint before committing to a change.
Keep correctness tests deterministic. A busy laptop should never
fail them for running slowly.

[Local checks](../../tests/test_performance.py) · [Project guide](../../README.md)
