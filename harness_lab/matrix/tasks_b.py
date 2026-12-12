"""Engineering decisions on reproducible simulations and historical observations."""

import random
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from . import Case
from .. import deployment, migration, performance, reconciliation, recurrence


def _decision(chapter, i, task, tools, recommended, expected, baseline=None):
    def check(answer):
        return answer.strip().upper() == expected

    return Case(chapter, i, task, tools, recommended, check, baseline=baseline)


def _reserve(stock, requests, schedule, guarded):
    """Execute both policies independently, counting only successful writes."""
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        db.execute("CREATE TABLE bins (units INTEGER)")
        db.execute("INSERT INTO bins VALUES (?)", (stock,))
        snapshots, winners = {}, []
        for actor in schedule:
            if actor not in snapshots:
                snapshots[actor] = db.execute("SELECT units FROM bins").fetchone()[0]
                continue
            qty = requests[actor]
            if guarded:
                update = db.execute("UPDATE bins SET units=units-? WHERE units>=?", (qty, qty))
            else:
                seen = snapshots[actor]
                update = db.execute("UPDATE bins SET units=? WHERE ?>=?", (seen - qty, seen, qty))
            if update.rowcount:
                winners.append(actor)
        balance = db.execute("SELECT units FROM bins").fetchone()[0]
    return f"{''.join(winners) or '-'}:{balance}"


def _race(rng, i):
    actors = "ABCDE"[:3 + i % 3]
    stock = rng.randint(2, 7)
    requests = {a: rng.randint(1, stock) for a in actors}
    schedule = list(actors * 2)
    rng.shuffle(schedule)
    turns = {a: [j for j, who in enumerate(schedule, 1) if who == a] for a in actors}
    logs = [f"{a} qty={requests[a]} read={x} write={y}" for a, (x, y) in turns.items()]
    timeline = [f"{j} {a} {'read' if turns[a][0] == j else 'write'} qty={requests[a]}"
                for j, a in enumerate(schedule, 1)]
    answer = "/".join(_reserve(stock, requests, schedule, guard) for guard in (False, True))
    return _decision("07", i, f"Replay two reservation policies from {stock} units each. "
                     "Each buyer reads once then tries one all-or-nothing write. STALE accepts if "
                     "their earlier read covers qty and sets stock to that read minus qty. "
                     "ATOMIC instead checks and subtracts from current stock at write time. "
                     "Declines change nothing. For STALE then ATOMIC return successful buyer "
                     "letters in write order and final stock, e.g. BA:1/B:2. Use - for none.",
                     {"buyer_logs": "Global ticks\n" + "\n".join(logs),
                      "merge_timeline": "\n".join(timeline)}, "merge_timeline", answer)


def _winner(reference, outputs, times, weights):
    # Compare complete requests. Setup and lookup from a given run stay paired.
    def cost(name):
        return sum(weight * median(sum(pair) for pair in samples)
                   for weight, samples in zip(weights, times[name]))

    best = min((name for name in outputs if outputs[name] == reference), key=lambda k: (cost(k), k))
    return f"{best}:{cost(best)}"


def _filter(rng, i):
    low, mid, high = sorted(rng.sample(range(1, 10), 3))
    allowed = [mid, low, high]
    lines = [[high, 0, low, mid], [mid, low, 0, mid, high], [0, 0]]
    rng.shuffle(lines)
    reference = [[x for x in row if x in allowed] for row in lines]
    methods = [performance.scan, performance.indexed, performance.shortcut,
               (lambda row, ids: sorted(performance.scan(row, ids))) if i % 2 else
               (lambda row, ids: list(dict.fromkeys(performance.scan(row, ids))))]
    # Illustrative setup/lookup distributions for small and large production calls.
    profiles = [(0, rng.randint(2, 6), rng.randint(18, 38)),
                (rng.randint(3, 8), 3, rng.randint(4, 9)), (1, 1, 2), (0, 2, 3)]
    weights = [rng.randint(1, 12), rng.randint(1, 4)]
    outputs, times = {}, {}
    for name, j in zip("ABCD", rng.sample(range(4), 4)):
        outputs[name] = [methods[j](row, allowed) for row in lines]
        setup, small, large = profiles[j]
        times[name] = [rng.sample([(setup, t - 1), (setup, t), (setup, t + 5)], 3)
                       for t in (small, large)]
    checks = f"Allowed {allowed}, requests {lines}\n" + "\n".join(
        f"{key} {rows}" for key, rows in outputs.items())
    raw = "\n".join(f"{k} {a} {b}" for k, (a, b) in times.items())
    combined = "\n".join(f"{k} {[sum(x) for x in a]} {[sum(x) for x in b]}"
                         for k, (a, b) in times.items())
    return _decision("08", i, "Choose a shipment filter preserving all allowed lines in request "
                     "order, including duplicates, on EVERY replay. Synthetic times in us. "
                     f"Score = {weights[0]} x median small + {weights[1]} x median large. "
                     "Include setup on each call. Among correct filters minimize score, "
                     "breaking ties alphabetically. Reply with letter and score, e.g. B:75.",
                     {"raw_trials": checks + "\nSmall then large (setup,lookup)\n" + raw,
                      "whole_call_trials": checks + "\nSmall then large totals per call\n" + combined},
                     "whole_call_trials", _winner(reference, outputs, times, weights))


def _restart(source, size, stop, split):
    """Drive the chapter's actual SQLite worker with a fresh immutable source."""
    with TemporaryDirectory() as temp:
        path = Path(temp) / "orders.db"
        migration.prepare(path)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("DELETE FROM orders")
            db.executemany("INSERT INTO orders VALUES (?,?)", source)
        try:
            migration.backfill(path, size, interrupt=stop, unsafe=split)
        except migration.Interrupted:
            cursor, saved = migration.snapshot(path)
        else:
            raise ValueError("interruption never happened")
        count = migration.backfill(path, size, unsafe=split)
        final = migration.snapshot(path)
        if migration.backfill(path, size, unsafe=split) or final != migration.snapshot(path):
            raise RuntimeError("retry changed receipts")
        receipts = {k: int(amount.replace(".", "")) for k, amount in final[1]}
        gaps = [str(k) for k, pence in source if receipts.get(k) != pence]
        return cursor, saved, f"{count}/" + (",".join(gaps) or "NONE")


def _backfill(rng, i):
    keys = sorted(rng.sample(range(1, 100), rng.randint(7, 14)))
    source = [(k, rng.randrange(1000)) for k in keys]
    size = rng.randint(2, 5)
    stop = rng.randint(1, (len(keys) - 1) // size + 1)
    cursor, saved, answer = _restart(source, size, stop, i % 3 != 0)
    durable = [k for k, _ in saved]
    ledger = f"orders(pence) {source}\nreceipts(GBP) {list(saved)}"
    return _decision("09", i, f"After an interrupted SQLite backfill, last_id={cursor}. "
                     f"Resume in batches of {size} until exhausted, then retry once. Each batch "
                     "inserts receipts for the next source IDs strictly greater than last_id "
                     "in ascending order and moves last_id to the batch end. "
                     "Return total new inserts across both runs / source IDs still missing "
                     "in ascending order. Use 5/13,18 or 6/NONE format.",
                     {"database_dump": ledger,
                      "index_scan": f"source IDs {keys}\ndurable receipt IDs {durable}"},
                     "index_scan", answer)


def _settlements(i, orders, export):
    keys = sorted({k for k, _ in orders + export})
    pairs = {k: ([v for key, v in orders if key == k], [v for key, v in export if key == k])
             for k in keys}
    expected = ",".join(k for k, (a, b) in pairs.items() if len(a) != 1 or a != b) or "OK"
    script = ",".join(row[0] for row in reconciliation.reconcile(orders, export)) or "OK"
    return _decision("10", i, "One order and one settlement in GBP pence per ID, equal amounts. "
                     "Report EVERY ID violating this, even identical repeats on both sides, "
                     "unexpected zero amounts without an order, or errors that cancel in totals. "
                     "Reply sorted comma-separated IDs without spaces or OK if clean.",
                     {"raw_exports": f"orders {orders}\nsettlements {export}",
                      "group_by_id": "ID orders settlements\n" + "\n".join(
                          f"{k} {a} {b}" for k, (a, b) in pairs.items())},
                     "group_by_id", expected, script)


def _reconcile(rng, i):
    ids = [f"R{j}" for j in rng.sample(range(10, 100), rng.randint(8, 14))]
    orders = [(key, rng.randrange(100, 1500)) for key in ids[1:]]
    export = orders.copy()
    faults = rng.sample(range(5), i % 6)
    if 0 in faults:
        orders[0] = export[0] = (orders[0][0], orders[1][1])
        export[0] = orders[1]
    if 1 in faults:
        shift = rng.randrange(1, 100)
        for j, delta in ((2, shift), (3, -shift)):
            export[j] = (orders[j][0], orders[j][1] + delta)
    if 2 in faults:
        export.append((ids[0], 0))
    if 3 in faults:
        orders.append(orders[4])
        export.append(orders[4])
    if 4 in faults:
        orders.append((orders[5][0], rng.randrange(200)))
    rng.shuffle(orders)
    rng.shuffle(export)
    return _settlements(i, orders, export)


def _gate(prices, stages):
    expected = [sum(row) + 300 for row in prices]

    def valid(build):
        return build.healthy and [build.quote(row) for row in prices] == expected

    before, candidate, fallback = stages
    if not valid(before):
        return "B"
    if valid(candidate):
        return "K"
    return "R" if fallback == before and valid(fallback) else "H"


def _rollout(rng, i):
    baskets = [[rng.randrange(100, 950, 10) for _ in range(n)] for n in (1, 2 + i % 3)]
    logs, probes, verdicts = [], [], []
    for site in "XYZ":
        old = rng.randrange(10, 90)
        cause = rng.choice(["baseline", "keep", "keep", "recover", "recover", "config",
                            "version", "health"])
        item = rng.choice([True, False])
        stages = [deployment.Release(str(old), False, cause != "baseline"),
                  deployment.Release(str(old + 1), cause != "keep" and item,
                                     cause == "keep" or item),
                  deployment.Release(str(old + (cause == "version")), cause == "config",
                                     cause != "health")]
        verdicts.append(_gate(baskets, stages))
        for stage, build in zip(("base", "new", "restore"), stages):
            health = "up" if build.healthy else "down"
            config = "item" if build.shipping_per_item else "order"
            row = f"{site} {stage} v{build.version} {config} {health}"
            logs.append(row)
            probes.append(row + f" {[build.quote(b) for b in baskets]}")
    rng.shuffle(logs)
    return _decision("11", i, f"Simulated checkout drills for baskets {baskets} in pence. "
                     "Valid = up AND quotes equal basket sum plus 300 once per order. "
                     "For each site, first stop B if base invalid, else K if new valid, "
                     "else R if restore valid AND matches base version and shipping setting, "
                     "else H. Each drill probes all three regardless. Reply three letters "
                     "in XYZ order, e.g. KRH.",
                     {"config_log": "Shipping adds 300 per item or order\n" + "\n".join(logs),
                      "replay_baskets": "Site stage version setting health quotes\n" +
                                        "\n".join(probes)}, "replay_baskets", "".join(verdicts))


def _deliveries(i, trace):
    queued, results = [], []
    for event in trace:
        if event in queued:
            results.append("S")
        elif any(e.key == event.key for e in queued):
            results.append("R")
        else:
            paid = any(e.order == event.order and e.action == "paid" for e in queued)
            if (event.action == "paid" and not paid) or (paid and event in recurrence.APPROVED):
                queued.append(event)
                results.append("Q")
            else:
                results.append("R")
    outbox = recurrence.Outbox()
    baseline = "".join(outbox.receive(e)[0] for e in trace)
    rows = [f"{e.key} {e.order} {e.action}" for e in trace]
    audit = [f"{j} {row} {'yes' if e in recurrence.APPROVED else 'no'}"
             for j, (row, e) in enumerate(zip(rows, trace), 1)]
    return _decision("12", i, "Empty receipt queue. For each arrival, S for exact retry of a "
                     "queued event, R if a queued key now has a different payload. Otherwise "
                     "Q a paid event only for an order without a queued paid event, Q a resend "
                     "only with exact approval AND a queued paid event for this order, else R. "
                     "Only Q changes state. Return one letter per row in arrival order, "
                     "no separators, e.g. QSR.",
                     {"event_log": "Approved resends: r3 A17 only\nkey order action\n" +
                                   "\n".join(rows),
                      "join_approvals": "arrival key order action approved\n" + "\n".join(audit)},
                     "join_approvals", "".join(results), baseline)


def _queue(rng, i):
    keys = [f"e{k}" for k in rng.sample(range(10, 100), 5)]
    order = f"B{rng.randrange(10, 100)}"
    a = recurrence.Event(keys[0], "A17")
    b = recurrence.Event(keys[1], order)
    trace = [a, b, recurrence.RESEND, recurrence.RESEND, rng.choice([a, b]),
             recurrence.Event(keys[0], order), recurrence.Event(keys[2], "A17"),
             recurrence.Event(rng.choice(["r3", keys[3]]), order, "resend")]
    if i % 2:
        trace.extend([recurrence.Event(keys[4], "A17", "resend"), b])
    rng.shuffle(trace)
    return _deliveries(i, trace)


def cases(seed: int, n: int) -> list[Case]:
    result = []
    for make in (_race, _filter, _backfill, _reconcile, _rollout, _queue):
        for i in range(n):
            result.append(make(random.Random(f"{seed}-{make.__name__}-{i}"), i))
    return result
