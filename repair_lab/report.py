"""Replay the submitted plans, choices and metering before opening the test set."""

from collections import Counter
from datetime import date
import re

from harness_lab.matrix.meter import MODELS, bound
from harness_lab.matrix.summary import charges, interval
from harness_lab.matrix.trial import digest

from . import compat
from .trial import ARMS, LIMIT, N, PRIOR, collect, registration

FIELDS = {"input_tokens", "output_tokens", "cached_tokens", "cache_write_tokens",
          "reasoning_tokens", "cost_nanos"}


def validate_bill(entry, model, number, spent, budget):
    required = {"status", "number", "model", "bound_nanos"}
    if "cost_nanos" in entry:
        required |= FIELDS
        if entry["status"] not in ("returned", "incomplete", "invalid_text", "provider_error"):
            raise ValueError("Inconsistent metered status")
    elif entry["status"] not in ("timeout", "settings_mismatch", "provider_error"):
        code = entry["status"].removeprefix("http_")
        if not (entry["status"].startswith("http_") and len(code) == 3 and code.isdigit()):
            raise ValueError("Unknown status")
    if (set(entry) != required or entry["number"] != number or entry["model"] != model
            or spent + bound(model) > budget):
        raise ValueError("Invalid reservation or assignment")
    # Recompute from tokens and the registered prices, including unmetered calls.
    return spent + charges([entry])["bound_nanos"]


def practice_bound(entries, budget):
    if len(entries) != len(MODELS) or not 0 < budget <= LIMIT:
        raise ValueError("Incomplete practice or invalid campaign budget")
    spent = 0
    for number, (model, entry) in enumerate(zip(MODELS, entries, strict=True), 1):
        if entry["status"] != "returned":
            raise ValueError("Practice failed")
        spent = validate_bill(entry, model, number, spent, budget)
    return spent


def replay(frozen):
    allowed = {"events", "assignments", "seal", "scoring_seed", "stop", "practice",
               "python", "date", "elapsed_ms", "bound_nanos", "budget_nanos"}
    if (set(frozen) != allowed or not re.fullmatch(r"\d+\.\d+\.\d+", frozen["python"])
            or date.fromisoformat(frozen["date"]).isoformat() != frozen["date"]
            or type(frozen["elapsed_ms"]) not in (int, float) or not 0 <= frozen["elapsed_ms"] < 1e10
            or type(frozen["scoring_seed"]) is not int or not 0 <= frozen["scoring_seed"] < 2**64
            or type(frozen["seal"]["seed"]) is not int or not 0 <= frozen["seal"]["seed"] < 2**48):
        raise ValueError("Unexpected freeze fields")
    seal, budget = frozen["seal"], frozen["budget_nanos"]
    if registration(seal["seed"], frozen["scoring_seed"]) != seal:
        raise ValueError("Trial digest mismatch")
    spent = practice_bound(frozen["practice"], budget)
    events = frozen["events"]
    index = 0
    stopped = None

    def request(ticket, model, text):
        nonlocal index, spent, stopped
        if stopped:
            return None
        if spent + bound(model) > budget:
            stopped = "budget_stop"
            return None
        if index >= len(events):
            raise ValueError("Truncated request stream")
        event = events[index]
        index += 1
        if (set(event) != {"bill", "plan", "requested", "prompt_sha256", "elapsed_ns"}
                or type(event["requested"]) is not bool or type(event["elapsed_ns"]) is not int
                or event["elapsed_ns"] < 0 or event["prompt_sha256"] != digest(text)):
            raise ValueError("Unexpected event")
        bill = event["bill"]
        spent = validate_bill(bill, model, index, spent, budget)
        if "cost_nanos" not in bill or bill["status"] == "provider_error":
            stopped = bill["status"]
        if bill["status"] != "returned" and (event["plan"] is not None or event["requested"]):
            raise ValueError("No proposal on a failed request")
        if event["plan"] is not None:
            check = compat.assess(ticket, event["plan"], probes=False)
            if not check.valid or event["plan"] != check.canonical:
                raise ValueError("Non-canonical plan")
        return event

    regenerated = collect(seal["seed"], request)
    if (index != len(events) or regenerated["assignments"] != frozen["assignments"]
            or stopped != frozen["stop"] or spent != frozen["bound_nanos"]):
        raise ValueError("Trial order, selections, stop or spending do not replay")


def usage(events, calls):
    included = [events[i - 1] for i in calls]
    return dict(**charges([e["bill"] for e in included]),
                elapsed_ms=round(sum(e["elapsed_ns"] for e in included) / 1e6, 3))


def outcomes(grades, initial=None):
    result = dict(accepted=sum(g.passed for g in grades), feature=sum(g.feature for g in grades),
                  preservation=sum(g.preservation for g in grades))
    if initial is not None:
        paired = list(zip(initial, grades, strict=True))
        result.update(gains=sum(not before.passed and now.passed for before, now in paired),
                      losses=sum(before.passed and not now.passed for before, now in paired))
    return result


def summarize(model, pairs, events, grades):
    def grade(number):
        return grades[number] if number else compat.Grade(False, False)

    starts = [pair["optional"]["steps"][:1] for pair in pairs]
    initial = [grade(steps[0]["call"] if steps else None) for steps in starts]
    first = outcomes(initial)
    first.update(usage(events, [s[0]["call"] for s in starts if s]))
    row = dict(model=model, n=len(pairs), first=first)
    accepted = {}
    for arm in ARMS:
        runs = [pair[arm] for pair in pairs]
        steps = [s for run in runs for s in run["steps"]]
        last = [grade(r["steps"][-1]["call"] if r["steps"] else None) for r in runs]
        gated = [grade(r["gated"]) for r in runs]
        accepted[arm] = [g.passed for g in last]
        transitions = [(s, nxt) for r in runs for s, nxt in zip(r["steps"], r["steps"][1:])]
        informative = [(s, nxt) for s, nxt in transitions if s["informative"]]
        row[arm] = dict(
            last=outcomes(last, initial), gated=outcomes(gated, initial),
            **usage(events, [s["call"] for s in steps]),
            available=sum(s["available"] for s in steps),
            requested=sum(s["requested"] and s["available"] for s in steps),
            probes=sum(s["ran"] for s in steps),
            informative=sum(s["informative"] for s in steps),
            repaired_after_probe=len(informative),
            gained_after_probe=sum(not grade(s["call"]).passed and grade(n["call"]).passed
                                   for s, n in informative),
            lost_after_probe=sum(grade(s["call"]).passed and not grade(n["call"]).passed
                                 for s, n in informative),
            verification_suites=sum(r["verification_suites"] for r in runs),
            invalid=sum(not s["available"] and events[s["call"]-1]["bill"]["status"] == "returned"
                        for s in steps),
            revisions=len(transitions), switches=sum(s["replace"] for _, s in transitions),
            rejections=sum(not s["replace"] for _, s in transitions),
            stops=dict(Counter(r["stop"] for r in runs)),
            blocked_regressions=sum(not a.passed and b.passed for a, b in zip(last, gated)),
            rejected_gains=sum(a.passed and not b.passed for a, b in zip(last, gated)))
    table = Counter(zip(accepted["optional"], accepted["automatic"], strict=True))
    optional, automatic = table[True, False], table[False, True]
    row["paired"] = dict(both=table[True, True], optional_only=optional, automatic_only=automatic,
                         neither=table[False, False], ci_pp=interval(optional, automatic, len(pairs)))
    return row


def report(frozen):
    """Only a complete, replayable freeze may be graded. All assignments stay in."""
    replay(frozen)
    tickets = {t.index: t for t in compat.tickets(frozen["seal"]["seed"], N)}
    assignments, events = frozen["assignments"], frozen["events"]
    grades = {}
    for pair in assignments:
        for arm in ARMS:
            for step in pair[arm]["steps"]:
                i = step["call"]
                if i not in grades:
                    grades[i] = compat.grade_details(tickets[pair["ticket"]], events[i-1]["plan"],
                                                     frozen["scoring_seed"])
    rows = [summarize(model, [p for p in assignments if p["model"] == model], events, grades)
            for model in MODELS]
    physical = charges([*frozen["practice"], *(e["bill"] for e in events)])
    accepted = [dict(feature=g.feature, preservation=g.preservation, accepted=g.passed)
                for _, g in sorted(grades.items())]
    result = dict(frozen=frozen, freeze_sha256=digest(frozen), rows=rows, grades=accepted,
                  physical=physical, complete=frozen["stop"] is None, prior_bound_nanos=PRIOR,
                  cumulative_bound_nanos=PRIOR + physical["bound_nanos"])
    return dict(result, result_sha256=digest(result))
