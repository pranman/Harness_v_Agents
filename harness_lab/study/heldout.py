"""Decode a custodian's private, fictional workload without accepting free text."""

import ast

from .protocol import DEVELOPMENT, PUBLIC, Ticket


def _source(file):
    if not isinstance(file, list) or not 2 <= len(file) <= 9:
        raise ValueError("Expect a receiver and one to eight statements")
    name, *statements = file
    if name not in ("payments", "card", "sdk", "api"):
        raise ValueError("Unknown receiver")
    lines = ["import payments" + ("" if name == "payments" else " as " + name)]
    for operation in statements:
        if operation == "battery":
            lines.append("battery.charge(5)")
        elif operation == "variable":
            lines.append(f'{name}.charge(customer, total, "GBP")')
        elif operation == "existing":
            if lines[0] != "from decimal import Decimal":
                lines.insert(0, "from decimal import Decimal")
            lines.append(f'{name}.create_charge(customer_id=customer, amount=Decimal("7.50"), '
                         'currency="GBP")')
        else:
            if (not isinstance(operation, list) or len(operation) != 2
                    or operation[0] not in ("call", "lookup", "gateway", "eu")
                    or type(operation[1]) is not int or not 0 <= operation[1] <= 999_999_999):
                raise ValueError("Invalid fictional call")
            kind, amount = operation
            customer = "lookup()" if kind == "lookup" else "customer"
            target = "gateway" if kind == "gateway" else name
            currency = "EUR" if kind == "eu" else "GBP"
            lines.append(f'{target}.charge({customer}, {amount}, "{currency}")')
    return "\n".join(lines) + "\n"


def _shape(source):
    # Comments, whitespace, aliases and changed amounts do not make a new family.
    tree = ast.parse(source)
    aliases = {a.asname for a in ast.walk(tree) if isinstance(a, ast.alias) and a.asname}
    for node in ast.walk(tree):
        if isinstance(node, ast.alias) and node.asname:
            node.asname = "alias"
        if isinstance(node, ast.Name) and node.id in aliases:
            node.id = "alias"
        if isinstance(node, ast.Constant) and type(node.value) is int:
            node.value = 0
    return ast.dump(tree)


def decode(recipes):
    if not isinstance(recipes, list) or not 2 <= len(recipes) <= 32:
        raise ValueError("Expect 2 to 32 new service families")
    known = {_shape(s) for ticket in DEVELOPMENT + PUBLIC for s in ticket.sources}
    tickets = []
    for n, files in enumerate(recipes, 1):
        if not isinstance(files, list) or not 1 <= len(files) <= 12:
            raise ValueError("Expect one to twelve files per service")
        sources = tuple(_source(file) for file in files)
        shapes = set(map(_shape, sources))
        if known & shapes:
            raise ValueError("A service shape already belongs to another family")
        known.update(shapes)
        tickets.append(Ticket(f"held-{n:02}", sources))
    return tuple(tickets)
