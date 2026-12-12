"""Preregister the input boundary, then replay decisions without consulting the judge."""

from itertools import repeat
from pathlib import Path

from harness_lab.matrix.trial import digest, read

from . import meter, pack, trial


HERE = Path(__file__).resolve().parent
REGISTRATION = HERE / "registration.json"


def registration(briefs=None):
    paths = [HERE / "PROTOCOL.md", *HERE.glob("*.py"),
             *(p for p in HERE.glob("*.json") if p != REGISTRATION),
             *(meter.ROOT / "public_lab").glob("*.py"),
             *(meter.ROOT / name for name in (
                 "harness_lab/matrix/meter.py", "harness_lab/matrix/summary.py",
                 "harness_lab/matrix/trial.py", "harness_lab/study/provider.py",
                 "repair_lab/__main__.py", "harness_lab/_click_history.py"))]
    sources = {p.relative_to(meter.ROOT).as_posix(): p.read_text("utf-8") for p in paths}
    if briefs is None:
        briefs = {}
        for task in [pack.PRACTICE, *pack.task_ids()]:
            tree = pack.tree(task)
            if not any(k.startswith("tests/") for k in tree):
                raise ValueError("The historical repository must include tests")
            briefs[task] = {arm: digest(trial.brief(task, arm, tree)) for arm in trial.ARMS}
    return dict(source_sha256=digest(sources), tasks_sha256=digest(pack.manifest()),
                brief_sha256=briefs, schedule=trial.schedule(), practice=trial.schedule(True),
                turns=trial.TURNS, smoke_turns=trial.SMOKE, models=meter.MODELS,
                settings=meter.SETTINGS, rates_nanos=meter.RATES, timeout=meter.TIMEOUT,
                reserve_nanos={m: meter.reserve(m) for m in meter.MODELS},
                cap_nanos=meter.LIMIT, prior_bound_nanos=meter.PRIOR)


def check(full=False):
    reg = read(REGISTRATION)
    if reg != registration(None if full else reg["brief_sha256"]):
        raise ValueError("Registration mismatch")
    return reg


def _rebuild(job, branch, events, stopped, full):
    used = set()
    steps = branch["steps"]

    def request(job, turn, text):
        if turn > len(steps) and stopped:
            return None
        number = steps[turn - 1]["call"]
        event = events[number - 1]
        if (number in used or event["bill"]["number"] != number
                or event["bill"]["model"] != job["model"]
                or event["task"] != job["task"] or event["arm"] != job["arm"]
                or event["turn"] != turn or event["elapsed_ns"] < 0
                or (full and event["prompt_sha256"] != digest(text))
                or event["action"] != trial.parse(trial.compact(event["action"]))):
            raise ValueError("Unexpected call or prompt")
        used.add(number)
        return event

    def execute(task, tests, patch):
        run = branch["runs"][digest([tests, patch])]
        if (not run["rows"] or run["elapsed_ns"] < 0
                or (full and pack.test(task, tests, patch) != run["rows"])):
            raise ValueError("Different test observation")
        return run

    rebuilt = trial.solve(job, request, execute, materialize=full)
    if not full:
        for new, old in zip(rebuilt["steps"], steps, strict=True):
            new["inspect_sha256"] = old["inspect_sha256"]
    if rebuilt != branch:
        raise ValueError("Decision replay mismatch")
    return used


def replay(phase, reg, *, practice=False, full=False, prior=0, executor=None):
    """Use the same controller to reconstruct selections and freeze points.

    The archive-only path verifies actions against recorded observations.
    Full replay additionally rebuilds the prompts, file reads and guest outputs.
    """
    if phase["registration_sha256"] != digest(reg):
        raise ValueError("Wrong registration")
    bound = meter.audit(phase, prior)
    events, used = phase["events"], set()
    jobs = reg["practice" if practice else "schedule"]
    branches = phase["branches"]
    if len(jobs) != len(branches):
        raise ValueError("Unexpected number of assignments")
    run = executor.map if executor else map
    groups = run(_rebuild, jobs, branches, repeat(events), repeat(phase["stop"]), repeat(full))
    for group in groups:
        if used & group:
            raise ValueError("Call reused across assignments")
        used.update(group)
    if used != set(range(1, len(events) + 1)):
        raise ValueError("Unlinked model request")
    if practice:
        if phase["stop"] or not all(any(events[s["call"] - 1]["action"] for s in b["steps"])
                                    for b in phase["branches"]):
            raise ValueError("Practice did not exercise all model formats")
        if not any(s["base"] and s["patched"] for b in phase["branches"] for s in b["steps"]):
            raise ValueError("Practice did not exercise both guest executions")
    return bound
