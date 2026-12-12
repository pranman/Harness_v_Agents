"""Chapter 03. Follow a failed build's dependencies through a noisy log."""

import argparse
from dataclasses import dataclass

# Each terminal event gives the job, outcome, prerequisites and diagnostic.
LOG = """cache ERROR - mirror timed out
assets OK - copied icons
schema ERROR - duplicate field order_id
cache OK - mirror responded on retry
preview ERROR - screenshot unavailable
package ERROR schema,assets generated client missing
publish ERROR package,cache archive unavailable"""


@dataclass(frozen=True)
class Event:
    line: int
    status: str
    needs: tuple[str, ...]
    message: str


def latest(log):
    jobs = {}
    for line, text in enumerate(log.splitlines(), 1):
        job, status, needs, message = text.split(maxsplit=3)
        if status not in {"OK", "ERROR"}:
            raise ValueError(f"unknown outcome on line {line}")
        jobs[job] = Event(line, status, () if needs == "-" else tuple(needs.split(",")), message)
    return jobs


def diagnose(log, target="publish"):
    """Return upstream failures and unresolved evidence, each with a dependency path."""
    jobs = latest(log)
    roots, gaps = [], []

    def follow(name, path):
        route = (*path, name)
        if name in path or name not in jobs:
            gaps.append(route)
            return
        event = jobs[name]
        if event.status == "OK":
            return
        blockers = [dep for dep in event.needs if dep not in jobs or jobs[dep].status == "ERROR"]
        if not blockers:
            roots.append((route, event))
        for dep in blockers:
            follow(dep, route)

    follow(target, ())
    return roots, gaps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truncated", action="store_true", help="omit the schema job's terminal event")
    args = parser.parse_args()
    log = "\n".join(line for line in LOG.splitlines() if not (args.truncated and line.startswith("schema ")))
    print("Ticket | Why did publish fail?\n   job     status  needs   message")
    for number, line in enumerate(log.splitlines(), 1):
        print(f"{number:2} {line}")
    print("\nFirst ERROR | cache recovered. Last ERROR | publish reports a missing archive.")
    roots, gaps = diagnose(log)
    for route, event in roots:
        print(f"UPSTREAM | {' -> '.join(route)} | line {event.line} | {event.message}")
    for route in gaps:
        print(f"UNKNOWN | {' -> '.join(route)} | recover the missing evidence")


if __name__ == "__main__":
    main()
