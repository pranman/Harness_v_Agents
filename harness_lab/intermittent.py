"""Chapter 07. Replay two shoppers competing for the last unit."""

import argparse
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from itertools import permutations

SCHEDULES = sorted({"".join(turns) for turns in permutations("AABB")})


@dataclass(frozen=True)
class Result:
    remaining: int
    winners: tuple[str, ...]
    events: tuple[str, ...]

    @property
    def correct(self):
        return self.remaining == 0 and len(self.winners) == 1


def replay(schedule, *, guarded):
    """First turn reads availability. Second turn tries to reserve the unit."""
    if schedule not in SCHEDULES:
        raise ValueError("schedule needs exactly two A turns and two B turns")
    seen, winners, events = {}, [], []
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        db.execute("CREATE TABLE stock (remaining INTEGER NOT NULL)")
        db.execute("INSERT INTO stock VALUES (1)")
        for shopper in schedule:
            if shopper not in seen:
                seen[shopper] = db.execute("SELECT remaining FROM stock").fetchone()[0]
                events.append(f"{shopper} saw {seen[shopper]}")
                continue

            if guarded:
                # The same statement checks current stock and claims the unit.
                update = db.execute("UPDATE stock SET remaining = remaining - 1 WHERE remaining > 0")
                won = update.rowcount == 1
            else:
                won = seen[shopper] > 0
                if won:
                    db.execute("UPDATE stock SET remaining = ?", (seen[shopper] - 1,))
            if won:
                winners.append(shopper)
            events.append(f"{shopper} {'reserved' if won else 'declined'}")
        remaining = db.execute("SELECT remaining FROM stock").fetchone()[0]
    return Result(remaining, tuple(winners), tuple(events))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule", choices=SCHEDULES, help="replay just one recorded order")
    args = parser.parse_args()
    print("Ticket | One unit in stock. Exactly one shopper can reserve it.")
    for schedule in [args.schedule] if args.schedule else SCHEDULES:
        print(f"\n{schedule}")
        for guarded in (False, True):
            result = replay(schedule, guarded=guarded)
            print("  conditional" if guarded else "  stale read ", " -> ".join(result.events))
            print("  PASS" if result.correct else "  OVERSELL",
                  f"| stock {result.remaining}, reservations {len(result.winners)}")
            if guarded and not result.correct:
                raise RuntimeError("conditional reservation broke the contract")


if __name__ == "__main__":
    main()
