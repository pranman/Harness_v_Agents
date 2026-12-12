# 08 · When is it worth building a set?

Each time a shipment request comes in, I need to check its product
IDs against a list of eligible ones. If most of the matches are near
the top of the list, scanning it might be quicker than building a set
for every request.

Run from the project root with Python 3.11+. The [local experiment](../../harness_lab/performance.py)
uses the standard library. It measures your machine each time.

```sh
python -m harness_lab.performance
python -m harness_lab.performance --samples 15
```

## Keeping the shipment lines in order <a id="reject-a-tempting-shortcut"></a>

For the request `[3, 1, 3, 9]` and eligible IDs `[1, 2, 3]`, I need
`[3, 1, 3]`. Taking the sorted intersection gives me `[1, 3]`.
I’ve lost one of the lines for product 3 and moved the other one.

I used the set just to look up eligible IDs, keeping the original
list of shipment lines in order. The script checks the result against
a list scan before timing either version.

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

The two runs I’m interested in are `first hit` and `last hit`.
Both have 200 shipment lines and 1,000 eligible IDs. In one, the
list scan checks a single ID each time. In the other it checks all
1,000. The second command takes 15 samples of each. Other work on
the machine can affect the spread of the timings.

## The cost of a whole request <a id="apply-the-comparison-to-your-own-code"></a>

To decide which version to put in a service, I’d need to know how big
the requests were and how often the IDs matched. I’d use that mix of
requests to time the whole endpoint. If I could reuse the set between calls, I’d
time that separately and allow for the memory it took and the work
of updating it when the catalogue changed.

I’d keep the check on the ordered results separate from the timings
so that it gave the same answer on a busy machine.

[Local checks](../../tests/test_performance.py) · [Project guide](../../README.md)
