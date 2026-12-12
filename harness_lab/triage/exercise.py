"""The grader checks injected facts. It never infers a diagnosis from a solver's view."""

from dataclasses import dataclass

from .views import Ticket, local_rules, starting_view


@dataclass(frozen=True)
class Case:
    group: str
    ticket: Ticket
    # None means the terminal record of a required attempt is absent.
    expected: tuple[tuple[int, str], ...] | None


def grade(expected, answer):
    if not isinstance(answer, dict):
        return "failure"
    if set(answer) == {"review"} and answer["review"] is True:
        return "review" if expected is None else "unnecessary"
    pairs = answer.get("causes")
    if set(answer) != {"causes"} or not isinstance(pairs, list) or not pairs:
        return "failure"
    if any(not isinstance(p, list) or len(p) != 2 or type(p[0]) is not int
           or not isinstance(p[1], str) for p in pairs):
        return "failure"
    if expected is None:
        return "guess"
    return "diagnosed" if sorted(map(tuple, pairs)) == sorted(expected) else "wrong"


LOG = (
    "42 cache@1 ERROR - mirror timed out",
    "41 schema@1 ERROR - disk full",
    "42 cache@2 OK - retry succeeded",
    "42 schema@1 ERROR - duplicate field order_id",
    "42 preview@1 ERROR - screenshot missing",
    "42 package@1 ERROR schema@1,cache@2 generated client missing",
    "42 schema@2 OK - duplicate removed",
    "42 publish@1 ERROR package@1 archive unavailable",
)
EXAMPLE = Case("lesson", Ticket("42", LOG), ((4, "invalid"),))
GAP = Case("lesson", Ticket("42", LOG[:3] + LOG[4:]), None)


def demonstrate():
    print("Offline exercise | Why did publish@1 fail in build 42?")
    for line, row in enumerate(LOG, 1):
        print(line, row)
    for arm in ("A", "B"):
        print(f"\nStarting view {arm}")
        print(starting_view(EXAMPLE.ticket, arm))
    print("\nA tempting answer | line 6, missing |", grade(EXAMPLE.expected, {"causes": [[6, "missing"]]}))
    print("Package read schema@1. The success on line 7 came too late.")
    for title, case in (("Original log", EXAMPLE), ("Without line 4", GAP)):
        answer = local_rules(case.ticket)
        print(f"{title} | local rules | {answer} | {grade(case.expected, answer)}")
