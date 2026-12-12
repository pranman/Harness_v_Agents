"""Paired chapter 01 execution and evidence replay. No generated Python is run."""

from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter_ns

from .analysis import analyse
from .decisions import choose
from .grading import apply_twice, classify, grade
from .heldout import decode
from .protocol import PUBLIC, fingerprint, protocol
from .provider import RESERVE, SETTINGS, usage_bound


def versions():
    root = Path(__file__).resolve().parents[1]
    files = [root / "payments" / f"{name}.py" for name in ("sdk", "migrate", "check")]
    files.extend(sorted((root / "study").glob("*.py")))
    return {path.relative_to(root).as_posix():
            sha256(path.read_text(encoding="utf-8").encode()).hexdigest() for path in files}


def _identity(program):
    return fingerprint(asdict(program)) if program else None


def _execute(arm, program, ticket, patches):
    start = perf_counter_ns()
    sequence = []
    for source in ticket.workspace().values():
        patch = apply_twice(arm, program, source)
        key = fingerprint(patch)
        patches[key] = patch
        sequence.append(key)
    # Store identical cycles only once, after actually processing every file.
    cycle = sequence[:len(ticket.sources)]
    if cycle * ticket.copies != sequence:
        raise ValueError("Inconsistent edits between duplicate files")
    return dict(patches=cycle, copies=ticket.copies, execution_ns=perf_counter_ns() - start)


def _grade_all(rows, patches):
    # Only enter this phase after all builds and ticket decisions have finished.
    for row in rows:
        start = perf_counter_ns()
        grades = []
        for key in row["patches"] * row["copies"]:
            patch = patches[key]
            result = grade(patch)
            patch["verdict"] = result
            grades.append(result)
        row.update(grade=classify(grades, row["tool"] is None),
                   missed=sum(g["missed"] for g in grades),
                   unnecessary_reviews=sum(g["unnecessary_reviews"] for g in grades),
                   missing_reviews=sum(g["missing_reviews"] for g in grades),
                   grading_ns=perf_counter_ns() - start)


def run(client=None, recipes=None, journal=lambda event: None):
    started = perf_counter_ns()
    tickets = PUBLIC if recipes is None else decode(recipes)
    plan = protocol(tickets)
    plan.update(source_sha256=versions(), retired=True,
                cohort="public replication" if recipes is None else "custodian sample",
                settings=None if client is None else SETTINGS,
                budget_nanos=0 if client is None else client.budget)
    kind = "rehearsal" if client is None else "live"
    record = dict(kind=kind, recorded_utc=datetime.now(timezone.utc).isoformat(),
                  python=platform.python_version(), protocol=plan, freeze_sha256=fingerprint(plan),
                  recipes=recipes, builds=[], rows=[], patches={})
    journal(dict(freeze_sha256=record["freeze_sha256"], protocol=plan))
    script = plan["source_sha256"]["payments/migrate.py"]
    frozen = {}
    repeats = range(1, plan["repeats"] + 1)
    for repeat in repeats:
        program, attempts = choose(client, "C", repeat)
        frozen[repeat] = program
        build = dict(arm="C", repeat=repeat, tool=_identity(program), attempts=attempts)
        record["builds"].append(build)
        journal(build)

    for repeat in repeats:
        saved = None
        for ticket in tickets:
            for arm in "ABCD":
                attempts = []
                if arm == "A" and saved:
                    program = saved
                elif arm in ("A", "B"):
                    program, attempts = choose(client, arm, repeat, ticket)
                    if arm == "A" and program and program.save:
                        saved = program
                else:
                    program = frozen[repeat] if arm == "C" else None
                row = dict(repeat=repeat, arm=arm, ticket=ticket.family, attempts=attempts,
                           tool=script if arm == "D" else _identity(program))
                row.update(_execute(arm, program, ticket, record["patches"]))
                record["rows"].append(row)
                journal(row)

    _grade_all(record["rows"], record["patches"])
    record["summary"], record["analysis"] = analyse(record)
    record["elapsed_ns"] = perf_counter_ns() - started
    record["evidence_sha256"] = fingerprint(record)
    return record


class _Replay:
    """Reconstruct a live provider stream from sanitised, metered attempts."""

    def __init__(self, record):
        self.budget = record["protocol"]["budget_nanos"]
        self.remaining = self.budget
        self.entries = iter(a for row in record["builds"] + record["rows"] for a in row["attempts"])

    def ask(self, arm, phase, prompt):
        entry = next(self.entries, None)
        if entry is None or entry["prompt_sha256"] != fingerprint(prompt):
            raise ValueError("Missing attempt or unexpected prompt")
        usage = entry["usage"]
        if usage["status"] == "budget_stop":
            if usage != dict(status="budget_stop", calls=0, bound_nanos=0):
                raise ValueError("Incorrect budget stop")
            return None, usage
        if self.remaining < RESERVE or usage["calls"] != 1:
            raise ValueError("Request not covered by budget")
        bound = RESERVE
        if "input_tokens" in usage:
            bound = usage_bound(usage["input_tokens"], usage["output_tokens"])
        if usage["bound_nanos"] != bound:
            raise ValueError("Incorrect metering")
        self.remaining -= bound
        if usage["status"] != "returned":
            return None, usage
        return json.dumps(entry.get("program", {})), usage


def _stable(data):
    """Wall-clock durations, machine Python version and dates cannot be replayed."""
    if isinstance(data, dict):
        return {k: _stable(v) for k, v in data.items()
                if k not in ("python", "recorded_utc", "evidence_sha256") and not k.endswith("_ns")}
    if isinstance(data, (list, tuple)):
        return [_stable(value) for value in data]
    return data


def verify(record):
    saved = dict(record)
    digest = saved.pop("evidence_sha256")
    if fingerprint(saved) != digest:
        raise ValueError("Evidence digest differs")
    if saved["protocol"]["source_sha256"] != versions():
        raise ValueError("Code differs from the recorded version. Use the original checkout.")
    # Recreate clean assignments, decision boundaries, selected tools, both passes
    # and independently graded effects. A model is never consulted during replay.
    client = _Replay(saved) if saved["kind"] == "live" else None
    replay = run(client, saved["recipes"])
    if fingerprint(_stable(replay)) != fingerprint(_stable(saved)):
        raise ValueError("Replayed attempts, patches or grades differ")
    if analyse(saved) != (saved["summary"], saved["analysis"]):
        raise ValueError("Reported totals differ from saved observations")
    # Only feed snapshots to the checker after proving they belong to this
    # bounded workload. An arbitrary JSON file cannot introduce new code here.
    for patch in saved["patches"].values():
        if fingerprint(grade(patch)) != fingerprint(patch["verdict"]):
            raise ValueError("Stored patch has a different grade")
    return len(saved["rows"])
