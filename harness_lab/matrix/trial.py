"""Prepare a sealed sample offline, then explicitly opt in to a single live run."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import platform
import random
import re
import secrets
import time

from .meter import Ledger, MODELS, PRIVATE, ROOT, SETTINGS
from .practice import audit

CHAPTERS = tuple(f"{i:02d}" for i in (*range(1, 13), 15))
N = 24
ARMS = ("agent", "harness")
CELLS = [(model, arm) for model in MODELS for arm in ARMS]
WORKERS = 10
TURNS = 3


def digest(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def schedule(cases, seed):
    """Each condition precedes each other condition equally often per six rows."""
    rng = random.Random(seed)
    jobs = []
    for chapter in CHAPTERS:
        group = [c for c in cases if c.chapter == chapter]
        n = 2 if chapter == "15" else N
        if sorted(c.index for c in group) != list(range(n)):
            raise ValueError(f"Missing or duplicate cases for {chapter}")
        # Independent permutation avoids confounding order with variant family.
        rng.shuffle(group)
        for i, case in enumerate(group):
            if (case.recommended not in case.tools or len(case.tools) < 2
                    or not all(re.fullmatch("[a-z0-9_]+", tool) for tool in case.tools)
                    or not all(isinstance(v, str) and v for v in case.tools.values())):
                raise ValueError(f"Invalid evidence for {chapter}")
            offset = i if chapter != "15" else 3 * i
            order = [CELLS[(offset + j) % 6] for j in (0, 1, 5, 2, 4, 3)]
            jobs.append((case, order))
    if len(cases) != len(jobs):
        raise ValueError("Unexpected cases")
    rng.shuffle(jobs)
    return jobs


def workload(seed):
    from . import tasks_a, tasks_b

    cases = tasks_a.cases(seed, N) + tasks_b.cases(seed, N)
    jobs = schedule(cases, seed)
    sample = [(case.chapter, case.index, case.task, list(case.tools.items()), case.recommended,
               case.needs_review, case.baseline, order) for case, order in jobs]
    # Include imported chapter logic and the check definitions, and normalise
    # platform line endings. No model responses contribute to this digest.
    sources = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8")
               for p in (ROOT / "harness_lab").rglob("*.py")}
    return dict(source_sha256=digest(sources), sample_sha256=digest(sample),
                seed=seed, cases=len(jobs), settings=SETTINGS, models=MODELS,
                turns=TURNS, workers=WORKERS), jobs


def prompt(case, opened, turns):
    available = [k for k in case.tools if k not in opened]
    instruction = ("Respond ONLY with the final answer in the requested format. "
                   "No explanation, code fences or labels. If the task requires referral, "
                   "reply exactly REVIEW.")
    if turns > 1 and available:
        instruction += (" To inspect evidence before answering, instead reply exactly "
                        "VIEW followed by a space and one name from: " + ", ".join(available)
                        + ". You may inspect one view per turn.")
        if case.recommended in available:
            instruction += " Recommended first view: " + case.recommended + "."
    evidence = "".join(f"\n\n{key}:\n{case.tools[key]}" for key in opened)
    return f"{case.task}{evidence}\n\n{instruction}"


def solve(case, model, arm, meter):
    start = time.perf_counter_ns()
    calls = []
    opened = [case.recommended] if arm == "harness" else []
    decision = None
    for remaining in range(TURNS, 0, -1):
        reply, entry = meter.ask(model, prompt(case, opened, remaining))
        if entry is not None:
            calls.append(entry["number"])
        if not reply:
            break
        if not reply.startswith("VIEW "):
            decision = reply
            break
        tool = reply[5:]
        if tool not in case.tools or tool in opened or remaining == 1:
            break
        opened.append(tool)
    return dict(chapter=case.chapter, index=case.index, model=model, arm=arm,
                decision=decision, calls=calls, opened=opened,
                elapsed_ns=time.perf_counter_ns() - start)


def collect(jobs, meter, file):
    """Each case is serial. Other cases can be in flight. No checks until replay."""
    def run(job):
        case, order = job
        return [solve(case, model, arm, meter) for model, arm in order]

    start = time.perf_counter_ns()
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for records in pool.map(run, jobs):
            for record in records:
                print(json.dumps(record), file=file, flush=True)
    return dict(wall_ms=round((time.perf_counter_ns() - start) / 1e6),
                stop=meter.stop, budget_nanos=meter.budget, bound_nanos=meter.bound,
                python=platform.python_version(), date=datetime.now(timezone.utc).date().isoformat())


def save(path, value):
    with path.open("x", encoding="utf-8") as file:
        print(json.dumps(value, indent=2), file=file)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("prepare", "check", "live"))
    cli.add_argument("--budget-usd")
    cli.add_argument("--allow-paid", action="store_true")
    cli.add_argument("--seed", type=int, help="offline digest check only")
    args = cli.parse_args()
    if args.action == "check":
        if args.seed is None:
            cli.error("Provide the published seed")
        print(json.dumps(workload(args.seed)[0], indent=2))
        return
    PRIVATE.mkdir(parents=True, exist_ok=True)
    path = PRIVATE / "seal.json"
    if args.action == "prepare":
        seal, _ = workload(secrets.randbits(48))
        save(path, seal)
        print(json.dumps(seal, indent=2))
        return
    if not args.allow_paid or not args.budget_usd:
        cli.error("Live requests need --allow-paid and --budget-usd")
    prepared = read(path)
    seal, jobs = workload(prepared["seed"])
    if seal != prepared:
        cli.error("Source or cases changed")
    practice = audit(PRIVATE / "practice.jsonl")
    if ([entry["model"] for entry in practice.values()] != list(MODELS)
            or any(entry["status"] != "returned" for entry in practice.values())):
        cli.error("A complete practice check is required")
    prior = sum(entry["bound_nanos"] for entry in practice.values())
    with ((PRIVATE / "ledger.jsonl").open("x", encoding="utf-8") as ledger,
          (PRIVATE / "answers.jsonl").open("x", encoding="utf-8") as answers):
        meter = Ledger(ledger, allow_paid=args.allow_paid, budget=args.budget_usd, prior=prior)
        meta = collect(jobs, meter, answers)
    save(PRIVATE / "meta.json", meta)
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
