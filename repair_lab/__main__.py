"""Run a local example, register a sample, or explicitly opt into metered requests."""

import argparse
from datetime import datetime, timezone
import json
import platform
import secrets
import subprocess
from time import perf_counter_ns

from harness_lab.matrix.meter import Ledger, MODELS, ROOT
from harness_lab.matrix.practice import audit
from harness_lab.matrix.trial import digest, read, save
from harness_lab.study.provider import budget_nanos

from . import compat
from .report import practice_bound, replay, report
from .trial import (Controller, LIMIT, PRIVATE, PUBLIC, collect, prompt, registration)


def demo():
    ticket = compat.PRACTICE
    print(ticket.task)
    for fault in ("swap", ""):
        plan = compat.demo(ticket, fault)
        check = compat.assess(ticket, plan)
        print("\nScripted example", fault or "reference", plan)
        print("Originals", check.visible, "of", check.visible_total,
              "| Additional checks", check.probes, "of", check.total)
        if check.feedback:
            print(check.feedback)


def prepare():
    PRIVATE.mkdir(exist_ok=True, parents=True)
    seed, held = secrets.randbits(48), secrets.randbits(64)
    seal = registration(seed, held)
    save(PRIVATE / "registration.json", dict(seal=seal, scoring_seed=held))
    print(json.dumps(seal, indent=2))


def payment_limit(allow, amount):
    if allow is not True or not amount:
        raise ValueError("Both --allow-paid and --budget-usd are required")
    limit = budget_nanos(amount)
    if limit > LIMIT:
        raise ValueError("The combined maximum for practice and evaluation is USD 15")
    return limit


def credential_location():
    """Only the existing ledger client reads a key, and only on explicit opt-in."""
    def check(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, timeout=10)
    tracked = check("ls-files", "--", ".env")
    if (not (ROOT / ".env").is_file() or tracked.returncode or tracked.stdout
            or check("check-ignore", "-q", "--", ".env").returncode
            or check("check-ignore", "-q", "--", ".study-local/repair/check.json").returncode):
        raise ValueError("A local, ignored, untracked credential file and private output are required")


def practice(allow, amount):
    limit = payment_limit(allow, amount)
    credential_location()
    PRIVATE.mkdir(exist_ok=True, parents=True)
    if (PRIVATE / "ledger.jsonl").exists():
        raise ValueError("Evaluation already started")
    journal = PRIVATE / "practice.jsonl"
    with journal.open("x", encoding="utf-8") as log:
        controller = Controller(Ledger(log, allow_paid=allow, budget=amount))
        for model in MODELS:
            event = controller(compat.PRACTICE, model, prompt(compat.PRACTICE, []))
            valid = bool(event and event["plan"])
            print(model, controller.stop or event["bill"]["status"], "valid schema", valid,
                  "bound_nanos", controller.meter.bound, flush=True)
            if not valid:
                raise ValueError("Unscored practice failed. No replacement request.")
    prior = practice_bound(list(audit(journal).values()), limit)
    if prior != controller.meter.bound:
        raise ValueError("Practice usage mismatch")
    save(PRIVATE / "practice.json", dict(budget_nanos=limit, bound_nanos=prior))


def live(allow, amount):
    limit = payment_limit(allow, amount)
    sealed = read(PRIVATE / "registration.json")
    seal = sealed["seal"]
    if registration(seal["seed"], sealed["scoring_seed"]) != seal:
        raise ValueError("Sample or sources changed")
    smoke = list(audit(PRIVATE / "practice.jsonl").values())
    prior = practice_bound(smoke, limit)
    if read(PRIVATE / "practice.json") != dict(budget_nanos=limit, bound_nanos=prior):
        raise ValueError("Practice or budget mismatch")
    credential_location()
    journal = PRIVATE / "ledger.jsonl"
    start = perf_counter_ns()
    with (journal.open("x", encoding="utf-8") as log,
          (PRIVATE / "attempts.jsonl").open("x", encoding="utf-8") as attempts):
        controller = Controller(Ledger(log, allow_paid=allow, budget=amount, prior=prior))

        def request(ticket, model, text):
            event = controller(ticket, model, text)
            if event:
                print(json.dumps(event), file=attempts, flush=True)
                number = event["bill"]["number"]
                if number % 10 == 0:
                    print("Requests", number, "bound_nanos", controller.meter.bound, flush=True)
            return event

        records = collect(seal["seed"], request)
    elapsed_ms = round((perf_counter_ns() - start) / 1e6, 3)
    if list(audit(journal).values()) != [e["bill"] for e in records["events"]]:
        raise ValueError("Evaluation usage mismatch")
    frozen = dict(**records, **sealed, stop=controller.stop, practice=smoke,
                  python=platform.python_version(), date=datetime.now(timezone.utc).date().isoformat(),
                  elapsed_ms=elapsed_ms, bound_nanos=controller.meter.bound, budget_nanos=limit)
    replay(frozen)
    save(PRIVATE / "frozen.json", frozen)
    print("Freeze", digest(frozen), "evaluation calls", len(records["events"]), "stop",
          controller.stop, "bound_nanos", controller.meter.bound, "elapsed_ms", elapsed_ms)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", nargs="?", default="demo",
                     choices=("demo", "practice", "prepare", "check", "live", "grade", "verify"))
    cli.add_argument("--allow-paid", action="store_true")
    cli.add_argument("--budget-usd")
    args = cli.parse_args()
    if args.action not in {"live", "practice"} and (args.allow_paid or args.budget_usd):
        cli.error("Offline commands do not accept payment options")
    if args.action == "demo":
        demo()
    elif args.action == "prepare":
        prepare()
    elif args.action == "practice":
        practice(args.allow_paid, args.budget_usd)
    elif args.action == "live":
        live(args.allow_paid, args.budget_usd)
    elif args.action == "grade":
        result = report(read(PRIVATE / "frozen.json"))
        save(PRIVATE / "repair.json", result)
        print("Result", result["result_sha256"], "complete", result["complete"])
    else:
        data = read(PUBLIC) if PUBLIC.exists() else None
        frozen = data["frozen"] if data else read(PRIVATE / "registration.json")
        if registration(frozen["seal"]["seed"], frozen["scoring_seed"]) != frozen["seal"]:
            cli.error("Source, sample or scoring checks changed")
        print(json.dumps(frozen["seal"], indent=2))
        if args.action == "verify":
            if not data or report(frozen) != data:
                cli.error("Published run missing or replay failed")
            print("Verified", data["result_sha256"])


if __name__ == "__main__":
    main()
