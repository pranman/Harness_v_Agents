"""Chapter 06. Replay real call shapes and check their observable results."""

import argparse
import inspect
from typing import NamedTuple


def quote(weight, zone):
    return 40 * weight + 75 * zone


def additive(weight, zone, *, tracked=False):
    return 40 * weight + 75 * zone + (100 if tracked else 0)


def reordered(zone, weight):
    return 40 * weight + 75 * zone


def required(weight, zone, *, tracked):
    return 40 * weight + 75 * zone + (100 if tracked else 0)


class Caller(NamedTuple):
    label: str
    args: tuple
    kwargs: dict


CALLERS = (
    Caller("counter", (2, 3), {}),
    Caller("website", (), {"weight": 2, "zone": 3}),
    Caller("mobile", (2,), {"zone": 3}),
)


def replay(candidate, caller):
    expected = quote(*caller.args, **caller.kwargs)
    try:
        inspect.signature(candidate).bind(*caller.args, **caller.kwargs)
    except TypeError as error:
        return "REJECTED", str(error)
    try:
        actual = candidate(*caller.args, **caller.kwargs)
    except Exception as error:
        return "RAISED", type(error).__name__
    if type(actual) is not type(expected) or actual != expected:
        return "CHANGED", f"expected {expected!r}, got {actual!r}"
    return "MATCH", f"{actual}p"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keywords-only", action="store_true", help="replay only the website caller")
    args = parser.parse_args()
    print("Ticket | Extend quote(weight, zone) with optional tracking. Keep existing callers working.")
    for candidate in (additive, reordered, required):
        print(f"\n{candidate.__name__}{inspect.signature(candidate)}")
        for caller in CALLERS:
            if args.keywords_only and caller.args:
                continue
            status, detail = replay(candidate, caller)
            print(f"  {caller.label:8} {status:9} {detail}")


if __name__ == "__main__":
    main()
