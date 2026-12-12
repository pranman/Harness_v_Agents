"""Seeded, read-only engineering decisions for chapters 01 to 06.

Each recommended view is also available to the general agent. The fixed
baseline, where supplied, is an answer to score, never a tool observation.
"""

import ast
import random
import re
from decimal import Decimal

from ..payments.migrate import migrate
from . import Case


def cases(seed: int, n: int) -> list[Case]:
    return [
        make(random.Random(f"{seed}:{make.__name__}:{index}"), index)
        for make in (_payments,)
        for index in range(n)
    ]


def _fields(answer: str) -> list[str]:
    """Allow spacing, case and list separators, but never discard duplicates."""
    return re.split(r"[,\s]+", re.sub(r"\s*=\s*", "=", answer.strip().lower()))


def _payments(rng, index):
    sdk = rng.choice(("pay", "billing", "sdk", "merchant"))
    header = ["from decimal import Decimal", f"import payments as {sdk}"]
    rows = [
        ("battery.charge(50)", None),
        (f"# {sdk}.charge(customer, 55, 'GBP')", None),
        (f'def refill({sdk}): {sdk}.charge(5)', None),
        (f"{sdk}.create_charge(customer_id=c, amount=Decimal('1.10'), currency='GBP')", None),
        (f'''note = "{sdk}.charge(c, 99, 'GBP')"''', None),
    ]
    amounts = [rng.randrange(10), rng.randrange(10, 10000) * 100]
    amounts += [rng.randrange(1, 999999999) for _ in range(rng.randrange(1, 4))]
    for position, pence in enumerate(amounts):
        customer = rng.choice(("customer", "user", "c")) if position else "lookup()"
        rows.append((f"{sdk}.charge({customer}, {pence}, 'GBP')", pence))
    review = index % 6 == 4
    if review:
        rows.append(((
            f"{sdk}.charge(c, quote(), 'GBP')", "gateway.charge(c, 5, 'GBP')",
            f"{sdk}.charge(c, 200, 'EUR')", f"{sdk}.charge(c, 1000000000, 'GBP')",
        )[index // 6 % 4], None))
    rng.shuffle(rows)
    expected = [f"{line}={Decimal(pence).scaleb(-2):.2f}"
                for line, (_, pence) in enumerate(rows, 3) if pence is not None]
    lines = header + [text for text, _ in rows]
    source = "\n".join(lines)
    inventory = [f"{stmt.lineno} {ast.unparse(stmt)}" for stmt in ast.parse(source).body
                 if isinstance(stmt, (ast.Import, ast.ImportFrom, ast.Expr))]

    # Apply chapter D to the actual source. The pre-existing Decimal import
    # keeps the one-line statements aligned with their original line numbers.
    patch = migrate(source)
    edits = [f"{i}={ast.literal_eval(ast.parse(new).body[0].value.keywords[1].value.args[0])}"
             for i, (old, new) in enumerate(zip(lines, patch.source.splitlines()), 1)
             if old != new]
    return Case(
        "01", index,
        "Plan an atomic Python SDK migration. List ALL top-level payments.charge calls "
        "(including import aliases) in source order. A fixed rewrite preserves the customer "
        "expression once. Convert literal integer pence 0..999999999 to GBP with two decimals. "
        "Require three positional arguments and literal 'GBP'. REVIEW the entire batch for "
        "any unsupported charge or unknown receiver. Ignore battery, local parameters, text "
        "and create_charge. Answer space-separated line=pounds pairs like 17=0.05 21=2.30.",
        {"numbered_source": "\n".join(f"{i} {s}" for i, s in enumerate(lines, 1)),
         "top_level_calls_and_imports": "\n".join(inventory)},
        "top_level_calls_and_imports",
        lambda answer: not review and _fields(answer) == expected,
        needs_review=review, baseline="REVIEW" if patch.reviews else " ".join(edits),
    )
