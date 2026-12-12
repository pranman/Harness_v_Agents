"""Freeze the public feedback run. Recompute decisions and score every candidate."""

from collections import Counter
from pathlib import Path

from harness_lab.matrix import meter
from harness_lab.matrix.summary import interval
from harness_lab.matrix.trial import digest, read

from . import billing, cases, trial


HERE = Path(__file__).resolve().parent
PRIVATE = meter.ROOT / ".study-local" / "public-trial"
REGISTRATION = HERE / "registration.json"
PUBLIC = meter.ROOT / "results" / "public-click.json"
ALL = cases.PUBLIC + cases.HELD


def registration(base):
    files = [HERE / "PROTOCOL.md", *HERE.glob("*.py"),
             *[meter.ROOT / path for path in (
                 "harness_lab/matrix/meter.py", "harness_lab/matrix/summary.py",
                 "harness_lab/matrix/trial.py", "harness_lab/study/provider.py",
                 "repair_lab/__main__.py")]]
    code = {p.relative_to(meter.ROOT).as_posix(): p.read_text("utf-8") for p in files}
    return dict(source_sha256=digest(code), tasks_sha256=digest(cases.manifest()),
                models=meter.MODELS, settings=billing.SETTINGS, rates_nanos=meter.RATES,
                per_call_reserve={k: billing.reserve(k) for k in meter.MODELS},
                timeout=billing.TIMEOUT, turns=trial.TURNS, cap_nanos=billing.LIMIT,
                prior_bound_nanos=billing.PRIOR, schedule=trial.schedule(), original=base)


def prepare():
    original = {}
    for task in [cases.PRACTICE, *cases.task_ids()]:
        rows = cases.evaluate(task, "[]", list(cases.PUBLIC))
        if not rows or any(r["passed"] != (r["suite"] == "preserve") for r in rows):
            raise ValueError(f"Unexpected original behavior for {task}")
        original[task] = dict(rows=rows, brief_sha256=digest(trial.brief(task, rows)))
    return registration(original)


def check_registration(full=False):
    reg = read(REGISTRATION)
    if reg != (prepare() if full else registration(reg["original"])):
        raise ValueError("Registered inputs, protocol or source changed")
    return reg


def validate_rows(task, suites, rows):
    identities = [(f"{task}/{s}/{n}", s) for s in suites
                  for n in range(1, 1 + len(cases.INPUTS[task][s]))]
    if (not identities or [(r["id"], r["suite"]) for r in rows] != identities
            or any(type(r["passed"]) is not bool for r in rows)):
        raise ValueError("Missing, reordered or unexpected checks")


def replay(frozen, full):
    """Check the ledger, shared calls, branch decisions and public feedback."""
    reg = check_registration(full)
    if digest(reg) != frozen["registration_sha256"]:
        raise ValueError("Wrong registration")
    smoke = frozen["practice"]
    if (smoke["registration_sha256"] != digest(reg)
            or [e["bill"]["model"] for e in smoke["events"]] != list(meter.MODELS)):
        raise ValueError("Missing practice")
    for event in smoke["events"]:
        if (event["bill"]["status"] != "returned" or not event["action"]
                or event["task"] != cases.PRACTICE or type(event["action"]["patch"]) is not list
                or event["action"] != trial.parse(trial.compact(event["action"]))):
            raise ValueError("Invalid practice")
        if full:
            text = trial.brief(cases.PRACTICE, reg["original"][cases.PRACTICE]["rows"])
            if event["prompt_sha256"] != digest(text + f"\nTurn 1 of {trial.TURNS}."):
                raise ValueError("Unexpected practice prompt")
    prior = billing.audit(smoke["journal"], smoke["events"])
    if prior != smoke["bound_nanos"]:
        raise ValueError("Practice budget mismatch")
    events = frozen["events"]
    total = billing.audit(frozen["journal"], events, prior)
    if total != frozen["bound_nanos"]:
        raise ValueError("Wrong campaign accounting")
    used = set()
    for job, pair in zip(reg["schedule"], frozen["pairs"], strict=True):
        def request(task, model, text, arm, turn):
            steps = pair[arm]["steps"]
            if len(steps) < turn and frozen["stop"]:
                return None
            number = steps[turn - 1]["call"]
            event = events[number - 1]
            if (number in used or event["bill"]["number"] != number
                    or event["bill"]["model"] != model or event["task"] != task
                    or event["elapsed_ns"] < 0 or (full and event["prompt_sha256"] != digest(text))
                    or event["action"] != trial.parse(trial.compact(event["action"]))):
                raise ValueError("Call does not match this branch")
            used.add(number)
            return event

        def evaluate(task, patch, suites):
            result = pair["tests"][digest([patch, suites])]
            validate_rows(task, suites, result["rows"])
            if (result["elapsed_ns"] < 0 or
                    (full and result["rows"] != cases.evaluate(task, trial.compact(patch), suites))):
                raise ValueError("Different public test result")
            return result

        base = reg["original"][job["task"]]["rows"]
        if trial.pair(job, base, request, evaluate, materialize=full) != pair:
            raise ValueError("Branch replay mismatch")
    if used != set(range(1, len(events) + 1)):
        raise ValueError("Unlinked requests")


def score(pairs, archived=None):
    """Only this post-freeze operation evaluates new submissions on withheld calls."""
    masks = {}

    def grade(task, candidate):
        if candidate is None:
            return None
        key = digest([task, candidate])
        if key not in masks:
            if archived is None:
                rows = cases.evaluate(task, trial.compact(candidate), list(ALL))
                validate_rows(task, ALL, rows)
                mask = {s: [int(r["passed"]) for r in rows if r["suite"] == s] for s in ALL}
            else:
                mask = archived[key]
                for s in ALL:
                    if (len(mask[s]) != len(cases.INPUTS[task][s])
                            or any(type(x) is not int or x not in (0, 1) for x in mask[s])):
                        raise ValueError("Bad case result")
            masks[key] = mask
        return key

    def solved(key):
        return key is not None and all(all(masks[key][s]) for s in ALL)

    controls = {task: grade(task, []) for task in cases.task_ids()}
    for key in controls.values():
        if any(any(v != int(s in ("preserve", "preservation")) for v in masks[key][s]) for s in ALL):
            raise ValueError("Base commit no longer separates repairs from preservation")
    grades = []
    for pair in pairs:
        task = pair["task"]
        row = dict(task=task, model=pair["model"])
        for arm in trial.ARMS:
            branch = pair[arm]
            keys = [grade(task, step["candidate"]) for step in branch["steps"]]
            selected = branch["selected"]
            key = keys[selected - 1] if selected else None
            row[arm] = dict(attempts=keys, selected=key, solved=solved(key),
                            last=solved(keys[-1]) if keys else False,
                            correction=bool(key and all(masks[key]["correction"])),
                            preservation=bool(key and all(masks[key]["preservation"])),
                            public_pass=bool(key and all(all(masks[key][s]) for s in cases.PUBLIC)))
        first = row["agent"]["attempts"][:1]
        if first != row["harness"]["attempts"][:1]:
            raise ValueError("First patch mismatch")
        row.update(first=bool(first and solved(first[0])))
        grades.append(row)
    return dict(controls=controls, masks=masks, grades=grades)


def summarize(model, pairs, events, grades):
    rows = [(p, r) for p, r in zip(pairs, grades, strict=True) if r["model"] == model]
    result = dict(model=model, n=len(rows), first=sum(r["first"] for _, r in rows))
    for arm in trial.ARMS:
        paths = [p[arm] for p, _ in rows]
        steps = [step for path in paths for step in path["steps"]]
        requests = [events[step["call"] - 1] for step in steps]
        local = [p["tests"][step["test"]] for p, _ in rows for step in p[arm]["steps"]
                 if step["test"]]
        counts = {k: sum(r[arm][k] for _, r in rows) for k in
                  ("solved", "last", "correction", "preservation", "public_pass")}
        actions = [e["action"] for e in requests if e["action"]]
        result[arm] = dict(**counts, gained=sum(not r["first"] and r[arm]["solved"] for _, r in rows),
                           lost=sum(r["first"] and not r[arm]["solved"] for _, r in rows),
                           saved=sum(r[arm]["solved"] and not r[arm]["last"] for _, r in rows),
                           rejected=sum(r[arm]["last"] and not r[arm]["solved"] for _, r in rows),
                           retained_earlier=sum(bool(b["selected"] and b["selected"] < len(b["steps"]))
                                                for b in paths),
                           stops=dict(Counter(b["stop"] for b in paths)),
                           inspected=sum(bool(a["inspect"]) for a in actions),
                           asked_all=sum(a["checks"] == list(cases.PUBLIC) for a in actions),
                           valid_actions=len(actions),
                           checks=sum(len(run["rows"]) for run in local),
                           test_ns=sum(run["elapsed_ns"] for run in local),
                           request_ns=sum(e["elapsed_ns"] for e in requests),
                           **billing.charges([e["bill"] for e in requests]))
    table = Counter((r["agent"]["solved"], r["harness"]["solved"]) for _, r in rows)
    a, h = table[True, False], table[False, True]
    result["paired"] = dict(both=table[True, True], agent_only=a, harness_only=h,
                            neither=table[False, False], ci_pp=interval(a, h, len(rows)))
    return result


def report(frozen, archived=None, full=False):
    replay(frozen, full)
    pairs, events = frozen["pairs"], frozen["events"]
    scores = score(pairs, archived)
    rows = [summarize(model, pairs, events, scores["grades"]) for model in meter.MODELS]
    smoke = [e["bill"] for e in frozen["practice"]["events"]]
    bills = [e["bill"] for e in events]
    result = dict(frozen=frozen, freeze_sha256=digest(frozen), **scores, rows=rows,
                  complete=not frozen["stop"] and all(e["status"] == "returned" for e in bills),
                  evaluation=billing.charges(bills), practice=billing.charges(smoke),
                  physical=billing.charges(smoke + bills),
                  cumulative_bound_nanos=billing.PRIOR + frozen["bound_nanos"])
    return dict(result, result_sha256=digest(result))
