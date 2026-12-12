"""Engineering decisions on reproducible simulations and historical observations."""

import random
import sqlite3
from contextlib import closing

from . import Case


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


def cases(seed: int, n: int) -> list[Case]:
    result = []
    for make in (_race,):
        for i in range(n):
            result.append(make(random.Random(f"{seed}-{make.__name__}-{i}"), i))
    return result
