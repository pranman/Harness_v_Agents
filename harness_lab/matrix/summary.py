"""Regrade the private journal offline. Emit aggregate counts only."""

from collections import Counter, defaultdict
import json

from .meter import MODELS, PRIVATE, RATES, account, bound
from .practice import audit
from .trial import ARMS, CHAPTERS, TURNS, digest, read, save, workload


def interval(agent_only, harness_only, n):
    """Exact empirical paired bootstrap. Integer weights avoid Monte Carlo error."""
    outcomes = {-1: agent_only, 0: n - agent_only - harness_only, 1: harness_only}
    counts = {0: 1}
    for _ in range(n):
        new = Counter()
        for previous, ways in counts.items():
            for delta, frequency in outcomes.items():
                new[previous + delta] += ways * frequency
        counts = new

    def quantile(numerator):
        cumulative = 0
        for value in sorted(counts):
            cumulative += counts[value]
            if 40 * cumulative >= numerator * n**n:
                return round(100 * value / n, 6)

    return [quantile(1), quantile(39)]


def grade(case, answer):
    if not answer:
        return "failed"
    if answer == "REVIEW":
        return "correct_reviews" if case.needs_review else "extra_reviews"
    if case.needs_review:
        return "guesses"
    return "solved" if case.check(answer) else "wrong"


def charges(entries):
    statuses = Counter(entry["status"] for entry in entries)
    tokens = Counter()
    for entry in entries:
        if "cost_nanos" not in entry:
            if entry["bound_nanos"] != bound(entry["model"]):
                raise ValueError("Missing usage reserve")
            tokens["unknown_calls"] += 1
        else:
            usage = dict(input_tokens=entry["input_tokens"], output_tokens=entry["output_tokens"],
                         input_tokens_details={k: entry[k] for k in ("cached_tokens", "cache_write_tokens")},
                         output_tokens_details={"reasoning_tokens": entry["reasoning_tokens"]})
            bill = account(entry["model"], usage)
            if not all(entry[k] == value for k, value in bill.items()):
                raise ValueError("Invalid charge")
            tokens.update(bill)
    keys = ("input_tokens", "output_tokens", "reasoning_tokens", "cached_tokens",
            "cache_write_tokens", "unknown_calls")
    return dict(calls=len(entries), statuses=dict(statuses),
                **{k: tokens[k] for k in keys}, metered_nanos=tokens["cost_nanos"],
                cost_nanos=None if tokens["unknown_calls"] else tokens["cost_nanos"],
                bound_nanos=sum(e["bound_nanos"] for e in entries))


def totals(scores):
    counts = Counter(scores)
    keys = ("correct_reviews", "extra_reviews", "solved", "wrong", "guesses", "failed")
    return dict(exact=counts["correct_reviews"] + counts["solved"], **{k: counts[k] for k in keys})


def compare(chapter, model, pairs):
    n = len(pairs)
    cases = [case for case, _ in pairs]
    baseline = None
    if any(case.baseline is not None for case in cases):
        if any(case.baseline is None for case in cases):
            raise ValueError("Incomplete baseline")
        baseline = totals(grade(case, case.baseline) for case in cases)
    row = dict(chapter=chapter, model=model, n=n, needs_review=sum(c.needs_review for c in cases),
               baseline=baseline)
    exact = {}
    for arm in ARMS:
        records = [responses[arm] for _, responses in pairs]
        entries = [entry for record in records for entry in record["entries"]]
        scores = [grade(case, responses[arm]["decision"]) for case, responses in pairs]
        exact[arm] = [s in ("solved", "correct_reviews") for s in scores]
        row[arm] = dict(**totals(scores), **charges(entries),
                        elapsed_ms=round(sum(r["elapsed_ns"] for r in records) / 1e6, 3),
                        inspections=sum(len(r["opened"]) for r in records),
                        recommended=sum(case.recommended in r["opened"]
                                        for case, r in zip(cases, records, strict=True)))
    table = Counter(zip(exact["agent"], exact["harness"], strict=True))
    a, h = table[True, False], table[False, True]
    row["paired"] = dict(both=table[True, True], agent_only=a, harness_only=h,
                         neither=table[False, False],
                         ci_pp=None if chapter == "15" else interval(a, h, n))
    return row


def summarize(jobs, records, ledger, practice, meta, seal):
    grouped = defaultdict(list)
    for case, order in jobs:
        by_model = defaultdict(dict)
        for model, arm in order:
            record = next(records)
            if ((record["chapter"], record["index"], record["model"], record["arm"]) !=
                    (case.chapter, case.index, model, arm)):
                raise ValueError("Unexpected assignment")
            if not 0 <= len(record["calls"]) <= TURNS or not record["calls"] and not meta["stop"]:
                raise ValueError("Invalid call count")
            entries = [ledger.pop(number) for number in record["calls"]]
            if any(entry["model"] != model for entry in entries):
                raise ValueError("Model mismatch")
            if record["decision"] and (not entries or entries[-1]["status"] != "returned"):
                raise ValueError("Invalid completion")
            by_model[model][arm] = dict(record, entries=entries)
        for model in MODELS:
            grouped[case.chapter, model].append((case, by_model[model]))
    if next(records, None) is not None or ledger:
        raise ValueError("Unexpected journal records")
    rows = [compare(chapter, model, grouped[chapter, model])
            for chapter in CHAPTERS for model in MODELS]
    smoke = charges(list(practice.values()))
    total = smoke["bound_nanos"] + sum(row[a]["bound_nanos"] for row in rows for a in ARMS)
    if total != meta["bound_nanos"] or total > meta["budget_nanos"]:
        raise ValueError("Ledger mismatch")
    result = dict(protocol=1, models=MODELS, rates_nanos=RATES, seal=seal, practice=smoke,
                  rows=rows, **meta)
    return dict(result, aggregate_sha256=digest(result))


def replay():
    prepared = read(PRIVATE / "seal.json")
    seal, jobs = workload(prepared["seed"])
    if seal != prepared:
        raise ValueError("Source or cases changed")
    with (PRIVATE / "answers.jsonl").open(encoding="utf-8") as stream:
        return summarize(jobs, map(json.loads, stream), audit(PRIVATE / "ledger.jsonl"),
                         audit(PRIVATE / "practice.jsonl"), read(PRIVATE / "meta.json"), seal)


if __name__ == "__main__":
    path = PRIVATE / "aggregate.json"
    report = replay()
    if not path.exists():
        save(path, report)
    if read(path) != report:
        raise ValueError("Report differs")
    print(report["aggregate_sha256"])
