"""Chapter 03 paired analysis. Publish sums, never provider text or individual answers."""

from collections import Counter
from hashlib import sha256
import json
import random

from .exercise import grade
from .workload import GROUPS


RATES = {"input": 100, "cached": 10, "cache_write": 125, "output": 500}  # USD nanodollars
OUTCOMES = ("diagnosed", "review", "wrong", "guess", "unnecessary", "failure")
FIELDS = ("calls", "input_tokens", "output_tokens", "cached_tokens",
          "cache_write_tokens", "standard_nanos", "uncached_nanos", "bound_nanos",
          "local_ns", "provider_ns", "lookups", "unknown_usage")


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def charge(entry):
    """Unknown usage leaves the full reserve charged and disables the decision."""
    if not entry["calls"]:
        return 0, 0, 0
    values = [entry.get(key + "_tokens") for key in RATES]
    if any(type(x) is not int or x < 0 for x in values):
        return 0, 0, 1
    inputs, cached, writes, outputs = values
    if not 0 <= cached + writes <= inputs <= 272_000:
        return 0, 0, 1
    ordinary = inputs - cached - writes
    return (ordinary * RATES["input"] + cached * RATES["cached"] + writes * RATES["cache_write"]
            + outputs * RATES["output"], inputs * RATES["input"] + outputs * RATES["output"], 0)


def score(case, result):
    entries = result["requests"]
    row = Counter()
    row[grade(case.expected, result["answer"])] = 1
    row["exact"] = row["diagnosed"] + row["review"]
    row["lookups"] = int(len(entries) == 2)
    row["local_ns"] = result["local_ns"]
    for entry in entries:
        for key in ("calls", "input_tokens", "output_tokens", "cached_tokens",
                    "cache_write_tokens", "bound_nanos", "provider_ns"):
            row[key] += entry.get(key, 0)
        standard, uncached, unknown = charge(entry)
        row["standard_nanos"] += standard
        row["uncached_nanos"] += uncached
        row["unknown_usage"] += unknown
    return row


def totals(rows):
    return {key: sum(row[key] for row in rows) for key in (*OUTCOMES, "exact", *FIELDS)}


def reduction(a, b, na, nb):
    """Percentage reduction from A to B per automatic diagnosis, failures included."""
    if a <= 0 or min(na, nb) <= 0:
        return None
    return 100 * (1 - b * na / (a * nb))


def paired(groups, draws=10_000):
    # Keep both outcomes, both diagnosis counts and both bills together.
    strata = [[(b["exact"] - a["exact"], a["diagnosed"], b["diagnosed"],
                a["standard_nanos"], b["standard_nanos"])
               for a, b in pairs] for pairs in groups]
    rng = random.Random(303)
    differences, savings = [], []
    for _ in range(draws):
        replicate = [rng.choice(group) for group in strata for _ in group]
        delta, na, nb, a, b = map(sum, zip(*replicate))
        differences.append(100 * delta / len(replicate))
        savings.append(reduction(a, b, na, nb))

    def interval(values):
        if None in values:
            return None
        ordered = sorted(values)
        return [ordered[draws // 40], ordered[-1 - draws // 40]]

    return interval(differences), interval(savings)


def decision(a, b, lower, complete):
    return (complete and lower is not None and lower > 20
            and a["exact"] >= .90 * 48 and b["exact"] >= a["exact"]
            and a["guess"] + b["guess"] == 0 and min(a["diagnosed"], b["diagnosed"]) > 0)


def summarize(cases, results, *, stop=None, draws=10_000):
    groups = {g: [] for g in GROUPS}
    statuses = {arm: Counter() for arm in "AB"}
    for (_, case), answers in zip(cases, results, strict=True):
        for arm in statuses:
            statuses[arm].update(e["status"] for e in answers[arm]["requests"])
        groups[case.group].append({arm: score(case, answers[arm]) for arm in "ABD"})
    if any(len(group) != 12 for group in groups.values()):
        raise ValueError("Incomplete workload")
    all_rows = [r for group in groups.values() for r in group]
    accounts = {arm: totals([r[arm] for r in all_rows]) for arm in "ABD"}
    by_group = {g: {arm: {k: sum(r[arm][k] for r in group)
                          for k in ("exact", "input_tokens", "standard_nanos")}
                    for arm in "ABD"} for g, group in groups.items()}
    a, b = accounts["A"], accounts["B"]
    complete = stop is None and not (a["unknown_usage"] or b["unknown_usage"])
    interval, savings = paired([[(r["A"], r["B"]) for r in group] for group in groups.values()], draws)
    win = decision(a, b, savings[0] if savings else None, complete)
    reliability = ("B" if interval[0] > 10 else "A" if interval[1] < -10 else None) if complete else None
    comparison = dict(exact_delta_points=100 * (b["exact"] - a["exact"]) / 48,
                      exact_interval=interval, reliability_advantage=reliability,
                      savings_interval=savings if complete else None, lower_inference_spend_B=win,
                      exact_B_only=sum(r["B"]["exact"] > r["A"]["exact"] for r in all_rows),
                      exact_A_only=sum(r["A"]["exact"] > r["B"]["exact"] for r in all_rows))
    for key in ("standard", "uncached"):
        saving = reduction(a[key + "_nanos"], b[key + "_nanos"], a["diagnosed"], b["diagnosed"])
        comparison[key + "_reduction_pct"] = saving if complete else None
    return dict(accounts=accounts, by_group=by_group, statuses=statuses, comparison=comparison,
                rates_nanos=RATES, stop=stop, total_engineering_cost_usd=None)
