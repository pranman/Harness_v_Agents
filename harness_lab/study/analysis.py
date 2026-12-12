"""Matched observations. Never attach forecast prices to experimental records."""

from collections import Counter
from itertools import combinations
from random import Random
from statistics import mean

from harness_lab.payments.check import check


def _counts(rows):
    totals = Counter(row["grade"] for row in rows)
    return {name: totals[name] for name in ("automatic", "review", "failure", "unsafe")}


def _attempts(rows):
    return [a for row in rows for a in row["attempts"]]


def _account(rows, builds, quality):
    counts = _counts(rows)
    decisions = _attempts(builds + rows)
    meets_bar = (counts["unsafe"] <= quality["maximum_unsafe"]
                 and counts["automatic"] / len(rows) >= quality["minimum_automatic"])
    return {
        "automatic_by_repeat": [_counts([r for r in rows if r["repeat"] == n])["automatic"]
                                for n in sorted({r["repeat"] for r in rows})],
        "missed_calls": sum(row["missed"] for row in rows),
        "unnecessary_reviews": sum(row["unnecessary_reviews"] for row in rows),
        "missing_reviews": sum(row["missing_reviews"] for row in rows),
        "assisted_completions": 0,
        "meets_bar": meets_bar,
        "attempts": len(decisions),
        "attempts_rejected": sum(a["result"] != "accepted" for a in decisions),
        "build_ns": sum(a["elapsed_ns"] for a in _attempts(builds)),
        "ticket_decision_ns": sum(a["elapsed_ns"] for a in _attempts(rows)),
        "execution_ns": sum(r["execution_ns"] for r in rows),
        "grading_ns": sum(r["grading_ns"] for r in rows),
        "model_bound_nanos": sum(a["usage"]["bound_nanos"] for a in decisions),
        "model_cost_usd": None if any(a["usage"]["calls"] for a in decisions) else 0,
        "engineering_minutes": None, "compute_cost_usd": None, "maintenance_usd": None,
        "review_minutes": None, "repair_minutes": None,
        "total_cost_usd": None, "cost_per_automatic_usd": None,
    }


def paired(rows, left, right):
    # Match within repeat, then resample whole services with both repeats
    # together. A 1,000-file batch gets exactly one vote in the full analysis.
    pairs = {(r["ticket"], r["repeat"], r["arm"]): int(r["grade"] == "automatic")
             for r in rows if r["arm"] in (left, right)}
    services = sorted({key[0] for key in pairs})
    repeats = sorted({key[1] for key in pairs})
    differences = [mean(pairs[s, n, left] - pairs[s, n, right] for n in repeats)
                   for s in services]
    random = Random(17)
    draws = sorted(sum(random.choices(differences, k=len(services))) / len(services)
                   for _ in range(2000))
    return dict(services=len(services), automatic_delta_points=round(100 * mean(differences), 2),
                bootstrap_95_points=[round(100 * draws[i], 2) for i in (49, 1949)])


def analyse(record):
    rows = record["rows"]
    plan = record["protocol"]
    tickets = [{k: t[k] for k in ("id", "files", "calls")} for t in plan["workload"]]
    outcomes = [{k: row[k] for k in ("repeat", "arm", "ticket", "grade")} for row in rows]
    # Inspect originals independently of the proposed edits. An already migrated
    # file can pass a preservation test without exercising a single rewrite.
    patches = record["patches"]
    originals = {p["before"] for p in patches.values()}
    actionable = {src for src in originals if check(src, src, src).missed}
    migrations = {r["ticket"] for r in rows
                  if any(patches[k]["before"] in actionable for k in r["patches"])}
    mandatory = {r["ticket"] for r in rows
                 if any(patches[k]["verdict"]["reviews"] for k in r["patches"])}
    controls = {t["id"] for t in tickets} - migrations - mandatory
    arms = {}
    accounts = {}
    for arm in "ABCD":
        assigned = [row for row in rows if row["arm"] == arm]
        builds = [row for row in record["builds"] if row["arm"] == arm]
        calls = sum(a["usage"]["calls"] for a in _attempts(builds + assigned))
        arms[arm] = dict(**_counts(assigned), assigned=len(assigned), model_calls=calls)
        account = _account(assigned, builds, plan["quality"])
        tasks = [row for row in assigned if row["ticket"] in migrations]
        account["actionable_assignments"] = len(tasks)
        account["automatic_migrations"] = _counts(tasks)["automatic"]
        account["automatic_controls"] = sum(row["ticket"] in controls and row["grade"] == "automatic"
                                            for row in assigned)
        if not account["automatic_migrations"]:
            account["meets_bar"] = False
        accounts[arm] = account
    summary = dict(kind=record["kind"], repeats=plan["repeats"], tickets=tickets, arms=arms,
                   outcomes=outcomes, decision="inconclusive")
    groups = {"all": rows}
    if plan["cohort"] == "public replication":
        groups.update(scale=[r for r in rows if r["ticket"] == "batch"],
                      arrivals=[r for r in rows if r["ticket"] != "batch"])
    analysis = dict(accounts=accounts, observed_cost_crossover=None, comparisons={},
                    requires_review=sorted(mandatory), eligible_services=len(migrations - mandatory),
                    actionable_services=len(migrations), preservation_controls=sorted(controls),
                    assigned_services=len(tickets))
    for name, group in groups.items():
        analysis["comparisons"][name] = {
            "grades": {a: _counts([r for r in group if r["arm"] == a]) for a in "ABCD"},
            "paired": {a + "-" + b: paired(group, a, b) for a, b in combinations("ABCD", 2)},
        }
    return summary, analysis
