"""Reproduce the offline audit in #103 with python -m tools.audit_quote_checks."""

from collections import Counter
from itertools import product
import json

from repair_lab import compat


SEED = 64102948537
COUNT = 48
INPUTS = tuple(product(range(1, 41), range(1, 41), (False, True)))
SWAP = {"+": "-", "-": "+", "min": "max", "max": "min", ">=": "<="}


def edits(expr, names):
    """Change one occurrence, even where the same subexpression occurs twice."""
    if type(expr) is int and expr > 0:
        yield expr - 1
        yield expr + 1
    elif isinstance(expr, str) and expr in names:
        yield names[1 - names.index(expr)]
    elif isinstance(expr, list):
        op, *args = expr
        if op == "if":
            yield [op, args[0], args[2], args[1]]
        elif op in SWAP:
            yield [SWAP[op], *args]
        for i, arg in enumerate(args):
            for new in edits(arg, names):
                yield [op, *args[:i], new, *args[i + 1:]]


def audit_ticket(ticket):
    reference = json.loads(compat.demo(ticket))
    # Only the expression changes. All legal ways of binding the arguments
    # reduce to these 3,200 inputs, including omitted defaults and named calls.
    names = (*ticket.args, ticket.option)
    values = [dict(zip(names, point)) for point in INPUTS]

    def prices(expr):
        run = compat._compile(expr, names)
        return tuple(map(run, values))

    correct = tuple(compat._expected(ticket, *point) for point in INPUTS)
    if prices(reference["price"]) != correct:
        raise ValueError("Reference disagrees with the independent price calculation")
    # The other deliberate faults change the signature, default or return type.
    known = {prices(json.loads(compat.demo(ticket, fault))["price"])
             for fault in ("always", "feature", "boundary")}
    seen = set()
    counts = Counter()
    example = None
    for expr in edits(reference["price"], ticket.args):
        plan = json.dumps(dict(reference, price=expr), separators=(",", ":"))
        check = compat.assess(ticket, plan)
        if not check.valid:
            raise ValueError(check.feedback)
        counts["generated"] += 1
        actual = prices(expr)
        if actual == correct:
            counts["equivalent"] += 1
        elif actual in known:
            counts["known"] += 1
        elif actual in seen:
            counts["duplicate"] += 1
        else:
            seen.add(actual)
            if check.visible < compat.VISIBLE:
                counts["original"] += 1
            elif not check.passed:
                counts["extra"] += 1
            else:
                counts["missed"] += 1
                if example is None:
                    i = next(i for i, value in enumerate(actual) if value != correct[i])
                    call, expected = compat._example(ticket, "pos", *INPUTS[i])
                    execute, _ = compat._adapter(ticket, plan)
                    example = (ticket, plan, call, expected, execute(call))
    return counts, example


def audit():
    rows = {family: Counter() for family in compat.FAMILIES}
    first = None
    for ticket in compat.tickets(SEED, COUNT):
        counts, example = audit_ticket(ticket)
        rows[ticket.family].update(counts)
        first = first or example
    rows["total"] = sum(rows.values(), Counter())
    return rows, first


def main():
    rows, first = audit()
    columns = ("generated", "equivalent", "known", "duplicate", "original", "extra", "missed")
    print("family", *columns)
    for family, counts in rows.items():
        print(family, *(counts[key] for key in columns))
    if first:
        ticket, plan, call, expected, actual = first
        print("First missed fault on ticket", ticket.index, ticket.family)
        print(ticket.task.splitlines()[0])
        print("Reference", compat.demo(ticket))
        print("Changed  ", plan)
        print(call, "expected", expected, "got", actual)


if __name__ == "__main__":
    main()
