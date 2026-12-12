"""Summarise whole build pairs, including requests that failed or needed repair."""

from collections import Counter
import random

from harness_lab.triage.analysis import reduction, score
from .cases import GROUPS


ARMS = ("A2", "B2", "D2", "B1")
KEYS = ("diagnosed", "review", "guess", "unnecessary", "wrong", "failure", "exact",
        "calls", "input_tokens", "cached_tokens", "cache_write_tokens", "output_tokens",
        "standard_nanos", "uncached_nanos", "bound_nanos", "unknown_usage", "local_ns", "provider_ns",
        "provider_error", "trace", "search", "repair", "limit", "no_calls")


def paired(groups):
    rng = random.Random(604)
    draws, savings = [], []
    for _ in range(10_000):
        pairs = [rng.choice(group) for group in groups for _ in group]
        delta, a, b, na, nb = map(sum, zip(*pairs))
        draws.append(100 * delta / 60)
        savings.append(reduction(a, b, na, nb))
    draws.sort()
    costs = None
    if None not in savings:
        savings.sort()
        costs = [savings[250], savings[-251]]
    return [draws[250], draws[-251]], costs


def efficiency(a, b, interval, complete):
    """Secondary endpoint added after practice and before confirmation."""
    passed = (complete and interval is not None and interval[0] > 20
              and b["exact"] >= a["exact"] >= 54 and not b["guess"])
    values = dict(savings_interval=interval if complete else None, passed=passed)
    for price in ("standard", "uncached"):
        ratio = reduction(a[price + "_nanos"], b[price + "_nanos"], a["diagnosed"], b["diagnosed"])
        values[price + "_reduction_pct"] = ratio if complete else None
    return values


def summarize(cases, journal, meta, *, development):
    accounts = {a: Counter() for a in ARMS}
    by_group = {g: Counter() for g in GROUPS}
    deltas = {g: [] for g in GROUPS}
    pairs, clean = Counter(), Counter()
    statuses = {a: Counter() for a in ARMS}
    for (_, case), records in zip(cases, journal, strict=True):
        scores = {}
        for arm in ARMS:
            record = records[arm]
            row = score(case, record)
            row.update(record["actions"])
            row["no_calls"] = int(row["calls"] == 0)
            for entry in record["requests"]:
                statuses[arm][entry["status"]] += 1
                row["provider_error"] += entry["status"] == "provider_error"
            accounts[arm].update(row)
            scores[arm] = row
            by_group[case.group][arm] += row["exact"]
        a, b = scores["A2"], scores["B2"]
        delta = b["exact"] - a["exact"]
        pairs["B2_only" if delta > 0 else "A2_only" if delta < 0 else "equal"] += 1
        deltas[case.group].append((delta, a["standard_nanos"], b["standard_nanos"],
                                   a["diagnosed"], b["diagnosed"]))
        if not a["provider_error"] and not b["provider_error"]:
            clean.update(dict(builds=1, A2=a["exact"], B2=b["exact"]))
    n = len(cases)
    if not development and any(len(group) != 12 for group in deltas.values()):
        raise ValueError("Incomplete comparison")
    if sum(row["bound_nanos"] for row in accounts.values()) != meta["bound_nanos"]:
        raise ValueError("Ledger mismatch")
    interval, costs = (None, None) if development else paired(list(deltas.values()))
    b = accounts["B2"]
    complete = meta["stop"] is None and not any(row["unknown_usage"] for row in accounts.values())
    win = (complete and not development and b["exact"] >= .9 * n and not b["guess"] and interval[0] > 10)
    return dict(**meta, format="aggregate-only", development=development, builds=n,
                accounts={a: {key: accounts[a][key] for key in KEYS} for a in ARMS},
                exact_by_group=by_group, statuses=statuses, log_lines=sum(len(c.ticket.log) for _, c in cases),
                pairs={name: pairs[name] for name in ("A2_only", "B2_only", "equal")},
                pairs_without_provider_error=clean, delta_points=100 * (b["exact"] - accounts["A2"]["exact"]) / n,
                interval=interval, superiority=win if not development else None, total_cost_usd=None,
                secondary=None if development else efficiency(accounts["A2"], b, costs, complete))
