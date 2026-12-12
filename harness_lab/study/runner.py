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
        if type(self.budget) is not int or not RESERVE <= self.budget < 10**15:
            raise ValueError("Invalid recorded allowance")
        self.remaining = self.budget
        self.provider_stopped = False
        self.entries = iter(a for row in record["builds"] + record["rows"] for a in row["attempts"])

    def ask(self, arm, phase, prompt):
        entry = next(self.entries, None)
        if entry is None or entry["prompt_sha256"] != fingerprint(prompt):
            raise ValueError("Missing attempt or unexpected prompt")
        usage = entry["usage"]
        if type(usage["calls"]) is not int or type(usage["bound_nanos"]) is not int:
            raise ValueError("Invalid ledger quantities")
        if self.provider_stopped or self.remaining < RESERVE:
            reason = "provider_stop" if self.provider_stopped else "budget_stop"
            if usage != dict(status=reason, calls=0, bound_nanos=0):
                raise ValueError("Missing or incorrect stop reason")
            return None, usage
        status = usage["status"]
        if usage["calls"] != 1 or status not in (
                "returned", "incomplete", "provider_error", "timeout", "settings_mismatch"):
            raise ValueError("Unexpected stop or request status with available funds")
        fields = set(usage) - {"status", "calls", "bound_nanos"}
        if fields == {"input_tokens", "output_tokens"} and status in (
                "returned", "incomplete", "provider_error"):
            bound = usage_bound(usage["input_tokens"], usage["output_tokens"])
        elif not fields and status in ("timeout", "provider_error", "settings_mismatch"):
            bound = RESERVE
        else:
            raise ValueError("Usage fields incompatible with provider outcome")
        self.provider_stopped = status == "settings_mismatch"
        if usage["bound_nanos"] != bound:
            raise ValueError("Incorrect metering")
        self.remaining -= bound
        if usage["status"] != "returned":
            return None, usage
        return json.dumps(entry.get("program", {})), usage


def _check_durations(record):
    def duration(item, name):
        value = item.get(name)
        if type(value) is not int or not 0 <= value < 2**63:
            raise ValueError(f"Invalid duration {name}")
        return value

    # Calls, execution and grading are serial, so the overall timer must cover
    # all individual intervals, including ignored or failed attempts.
    elapsed = duration(record, "elapsed_ns")
    accounted = sum(duration(a, "elapsed_ns") for row in record["builds"] + record["rows"]
                    for a in row["attempts"])
    accounted += sum(duration(row, "execution_ns") + duration(row, "grading_ns")
                     for row in record["rows"])
    if not elapsed or accounted > elapsed:
        raise ValueError("Durations exceed overall elapsed time")
    for account in record["analysis"]["accounts"].values():
        for field in ("build_ns", "ticket_decision_ns", "execution_ns", "grading_ns"):
            duration(account, field)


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
    _check_durations(saved)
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
