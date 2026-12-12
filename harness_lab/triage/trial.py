"""Separate, explicitly authorised live runner for Chapter 03. See issue #52."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import secrets
from time import perf_counter_ns

from harness_lab.study import provider
from .analysis import digest, summarize
from .views import decode, local_rules, lookup, prompt, starting_view
from .workload import MESSAGES, sample, vocabulary


def source_digest():
    here = Path(__file__).parent
    files = [*here.glob("*.py"), Path(provider.__file__)]
    return digest({p.name: p.read_text(encoding="utf-8") for p in files})


def workload(plan):
    cases = sample(plan["seed"], plan["messages"])
    seal = dict(source_sha256=source_digest(), seed_sha256=digest(plan["seed"]),
                phrases_sha256=digest(plan["messages"]),
                sample_sha256=digest([(order, asdict(case)) for order, case in cases]),
                python=platform.python_version())
    return seal, cases


def prepare(path, phrases=None):
    messages = vocabulary(phrases.read_bytes()) if phrases else MESSAGES
    plan = dict(seed=secrets.token_hex(32), messages=messages)
    seal, _ = workload(plan)
    with path.open("x", encoding="utf-8") as file:
        json.dump(dict(plan, seal=seal), file)
    return seal


class Meter:
    """Observe only numeric cache counts alongside the shared conservative ledger."""

    def __init__(self, allow_paid, budget, transport=None):
        if provider.budget_nanos(budget) > provider.USD:
            raise ValueError("Chapter 03 has a USD 1 ceiling")
        if transport is None and not os.environ.get("OPENAI_API_KEY"):
            raise ValueError("No controller credential")
        self.cache = {}

        def metered(payload):
            response = (transport or provider._request)(payload)
            usage = response.get("usage", {}).get("input_tokens_details", {})
            for key in ("cache_write_tokens", "cached_tokens"):
                if type(usage.get(key)) is int and usage[key] >= 0:
                    self.cache[key] = usage[key]
            return response

        self.client = provider.OpenAI(opt_in=allow_paid, budget=budget, transport=metered)

    def ask(self, arm, question):
        self.cache.clear()
        start = perf_counter_ns()
        text, entry = self.client.ask(arm, "ticket", question)
        elapsed = perf_counter_ns() - start
        if "input_tokens" not in entry:
            # Halt on unknown usage. The ledger retains the full reserve.
            self.client.stop_reason = self.client.stop_reason or "unmetered_stop"
        return decode(text), dict(entry, **self.cache, provider_ns=elapsed)


def solve(ticket, arm, meter=None):
    start = perf_counter_ns()
    entries = []
    if arm == "D":
        answer = local_rules(ticket)
    else:
        view = starting_view(ticket, arm)
        answer, entry = meter.ask(arm, prompt(ticket, view))
        entries.append(entry)
        if answer and set(answer) == {"lookup"}:
            try:
                extra = lookup(ticket, answer["lookup"])
            except ValueError:
                answer = None
            else:
                answer, entry = meter.ask(arm, prompt(ticket, view, extra))
                entries.append(entry)
    local = perf_counter_ns() - start - sum(e["provider_ns"] for e in entries)
    return dict(answer=answer, requests=entries, local_ns=local)


def run(cases, meter, journal):
    start = perf_counter_ns()
    results = []
    for order, case in cases:
        answers = {}
        for arm in order + "D":
            answers[arm] = solve(case.ticket, arm, meter if arm != "D" else None)
            print(json.dumps([arm, answers[arm]]), file=journal, flush=True)
        results.append(answers)
    elapsed = perf_counter_ns() - start
    ledger = sum(e["bound_nanos"] for result in results for row in result.values()
                 for e in row["requests"])
    if ledger != meter.client.spent_bound or ledger > meter.client.budget:
        raise ValueError("Inconsistent ledger")
    return dict(elapsed_ns=elapsed, bound_nanos=ledger, stop=meter.client.stop_reason)


def report(cases, journal, meta, seal):
    """Replay private decisions after the last assignment. Only sums leave this function."""
    rows = iter(journal.read_text(encoding="utf-8").splitlines())
    results = []
    for order, case in cases:
        answers = {}
        for arm in order + "D":
            actual, record = json.loads(next(rows))
            if actual != arm or (arm == "D" and record["answer"] != local_rules(case.ticket)):
                raise ValueError("Invalid assignment")
            answers[arm] = record
        results.append(answers)
    if next(rows, None) is not None:
        raise ValueError("Unexpected assignment")
    summary = summarize(cases, results, stop=meta["stop"])
    if sum(row["bound_nanos"] for row in summary["accounts"].values()) != meta["bound_nanos"]:
        raise ValueError("Invalid ledger")
    summary.update(meta, format="aggregate-only", seal=seal, settings=provider.SETTINGS,
                   builds=48, required_reviews=12, log_lines=sum(len(c.ticket.log) for _, c in cases))
    return dict(summary, aggregate_sha256=digest(summary))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["prepare", "live", "verify"])
    cli.add_argument("name", help="new local run name")
    cli.add_argument("--phrases", type=Path, help="optional reviewed synthetic messages for prepare")
    cli.add_argument("--budget-usd")
    cli.add_argument("--allow-paid", action="store_true")
    args = cli.parse_args()
    if not re.fullmatch(r"[a-z0-9-]{1,48}", args.name):
        cli.error("Use lowercase letters, digits or hyphens")
    base = Path(".study-local") / ("triage-" + args.name)
    base.mkdir(exist_ok=True, parents=True)
    plan_path, journal = base / "plan.json", base / "answers.jsonl"
    timings, aggregate = base / "timings.json", base / "aggregate.json"
    if args.action == "prepare":
        print(json.dumps(prepare(plan_path, args.phrases), indent=2))
        return
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    seal, cases = workload(plan)
    if seal != plan["seal"]:
        cli.error("Changed source or sample")
    if args.action == "live":
        meter = Meter(args.allow_paid, args.budget_usd)
        date = datetime.now(timezone.utc).date().isoformat()
        with journal.open("x", encoding="utf-8") as file:
            meta = run(cases, meter, file)
        meta.update(date=date, budget_nanos=meter.client.budget)
        with timings.open("x", encoding="utf-8") as file:
            json.dump(meta, file)
        summary = report(cases, journal, meta, seal)
        with aggregate.open("x", encoding="utf-8") as file:
            print(json.dumps(summary, indent=2), file=file)
    else:
        meta = json.loads(timings.read_text(encoding="utf-8"))
        summary = report(cases, journal, meta, seal)
        if summary != json.loads(aggregate.read_text(encoding="utf-8")):
            cli.error("Replay differs")
    print(summary["aggregate_sha256"], summary["bound_nanos"], summary["stop"])


if __name__ == "__main__":
    main()
