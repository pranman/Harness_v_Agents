"""Run the single fresh replication for #102. The default action is offline."""

import argparse
from datetime import datetime, timezone
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import platform
import secrets
from time import perf_counter_ns

from harness_lab.matrix import meter
from harness_lab.matrix.practice import audit
from harness_lab.matrix.summary import charges
from harness_lab.matrix.trial import digest, read, save
from repair_lab import compat, trial
from repair_lab.__main__ import credential_location, payment_limit
from repair_lab.report import replay, report

FIRST = "d9c36ba61be73db1798a83da2d2507d42ec04df7d80e0634bc11f083101e0ba0"
PRIVATE = meter.ROOT / ".study-local" / "repair-repeat"
PUBLIC = meter.ROOT / "results" / "repair-repeat.json"
TIMEOUT = 120


def transport():
    """Inject the socket setting into a private module, never the shared client."""
    spec = spec_from_file_location("_repeat_meter", meter.__file__)
    local = module_from_spec(spec)
    spec.loader.exec_module(local)

    def connection(host, *, timeout):
        if host != "api.openai.com" or timeout != 45:
            raise ValueError("Unexpected upstream settings")
        return meter.HTTPSConnection(host, timeout=TIMEOUT)

    local.HTTPSConnection = connection
    return local.client()


def previous():
    first = read(trial.PUBLIC)
    if first["result_sha256"] != FIRST or report(first["frozen"]) != first:
        raise ValueError("The original campaign must replay exactly")
    return first


def registration(first, seed, scoring_seed):
    original = first["frozen"]
    old_seed = original["seal"]["seed"]
    retired = {t.task for t in compat.tickets(old_seed, trial.N)} | {compat.PRACTICE.task}
    if (seed == old_seed or scoring_seed == original["scoring_seed"]
            or retired.intersection(t.task for t in compat.tickets(seed, trial.N))):
        raise ValueError("Reused sample, seed or practice ticket")
    seal = trial.registration(seed, scoring_seed)
    if seal["source_sha256"] != original["seal"]["source_sha256"]:
        raise ValueError("The original trial code changed")
    folder = Path(__file__).parent
    files = [folder / "PROTOCOL.md", *folder.glob("*.py")]
    return dict(seal=seal, wrapper_sha256=digest({f.name: f.read_text("utf-8") for f in files}),
                original_result=FIRST, timeout_seconds=TIMEOUT,
                prior_bound_nanos=first["physical"]["bound_nanos"])


def validate(first, frozen):
    expected = {"registration", "scoring_seed", "events", "assignments", "stop",
                "elapsed_ms", "python", "date", "budget_nanos", "bound_nanos"}
    if set(frozen) != expected or frozen["budget_nanos"] != trial.LIMIT:
        raise ValueError("Unexpected replication fields or budget")
    registered = frozen["registration"]
    seal = registered["seal"]
    if registration(first, seal["seed"], frozen["scoring_seed"]) != registered:
        raise ValueError("Replication registration changed")

    # Replay the original controller against exactly the same remaining room.
    # Its verifier expects the three original smoke calls. Shift the ceiling
    # and running total down by the first evaluation charges (including the
    # entire missing-usage reserve). No old calls enter the new usage totals.
    smoke = first["frozen"]["practice"]
    offset = registered["prior_bound_nanos"] - charges(smoke)["bound_nanos"]
    view = dict(frozen, seal=seal, practice=smoke,
                budget_nanos=trial.LIMIT-offset, bound_nanos=frozen["bound_nanos"]-offset)
    del view["registration"]
    replay(view)
    return view


def result(first, frozen):
    graded = report(validate(first, frozen))
    usage = charges([e["bill"] for e in frozen["events"]])
    combined = first["physical"]["bound_nanos"] + usage["bound_nanos"]
    if combined != frozen["bound_nanos"] or combined > trial.LIMIT:
        raise ValueError("Combined reservation mismatch")
    data = dict(frozen=frozen, freeze_sha256=digest(frozen), physical=usage,
                complete=graded["complete"], grades=graded["grades"], rows=graded["rows"],
                campaign_bound_nanos=combined, cumulative_bound_nanos=trial.PRIOR+combined)
    return dict(data, result_sha256=digest(data))


def prepare(first):
    if PUBLIC.exists():
        raise ValueError("Replication already published")
    PRIVATE.mkdir(exist_ok=True, parents=True)
    seed, held = secrets.randbits(48), secrets.randbits(64)
    registered = registration(first, seed, held)
    save(PRIVATE / "registration.json", dict(registration=registered, scoring_seed=held))
    print(json.dumps(registered, indent=2))


def live(first, allow, budget):
    if payment_limit(allow, budget) != trial.LIMIT:
        raise ValueError("Use the original combined USD 15 ceiling")
    if PUBLIC.exists():
        raise ValueError("Replication already published")
    plan = read(PRIVATE / "registration.json")
    if set(plan) != {"registration", "scoring_seed"}:
        raise ValueError("Unexpected registration fields")
    registered = plan["registration"]
    seed = registered["seal"]["seed"]
    if registration(first, seed, plan["scoring_seed"]) != registered:
        raise ValueError("Source, sample or distribution changed")
    credential_location()
    start = perf_counter_ns()
    journal = PRIVATE / "ledger.jsonl"
    with (journal.open("x", encoding="utf-8") as log,
          (PRIVATE / "attempts.jsonl").open("x", encoding="utf-8") as attempts):
        ledger = meter.Ledger(log, allow_paid=allow, budget=budget,
                              prior=registered["prior_bound_nanos"], transport=transport())
        controller = trial.Controller(ledger)

        def request(ticket, model, text):
            event = controller(ticket, model, text)
            if event:
                print(json.dumps(event), file=attempts, flush=True)
                number = event["bill"]["number"]
                if number % 10 == 0:
                    print("New requests", number, "campaign bound_nanos", ledger.bound, flush=True)
            return event

        records = trial.collect(seed, request)
    elapsed = round((perf_counter_ns() - start) / 1e6, 3)
    if list(audit(journal).values()) != [e["bill"] for e in records["events"]]:
        raise ValueError("Invalid journal links")
    frozen = dict(**records, **plan, python=platform.python_version(), elapsed_ms=elapsed,
                  stop=controller.stop, date=datetime.now(timezone.utc).date().isoformat(),
                  bound_nanos=ledger.bound, budget_nanos=ledger.budget)
    validate(first, frozen)
    save(PRIVATE / "frozen.json", frozen)
    print("Freeze", digest(frozen), "new calls", len(records["events"]), "stop", controller.stop,
          "campaign bound_nanos", ledger.bound, "elapsed_ms", elapsed)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", nargs="?", choices=("prepare", "check", "live", "grade", "verify"),
                     default="verify")
    cli.add_argument("--allow-paid", action="store_true")
    cli.add_argument("--budget-usd")
    args = cli.parse_args()
    if args.action != "live" and (args.allow_paid or args.budget_usd):
        cli.error("Only live accepts payment options")
    first = previous()
    if args.action == "prepare":
        prepare(first)
    elif args.action == "live":
        live(first, args.allow_paid, args.budget_usd)
    elif args.action == "grade":
        data = result(first, read(PRIVATE / "frozen.json"))
        save(PRIVATE / "repair-repeat.json", data)
        print("Result", data["result_sha256"], "complete", data["complete"])
    elif args.action == "check":
        info = read(PUBLIC)["frozen"] if PUBLIC.exists() else read(PRIVATE / "registration.json")
        reg = info["registration"]
        if registration(first, reg["seal"]["seed"], info["scoring_seed"]) != reg:
            cli.error("Invalid seal")
        print(json.dumps(reg, indent=2))
    else:
        record = read(PUBLIC)
        if result(first, record["frozen"]) != record:
            cli.error("Published replay failed")
        print("Verified original", FIRST, "and replication", record["result_sha256"])


if __name__ == "__main__":
    main()
