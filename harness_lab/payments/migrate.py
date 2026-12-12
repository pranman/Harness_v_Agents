"""Approach D. Apply the published rules without a model or the checker."""

import argparse
import ast
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Review:
    line: int
    reason: str


@dataclass(frozen=True)
class Migration:
    source: str
    reviews: tuple[Review, ...]


def _bindings(tree):
    """Conservatively refuse a name that may have been rebound."""
    counts = Counter()
    for node in ast.walk(tree):
        if isinstance(node, ast.alias):
            counts[node.asname or node.name.partition(".")[0]] += 1
        elif isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            counts[node.id] += 1
        elif isinstance(node, ast.MatchMapping) and node.rest:
            # The **rest capture is a string on the pattern, not a Name node.
            counts[node.rest] += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                               ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
            counts[node.name] += 1
    return counts


def _replacement(call, name):
    if len(call.args) != 3 or call.keywords:
        raise ValueError("expected three positional arguments")
    customer, amount, currency = call.args
    if not isinstance(customer, ast.Name) and ast.unparse(customer) != "lookup()":
        raise ValueError("check the customer's evaluation order")
    if not isinstance(amount, ast.Constant) or type(amount.value) is not int:
        raise ValueError("confirm the amount is integer pence")
    pence = amount.value
    if not 0 <= pence <= 999_999_999:
        raise ValueError("amount outside the supported range")
    if not isinstance(currency, ast.Constant) or currency.value != "GBP":
        raise ValueError("only literal GBP is supported")
    pounds = f"{pence // 100}.{pence % 100:02d}"
    return (f"{name}.create_charge(customer_id={ast.unparse(customer)}, "
            f'amount=Decimal("{pounds}"), currency="GBP")')


def migrate(source: str) -> Migration:
    """Rewrite just the call spans. Keep the original comments and whitespace."""
    tree = ast.parse(source)
    counts = _bindings(tree)
    imports = {}
    decimal_line = None
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                if alias.name == "payments":
                    imports[alias.asname or "payments"] = stmt.lineno
        if isinstance(stmt, ast.ImportFrom) and ast.unparse(stmt) == "from decimal import Decimal":
            decimal_line = stmt.lineno

    # Introducing an import would also change pre-existing uses of a free
    # Decimal, including a customer supplied by the surrounding service.
    captures_decimal = decimal_line is None and any(
        isinstance(node, ast.Name) and node.id == "Decimal" and isinstance(node.ctx, ast.Load)
        for node in ast.walk(tree)
    )
    standalone = {stmt.value for stmt in tree.body if isinstance(stmt, ast.Expr)}
    local = set()
    for function in ast.walk(tree):
        if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = function.args
            parameters = {arg.arg for arg in args.posonlyargs + args.args + args.kwonlyargs}
            for node in ast.walk(function):
                if isinstance(node, ast.Name) and node.id in parameters:
                    local.add(node)

    # Python's AST columns count UTF-8 bytes, even when the text contains £.
    data = source.encode()
    offsets = [0]
    for line in data.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))
    edits = []
    reviews = []
    for call in ast.walk(tree):
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
            continue
        receiver = call.func.value
        if call.func.attr != "charge" or receiver in local:
            continue
        name = receiver.id if isinstance(receiver, ast.Name) else None
        if name == "battery" and name not in imports:
            continue
        try:
            if name not in imports or imports[name] >= call.lineno or counts[name] != 1 or counts["*"]:
                raise ValueError("cannot confirm the receiver is the SDK")
            if call not in standalone:
                raise ValueError("check the surrounding expression or function")
            if captures_decimal or counts["Decimal"] != int(decimal_line is not None) or (
                    decimal_line is not None and decimal_line >= call.lineno):
                raise ValueError("check the existing Decimal binding")
            start = offsets[call.lineno - 1] + call.col_offset
            stop = offsets[call.end_lineno - 1] + call.end_col_offset
            if b"#" in data[start:stop]:
                raise ValueError("preserve the comment inside the call")
            replacement = _replacement(call, name)
        except ValueError as error:
            reviews.append(Review(call.lineno, str(error)))
            continue
        edits.append((start, stop, replacement.encode()))

    if edits and decimal_line is None:
        # Insert above the SDK import, after any module docstring and future imports.
        position = offsets[min(imports.values()) - 1]
        newline = b"\r\n" if "\r\n" in source else b"\n"
        edits.append((position, position, b"from decimal import Decimal" + newline))
    output = bytearray()
    cursor = 0
    for start, stop, text in sorted(edits):
        output.extend(data[cursor:start])
        output.extend(text)
        cursor = stop
    output.extend(data[cursor:])
    return Migration(output.decode(), tuple(sorted(reviews, key=lambda r: r.line)))


def main():
    parser = argparse.ArgumentParser(description="Print migrated source without overwriting the input.")
    parser.add_argument("file", type=Path)
    path = parser.parse_args().file
    result = migrate(path.read_text(encoding="utf-8"))
    for review in result.reviews:
        print(f"{path}:{review.line} REVIEW {review.reason}", file=sys.stderr)
    sys.stdout.write(result.source)


if __name__ == "__main__":
    main()
