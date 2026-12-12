"""Replay the self-authored Click trial. Collection requires explicit paid opt-in."""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
import platform
from threading import Lock
from time import perf_counter_ns

from harness_lab.matrix.trial import digest, read, save
from repair_lab.__main__ import credential_location

from . import meter, record, trial
from .meter import PRIVATE, PUBLIC


def collect(jobs, ledger, log):
    """One ledger and exclusive recorder. Neither arm can access another conversation."""
    lock, events = Lock(), []

    def request(job, turn, text):
        start = perf_counter_ns()
        reply, bill = ledger.ask(job["model"], text)
        if bill is None:
            return None
        event = dict(task=job["task"], arm=job["arm"], turn=turn, bill=bill,
                     elapsed_ns=perf_counter_ns() - start, action=trial.parse(reply),
                     prompt_sha256=digest(text))
        with lock:
            events.append(event)
            print(json.dumps(event), file=log, flush=True)
            os.fsync(log.fileno())
            if len(events) % 10 == 0 or not event["action"]:
                print("Physical calls", len(events), bill["status"],
                      "action", bool(event["action"]), flush=True)
        return event

    def lane(number):
        records = []
        for job in jobs:
            if job["lane"] == number:
                result = trial.solve(job, request, trial.run_tests)
                records.append(result)
                print(job["model"], job["task"], job["arm"], result["stop"],
                      "turns", len(result["steps"]), "guest runs", len(result["runs"]), flush=True)
        return records

    with ThreadPoolExecutor(max_workers=6) as pool:
        groups = pool.map(lane, sorted({job["lane"] for job in jobs}))
        branches = [b for group in groups for b in group]
    return dict(events=sorted(events, key=lambda e: e["bill"]["number"]), branches=branches)


def paid(practice, allow, amount):
    meter.confirm_budget(allow, amount)
    if PUBLIC.exists() or (PRIVATE / "ledger.jsonl").exists():
        raise ValueError("Already collected or retired")
    reg = record.check(full=True)
    prior, smoke = 0, None
    if not practice:
        smoke = read(PRIVATE / "practice.json")
        prior = record.replay(smoke, reg, practice=True, full=True)
    credential_location()
    PRIVATE.mkdir(exist_ok=True, parents=True)
    prefix = "practice-" if practice else ""
    journal = PRIVATE / (prefix + "ledger.jsonl")
    start = perf_counter_ns()
    with (journal.open("x", encoding="utf-8") as ledger_log,
          (PRIVATE / (prefix + "attempts.jsonl")).open("x", encoding="utf-8") as log):
        ledger = meter.client.Ledger(ledger_log, allow_paid=allow, budget=amount, prior=prior)
        data = collect(reg["practice" if practice else "schedule"], ledger, log)
    data.update(journal=[json.loads(line) for line in journal.read_text("utf-8").splitlines()],
                registration_sha256=digest(reg), stop=ledger.stop, bound_nanos=ledger.bound,
                date=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                elapsed_ns=perf_counter_ns() - start)
    if not practice:
        data["practice"] = smoke
    save(PRIVATE / ("practice.json" if practice else "frozen.json"), data)
    print("Practice" if practice else "Freeze", digest(data), "bound_nanos", ledger.bound,
          "calls", len(data["events"]), "stop", ledger.stop, flush=True)
    record.replay(data, reg, practice=practice, prior=prior)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="verify",
                        choices=("register", "check", "practice", "live", "grade", "verify", "rerun"))
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--budget-usd")
    args = parser.parse_args()
    if args.action in ("practice", "live"):
        paid(args.action == "practice", args.allow_paid, args.budget_usd)
        return
    if args.allow_paid or args.budget_usd:
        parser.error("Payment options are only available for practice and live")
    if args.action == "register":
        save(record.REGISTRATION, record.registration())
    if args.action in ("register", "check"):
        print("Registration", digest(record.check()))
        return

    # Independent grading is downstream of the completed, frozen decisions.
    from . import study

    if args.action == "grade":
        with ProcessPoolExecutor(max_workers=3) as workers:
            data = study.report(read(PRIVATE / "frozen.json"), executor=workers)
        save(PRIVATE / PUBLIC.name, data)
    else:
        data = read(PUBLIC if PUBLIC.exists() else PRIVATE / PUBLIC.name)
        if args.action == "rerun":
            with ProcessPoolExecutor(max_workers=3) as workers:
                replay = study.report(data["frozen"], full=True, executor=workers)
        else:
            replay = study.report(data["frozen"], data["grades"])
        if replay != data:
            raise ValueError("Replay failed")
    print(args.action, data["result_sha256"], "complete", data["complete"])
    for row in data["rows"]:
        for arm in trial.ARMS:
            print(row["model"], arm, {k: row[arm][k] for k in
                                     ("clean", "solved", "joint", "partial", "regression", "calls")})


if __name__ == "__main__":
    main()
