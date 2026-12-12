"""Recompute the published Click comparison offline, or explicitly run the protocol."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
import platform
from threading import Lock
from time import perf_counter_ns

from harness_lab.matrix import meter
from harness_lab.matrix.trial import digest, read, save
from harness_lab.study.provider import budget_nanos
from repair_lab.__main__ import credential_location

from . import billing, cases, record, trial
from .record import PRIVATE, PUBLIC, REGISTRATION


def collect(reg, ledger, attempts, *, practice=False):
    lock, events = Lock(), []

    def request(task, model, text, arm, turn):
        start = perf_counter_ns()
        reply, bill = ledger.ask(model, text)
        if not bill:
            return None
        event = dict(task=task, prompt_sha256=digest(text), bill=bill, action=trial.parse(reply),
                     elapsed_ns=perf_counter_ns() - start)
        with lock:
            events.append(event)
            print(json.dumps(event), file=attempts, flush=True)
            os.fsync(attempts.fileno())
            print(model, task, arm, turn, bill["status"], "action", bool(event["action"]),
                  "physical calls", len(events), flush=True)
        return event

    def lane(model):
        pairs = []
        for job in reg["schedule"]:
            if job["model"] == model:
                base = reg["original"][job["task"]]["rows"]
                pairs.append(trial.pair(job, base, request, trial.public_tests))
        return pairs

    if practice:
        task = cases.PRACTICE
        text = trial.brief(task, reg["original"][task]["rows"]) + f"\nTurn 1 of {trial.TURNS}."
        for model in meter.MODELS:
            event = request(task, model, text, "practice", 1)
            if not event or not event["action"] or type(event["action"]["patch"]) is not list:
                raise ValueError("Unscored practice schema failed")
        return dict(events=events)
    with ThreadPoolExecutor(max_workers=len(meter.MODELS)) as pool:
        pairs = [p for lane_pairs in pool.map(lane, meter.MODELS) for p in lane_pairs]
    return dict(events=sorted(events, key=lambda e: e["bill"]["number"]), pairs=pairs)


def paid(practice, allow, budget):
    if allow is not True or not budget or budget_nanos(budget) != billing.LIMIT:
        raise ValueError("Requires explicit --allow-paid --budget-usd 35")
    if PUBLIC.exists() or (PRIVATE / "ledger.jsonl").exists():
        raise ValueError("Already collected or retired")
    reg = record.check_registration(full=True)
    credential_location()
    prior, smoke = 0, None
    if not practice:
        smoke = read(PRIVATE / "practice.json")
        if smoke["registration_sha256"] != digest(reg) or len(smoke["events"]) != len(meter.MODELS):
            raise ValueError("Missing practice")
        prior = billing.audit(smoke["journal"], smoke["events"])
    PRIVATE.mkdir(exist_ok=True, parents=True)
    prefix = "practice-" if practice else ""
    journal = PRIVATE / (prefix + "ledger.jsonl")
    start = perf_counter_ns()
    with (journal.open("x", encoding="utf-8") as log,
          (PRIVATE / (prefix + "attempts.jsonl")).open("x", encoding="utf-8") as attempts):
        ledger = billing.client.Ledger(log, allow_paid=allow, budget=budget, prior=prior)
        data = collect(reg, ledger, attempts, practice=practice)
    data.update(journal=[json.loads(line) for line in journal.read_text("utf-8").splitlines()],
                registration_sha256=digest(reg), stop=ledger.stop, bound_nanos=ledger.bound,
                date=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                elapsed_ns=perf_counter_ns() - start)
    if billing.audit(data["journal"], data["events"], prior) != ledger.bound:
        raise ValueError("Unexpected final budget")
    if not practice:
        data["practice"] = smoke
        record.replay(data, full=False)
    save(PRIVATE / ("practice.json" if practice else "frozen.json"), data)
    print("Practice" if practice else "Freeze", digest(data), "bound_nanos", ledger.bound,
          "calls", len(data["events"]), "stop", ledger.stop)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", nargs="?", default="verify",
                     choices=("register", "check", "practice", "live", "grade", "verify", "rerun"))
    cli.add_argument("--allow-paid", action="store_true")
    cli.add_argument("--budget-usd")
    args = cli.parse_args()
    if args.action in ("practice", "live"):
        paid(args.action == "practice", args.allow_paid, args.budget_usd)
        return
    if args.allow_paid or args.budget_usd:
        cli.error("Only practice and live accept payment options")
    if args.action == "register":
        save(REGISTRATION, record.prepare())
    if args.action in ("check", "register"):
        print("Registration", digest(record.check_registration()))
    elif args.action == "grade":
        data = record.report(read(PRIVATE / "frozen.json"))
        save(PRIVATE / PUBLIC.name, data)
        print(json.dumps(data["rows"], indent=2), data["result_sha256"])
    else:
        data = read(PUBLIC if PUBLIC.exists() else PRIVATE / PUBLIC.name)
        full = args.action == "rerun"
        if record.report(data["frozen"], None if full else data["masks"], full) != data:
            raise ValueError("Replay failed")
        print("Verified", "in WASI" if full else "from the record", data["result_sha256"])
        for row in data["rows"]:
            print(row["model"], row["n"], "first", row["first"],
                  {arm: row[arm]["solved"] for arm in trial.ARMS}, row["paired"])


if __name__ == "__main__":
    main()
