"""Controller for the registered Chapter 03 confirmation. Separate from the offline demo."""

import argparse
from collections import Counter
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
from harness_lab.triage.analysis import digest
from harness_lab.triage.trial import Meter, source_digest
from .cases import sample, vocabulary
from .controllers import solve
from .summary import summarize


# Practice includes unfamiliar wording to exercise model fallback and referrals.
PRACTICE = {
    "invalid": ["invalid config", "array supplied where number required", "unclosed quote at end of string"],
    "capacity": ["disk full", "cannot reserve additional blocks", "output file too large for remaining drive"],
    "missing": ["no such file or directory", "requested archive vanished", "metadata absent from source tree"],
    "timeout": ["time limit exceeded", "transfer waited beyond cutoff", "download timed out"],
}


class RequestShapes:
    """Count response shapes without persisting any text, error bodies or headers."""

    def __init__(self):
        self.counts = Counter()

    def __call__(self, payload):
        try:
            reply = provider._request(payload)
        except Exception:
            self.counts["no_decoded_reply"] += 1
            raise
        parts = [part for item in reply.get("output", []) if item.get("type") == "message"
                 for part in item.get("content", []) if part.get("type") == "output_text"]
        key = "one_text" if len(parts) == 1 else "multiple_text" if parts else "no_text"
        self.counts[key] += 1
        return reply


def workload(plan):
    dev = plan["development"]
    cases = sample(plan["seed"], plan["messages"], 2 if dev else 12)
    files = {p.name: p.read_text(encoding="utf-8") for p in Path(__file__).parent.glob("*.py")}
    seal = dict(source_sha256=digest([source_digest(), files]), seed_sha256=digest(plan["seed"]),
                phrases_sha256=digest(plan["messages"]), python=platform.python_version(),
                sample_sha256=digest([(order, asdict(case)) for order, case in cases]))
    return seal, cases


def prepare(path, *, development, phrases):
    if development:
        plan = dict(development=True, seed=405, messages=PRACTICE)
    else:
        if phrases is None:
            raise ValueError("Confirmation requires independent fictional diagnostics")
        data = vocabulary(phrases.read_bytes())
        if set(sum(data.values(), [])) & set(sum(PRACTICE.values(), [])):
            raise ValueError("Development overlap")
        plan = dict(development=False, seed=secrets.token_hex(32), messages=data)
    seal, _ = workload(plan)
    with path.open("x", encoding="utf-8") as file:
        json.dump(dict(plan, seal=seal), file)
    return seal


def run(cases, meter, file):
    start = perf_counter_ns()
    for order, case in cases:
        for arm in (*order, "D2"):
            result = solve(case.ticket, arm, None if arm == "D2" else meter)
            print(json.dumps([arm, result]), file=file, flush=True)
    return dict(elapsed_ns=perf_counter_ns() - start, bound_nanos=meter.client.spent_bound,
                budget_nanos=meter.client.budget, stop=meter.client.stop_reason)


def replay(cases, path, meta, seal, development):
    lines = iter(path.read_text(encoding="utf-8").splitlines())
    journal = []
    for order, case in cases:
        records = {}
        for arm in (*order, "D2"):
            actual, result = json.loads(next(lines))
            if actual != arm:
                raise ValueError("Unexpected order")
            records[arm] = result
        if records["D2"]["answer"] != solve(case.ticket, "D2")["answer"]:
            raise ValueError("Local result changed")
        journal.append(records)
    if next(lines, None) is not None:
        raise ValueError("Unexpected records")
    summary = summarize(cases, journal, meta, development=development)
    summary.update(seal=seal, settings=provider.SETTINGS)
    return dict(summary, aggregate_sha256=digest(summary))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["prepare", "live", "verify"])
    cli.add_argument("name")
    cli.add_argument("--development", action="store_true", help="use the public practice set at preparation")
    cli.add_argument("--phrases", type=Path)
    cli.add_argument("--budget-usd")
    cli.add_argument("--allow-paid", action="store_true")
    args = cli.parse_args()
    if not re.fullmatch(r"[a-z0-9-]{1,48}", args.name):
        cli.error("Use lowercase letters, digits or hyphens")
    folder = Path(".study-local") / ("confirm-" + args.name)
    folder.mkdir(exist_ok=True, parents=True)
    plan_path, records = folder / "plan.json", folder / "answers.jsonl"
    timings, totals = folder / "timings.json", folder / "aggregate.json"
    if args.action == "prepare":
        print(json.dumps(prepare(plan_path, development=args.development, phrases=args.phrases), indent=2))
        return
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    seal, cases = workload(plan)
    if seal != plan["seal"]:
        cli.error("Source or cases changed")
    if args.action == "live":
        if not os.environ.get("OPENAI_API_KEY"):
            cli.error("No controller credential")
        shapes = RequestShapes()
        meter = Meter(args.allow_paid, args.budget_usd, shapes)
        with records.open("x", encoding="utf-8") as file:
            meta = run(cases, meter, file)
        meta["reply_shapes"] = shapes.counts
        meta["date"] = datetime.now(timezone.utc).date().isoformat()
        with timings.open("x", encoding="utf-8") as file:
            json.dump(meta, file)
    meta = json.loads(timings.read_text(encoding="utf-8"))
    report = replay(cases, records, meta, seal, plan["development"])
    if args.action == "live":
        with totals.open("x", encoding="utf-8") as file:
            print(json.dumps(report, indent=2), file=file)
    elif report != json.loads(totals.read_text(encoding="utf-8")):
        cli.error("Replay differs")
    print(report["aggregate_sha256"], report["bound_nanos"], report["stop"])


if __name__ == "__main__":
    main()
