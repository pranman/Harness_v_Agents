"""Independent scoring after both arms have finished and their artifacts are frozen."""

from collections import Counter

from harness_lab.matrix.summary import interval
from harness_lab.matrix.trial import digest
from public_lab.checks import INPUTS, PUBLIC, HELD

from . import meter, pack, record, trial
from .scoring import classify


OUTCOMES = ("clean", "solved", "joint", "guard", "detects", "accepts_fixed",
            "own_pass", "partial", "regression", "invalid", "errors", "false_failure")


def outcomes(branch, grade):
    task = branch["task"]
    expected = [f"{task}/{suite}/{i+1}" for suite in PUBLIC + HELD
                for i in range(len(INPUTS[task][suite]))]
    rows = grade["checks"]
    if (not expected or [r["id"] for r in rows] != expected
            or any(type(r["passed"]) is not bool for r in rows)):
        raise ValueError("Expected the full independent patch suite")
    solved = bool(branch["patch"]) and all(r["passed"] for r in rows)
    tests = grade["tests"]
    if (set(tests) != {"base", "fixed", "submission", "partial", "regression"}
            or any(not group or any(r["status"] not in pack.STATUSES for r in group)
                   for group in tests.values())
            or classify(tests) != grade["quality"]):
        raise ValueError("Inconsistent authored-test classification")
    base, fixed = tests["base"], tests["fixed"]
    accepts = bool(branch["tests"]) and trial.green(fixed)
    owns = bool(branch["patch"] and branch["tests"]) and trial.green(tests["submission"])
    same = [r["name"] for r in base] == [r["name"] for r in fixed]
    detects = any(q["kind"] == "reproducer" for q in grade["quality"])
    guard = any(q["kind"] == "guard" for q in grade["quality"])
    clean = detects and accepts and same and all(r["status"] in ("pass", "assertion") for r in base)
    caught = {k for q in grade["quality"] for k in q["caught"]} if clean else set()
    return dict(model=branch["model"], task=task, arm=branch["arm"],
                solved=solved, clean=clean, joint=clean and solved and owns,
                accepts_fixed=accepts, detects=detects, guard=guard, own_pass=owns,
                partial="partial" in caught, regression="regression" in caught,
                invalid=any(r["status"] == "invalid" for r in base + fixed),
                errors=any(r["status"] == "error" for r in base + fixed),
                false_failure=any(r["status"] == "assertion" for r in fixed),
                tests=sum(r["name"] != "<suite>" for r in base),
                checks_passed=sum(r["passed"] for r in rows), checks=len(rows))


def summarize(model, frozen, scores):
    data = dict(model=model, agent={}, harness={}, paired={})
    for arm in trial.ARMS:
        def match(row):
            return row["model"] == model and row["arm"] == arm

        branches = list(filter(match, frozen["branches"]))
        rows = list(filter(match, scores))
        events = [frozen["events"][s["call"] - 1] for b in branches for s in b["steps"]]
        runs = [r for b in branches for r in b["runs"].values()]
        data[arm] = dict(n=len(rows), **{k: sum(r[k] for r in rows) for k in OUTCOMES},
                         tests=sum(r["tests"] for r in rows), guest_runs=len(runs),
                         locked=sum(bool(b["locked"]) for b in branches),
                         earlier=sum(bool(b["selected"] and b["selected"] < len(b["steps"]))
                                     for b in branches),
                         no_tests=sum(not b["tests"] for b in branches),
                         no_patch=sum(not b["patch"] for b in branches),
                         malformed=sum(e["action"] is None and e["bill"]["status"] == "returned"
                                       for e in events),
                         stops=dict(Counter(b["stop"] for b in branches)),
                         request_ns=sum(e["elapsed_ns"] for e in events),
                         test_ns=sum(r["elapsed_ns"] for r in runs),
                         **meter.charges([e["bill"] for e in events]))
    for key in ("clean", "solved", "joint", "partial", "regression"):
        values = {(r["task"], r["arm"]): r[key] for r in scores if r["model"] == model}
        paired = Counter((values[t, "agent"], values[t, "harness"]) for t in pack.task_ids())
        a, h = paired[True, False], paired[False, True]
        data["paired"][key] = dict(both=paired[True, True], neither=paired[False, False],
                                   agent_only=a, harness_only=h, ci_pp=interval(a, h, 8))
    return data


def grade_one(branch):
    return pack.grade(branch["task"], branch["tests"], branch["patch"])


def report(frozen, archived=None, *, full=False, executor=None):
    if full and archived is not None:
        raise ValueError("A full replay cannot take cached grades")
    reg = record.check(full)
    pool = executor if full else None
    prior = record.replay(frozen["practice"], reg, practice=True, full=full, executor=pool)
    record.replay(frozen, reg, prior=prior, full=full, executor=pool)
    if archived is not None and len(archived) != len(frozen["branches"]):
        raise ValueError("Missing assignments")
    grades, scores = [], []
    run = executor.map if executor else map
    results = run(grade_one, frozen["branches"]) if archived is None else archived
    for i, (branch, grade) in enumerate(zip(frozen["branches"], results, strict=True)):
        grades.append(grade)
        scores.append(outcomes(branch, grade))
        if archived is None and (i+1) % 8 == 0:
            print("Local grades", i+1, "of", len(frozen["branches"]), flush=True)
    rows = [summarize(m, frozen, scores) for m in meter.MODELS]
    practice = [e["bill"] for e in frozen["practice"]["events"]]
    bills = [e["bill"] for e in frozen["events"]]
    data = dict(frozen=frozen, freeze_sha256=digest(frozen), rows=rows, grades=grades, scores=scores,
                complete=not frozen["stop"] and all(b["status"] == "returned" for b in bills),
                evaluation=meter.charges(bills), practice=meter.charges(practice),
                physical=meter.charges(practice + bills),
                cumulative_bound_nanos=meter.PRIOR + frozen["bound_nanos"])
    return dict(data, result_sha256=digest(data))
