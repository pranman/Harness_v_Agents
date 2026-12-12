"""Issue #86. Finish only untouched assignments from the first sealed run."""

import argparse
import json
from pathlib import Path
from threading import Lock

from harness_lab.matrix import trial
from harness_lab.matrix.meter import Ledger, PRIVATE, client
from harness_lab.matrix.practice import audit
from harness_lab.matrix.summary import summarize

SUFFIX = PRIVATE / "continuation"


class RejectionGuard:
    """Reuse the exact transport. A second nearby 400 still trips the hard stop."""

    def __init__(self, transport):
        self.transport = transport
        self.lock = Lock()
        self.recent = {}
        self.rejections = 0

    def __call__(self, payload):
        code, reply = self.transport(payload)
        with self.lock:
            model = payload["model"]
            if code == 400:
                self.rejections += 1
                if self.recent.get(model, 0) or self.rejections >= 8:
                    return code, reply
                self.recent[model] = 20
                # The original ledger classifies this as http_400_isolated.
                # It keeps the full reserve and never retries the request.
                return "400_isolated", None
            if code == 200:
                self.recent[model] = max(0, self.recent.get(model, 0) - 1)
            return code, reply


def key(record):
    return tuple(record[k] for k in ("chapter", "index", "model", "arm"))


def assignment(case, model, arm):
    return case.chapter, case.index, model, arm


def partition(jobs, records, ledger):
    """Started includes every rejected, unfinished and interrupted assignment."""
    seen, calls, remaining = set(), set(), []
    for case, order in jobs:
        todo = []
        for model, arm in order:
            record = next(records)
            identity = key(record)
            if identity != assignment(case, model, arm) or identity in seen:
                raise ValueError("Invalid schedule")
            seen.add(identity)
            if not record["calls"]:
                if record["decision"] is not None:
                    raise ValueError("Unexpected answer without calls")
                todo.append((model, arm))
            for i in record["calls"]:
                if i in calls or ledger[i]["model"] != model:
                    raise ValueError("Invalid ledger link")
                calls.add(i)
        if todo:
            remaining.append((case, todo))
    if next(records, None) is not None or calls != set(ledger):
        raise ValueError("Incomplete first journal")
    return remaining


def merge(original, additions, offset):
    for record in original:
        if record["calls"]:
            yield record
        else:
            fresh = next(additions)
            if key(record) != key(fresh):
                raise ValueError("Overlap or out of order")
            yield dict(fresh, calls=[i + offset for i in fresh["calls"]])
    if next(additions, None) is not None:
        raise ValueError("Unexpected continuation")


def answers(folder):
    return [json.loads(line) for line in (folder / "answers.jsonl").read_text(encoding="utf-8").splitlines()]


def initial():
    seal = trial.read(PRIVATE / "seal.json")
    current, jobs = trial.workload(seal["seed"])
    if current != seal:
        raise ValueError("Source or cases changed")
    original = answers(PRIVATE)
    ledger = audit(PRIVATE / "ledger.jsonl")
    practice = audit(PRIVATE / "practice.jsonl")
    meta = trial.read(PRIVATE / "meta.json")
    prior = sum(row["bound_nanos"] for row in [*ledger.values(), *practice.values()])
    if (prior != meta["bound_nanos"] or prior != 698794525 or meta["stop"] != "http_400"
            or len(ledger) != 469 or len(original) != 1740):
        raise ValueError("Only the preserved first run qualifies")
    todo = partition(jobs, iter(original), ledger)
    identities = [assignment(case, *cell) for case, order in todo for cell in order]
    if len(identities) != 1440:
        raise ValueError("Unexpected number of unstarted assignments")
    plan = dict(remaining=len(identities), order_sha256=trial.digest(identities),
                source_sha256=trial.digest(Path(__file__).read_text(encoding="utf-8")),
                protocol_sha256=trial.digest(seal), prior_bound_nanos=prior,
                original_sha256=trial.digest([original, ledger, practice, meta]))
    return plan, todo, jobs, original, ledger, practice, meta, seal


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("prepare", "live", "verify"))
    cli.add_argument("--budget-usd")
    cli.add_argument("--allow-paid", action="store_true")
    args = cli.parse_args()
    plan, todo, jobs, original, ledger, practice, first, seal = initial()
    if args.action == "prepare":
        SUFFIX.mkdir(exist_ok=False)
        trial.save(SUFFIX / "plan.json", plan)
        print(json.dumps({k: v for k, v in plan.items() if k != "original_sha256"}, indent=2))
        return
    if trial.read(SUFFIX / "plan.json") != plan:
        cli.error("Continuation plan changed")
    if args.action == "live":
        if not args.allow_paid or args.budget_usd != "75":
            cli.error("This run requires opt-in and the original aggregate budget")
        with ((SUFFIX / "ledger.jsonl").open("x", encoding="utf-8") as log,
              (SUFFIX / "answers.jsonl").open("x", encoding="utf-8") as file):
            meter = Ledger(log, allow_paid=True, budget=args.budget_usd,
                           prior=first["bound_nanos"], transport=RejectionGuard(client()))
            meta = trial.collect(todo, meter, file)
        trial.save(SUFFIX / "meta.json", meta)
        print(json.dumps(meta))
        return

    meta = trial.read(SUFFIX / "meta.json")
    meta["interruption"] = dict(stop=first["stop"], started=300, requests=len(ledger),
                                bound_nanos=first["bound_nanos"], wall_ms=first["wall_ms"],
                                **{k: v for k, v in plan.items() if k != "original_sha256"})
    meta["wall_ms"] += first["wall_ms"]
    suffix = audit(SUFFIX / "ledger.jsonl")
    offset = len(ledger)
    ledger.update({offset + i: dict(row, number=offset + i) for i, row in suffix.items()})
    records = merge(original, iter(answers(SUFFIX)), offset)
    report = summarize(jobs, records, ledger, practice, meta, seal)
    destination = SUFFIX / "aggregate.json"
    if not destination.exists():
        trial.save(destination, report)
    if trial.read(destination) != report:
        cli.error("Aggregate does not match replay")
    print(report["aggregate_sha256"])


if __name__ == "__main__":
    main()
