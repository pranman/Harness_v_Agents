"""Check the first 48-build trial's accuracy interval from public counts alone."""

from collections import Counter
from itertools import product
import json
from pathlib import Path


REPORT = Path(__file__).resolve().parents[1] / "results" / "chapter-03-live.json"
GROUPS = ("short", "busy", "double", "truncated")
SIZE = 12
TOTAL = SIZE * len(GROUPS)


def interval(margins, overlaps):
    """Count every possible resample by its net number of wins for B."""
    ways = Counter({0: 1})  # Before the first draw, the only possible lead is zero.
    for (a, b), both in zip(margins, overlaps, strict=True):
        # A paired draw adds +1 for B alone, -1 for A alone, or zero for a tie.
        choices = {1: b - both, -1: a - both, 0: SIZE - a - b + 2 * both}
        for _ in range(SIZE):
            after = Counter()
            for lead, count in ways.items():
                for change, weight in choices.items():
                    after[lead + change] += count * weight
            ways = after

    # The central 95% runs from 1/40 to 39/40 of the cumulative weight.
    def percentile(fortieths):
        cumulative = 0
        for lead in sorted(ways):
            cumulative += ways[lead]
            if 40 * cumulative >= fortieths * SIZE ** TOTAL:
                return 100 * lead / TOTAL

    return [percentile(1), percentile(39)]


def check(report):
    groups = report["by_group"]
    if report["builds"] != TOTAL or set(groups) != set(GROUPS):
        raise ValueError("Expected the first trial's four groups of 12 builds")
    margins = [(groups[g]["A"]["exact"], groups[g]["B"]["exact"]) for g in GROUPS]
    comparison = report["comparison"]
    for i, arm in enumerate("AB"):
        total = sum(pair[i] for pair in margins)
        if total != report["accounts"][arm]["exact"]:
            raise ValueError("Group counts disagree with the overall score")

    # In each group the overlap cannot exceed either score. If the scores
    # sum to more than 12, at least the excess must be right in both arms.
    ranges = [range(max(0, a + b - SIZE), min(a, b) + 1) for a, b in margins]
    results = {}
    for overlaps in product(*ranges):
        if any(report["accounts"][arm]["exact"] - sum(overlaps) != comparison[f"exact_{arm}_only"]
               for arm in "AB"):
            continue
        bounds = interval(margins, overlaps)
        if bounds != comparison["exact_interval"]:
            raise ValueError(f"Overlap {overlaps} gives {bounds}, different from the report")
        results[overlaps] = bounds
    if not results:
        raise ValueError("No overlap fits the published pair counts")
    return results


if __name__ == "__main__":
    results = check(json.loads(REPORT.read_text(encoding="utf-8")))
    print("Both right in each group", *GROUPS)
    for overlaps, (low, high) in results.items():
        print(f"{overlaps}   B minus A   {low:+.1f} to {high:+.1f} percentage points")
