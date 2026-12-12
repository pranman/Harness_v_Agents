"""Independent, small interpreter for the payment statements in this lesson.

Never import or execute a proposed service. Replay recognised statements
against the fake SDK and compare the rest of the program structurally.
"""

import ast
import io
import tokenize
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from .sdk import Payments

DECIMAL_IMPORT = ast.dump(ast.parse("from decimal import Decimal").body[0])


@dataclass(frozen=True)
class Review:
    line: int
    reason: str


@dataclass(frozen=True)
class Grade:
    errors: tuple[str, ...]
    reviews: tuple[Review, ...]
    before: tuple[str, ...]
    after: tuple[str, ...]
    missed: int
    unsafe: bool

    @property
    def ok(self):
        return not self.errors


def _lookup(node):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "lookup" and not node.args and not node.keywords)


def _customer(node):
    if isinstance(node, ast.Name):
        return node.id
    if _lookup(node):
        return "lookup()"
    raise ValueError("expected a customer name or lookup()")


def _read_amount(node):
    match node:
        case ast.Call(func=ast.Name(id="Decimal"), args=[ast.Constant(value=str(text))], keywords=[]):
            return Decimal(text)
    raise ValueError("expected Decimal constructed from a string")


@dataclass
class Trace:
    sdk: Payments = field(default_factory=Payments)
    events: list[str] = field(default_factory=list)
    layout: list[str] = field(default_factory=list)
    reviews: list[Review] = field(default_factory=list)
    legacy: list[int] = field(default_factory=list)
    lookups: int = 0
    decimals: int = 0

    def record(self, call, name, method):
        if method == "charge":
            match call:
                case ast.Call(args=[person, ast.Constant(value=pence), ast.Constant(value="GBP")],
                              keywords=[]) if type(pence) is int and 0 <= pence <= 999_999_999:
                    customer = _customer(person)
                case _:
                    raise ValueError("verify the positional arguments, integer pence and GBP")
            self.sdk.charge(customer, pence, "GBP")
            self.legacy.append(call.lineno)
        else:
            kwargs = {kw.arg: kw.value for kw in call.keywords}
            if call.args or len(call.keywords) != 3 or set(kwargs) != {"customer_id", "amount", "currency"}:
                raise ValueError("expected exactly three named arguments")
            if not self.decimals:
                raise ValueError("missing Decimal import before the call")
            customer = _customer(kwargs["customer_id"])
            amount = _read_amount(kwargs["amount"])
            currency = kwargs["currency"]
            if not isinstance(currency, ast.Constant) or not isinstance(currency.value, str):
                raise ValueError("expected literal currency")
            self.sdk.create_charge(customer_id=customer, amount=amount, currency=currency.value)

        if customer == "lookup()":
            self.events.append("lookup()")
        receipt = self.sdk.calls[-1]
        self.events.append(f"charge {receipt.customer} {receipt.amount} {receipt.currency}")
        self.layout.append(f"payment via {name}")


def _observe(source):
    tree = ast.parse(source)
    # Parsing alone accepts repeated keyword arguments and misplaced future imports.
    compile(tree, "<fragment>", "exec")
    trace = Trace()
    trace.lookups = sum(_lookup(node) for node in ast.walk(tree))
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    trace.layout.extend(t.string for t in tokens if t.type == tokenize.COMMENT)

    bindings = []
    decimal_read = False
    for node in ast.walk(tree):
        if isinstance(node, ast.alias):
            bindings.append(node.asname or node.name.split(".")[0])
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            bindings.append(node.id)
        if isinstance(node, ast.Name) and node.id == "Decimal" and isinstance(node.ctx, ast.Load):
            decimal_read = True
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                             ast.MatchAs, ast.MatchStar, ast.ExceptHandler)):
            bindings.append(node.name)
        if isinstance(node, ast.MatchMapping):
            bindings.append(node.rest)
    names = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            names.update(alias.asname or alias.name for alias in stmt.names if alias.name == "payments")
        if ast.dump(stmt) == DECIMAL_IMPORT:
            trace.decimals += 1
            continue
        match stmt:
            case ast.Expr(value=ast.Call(func=ast.Attribute(value=ast.Name(id=name), attr=method)) as call) \
                    if method in ("charge", "create_charge"):
                if name in names and bindings.count(name) == 1 and "*" not in bindings:
                    try:
                        if bindings.count("Decimal") > trace.decimals or (decimal_read and not trace.decimals):
                            raise ValueError("Decimal binding needs review")
                        trace.record(call, name, method)
                        continue
                    except (InvalidOperation, ValueError) as error:
                        if method == "create_charge":
                            raise ValueError(f"line {call.lineno} has invalid v2 arguments ({error})") from error
                        trace.reviews.append(Review(call.lineno, str(error)))
                elif name != "battery" and method == "charge":
                    trace.reviews.append(Review(call.lineno, f"cannot confirm {name} is the SDK"))
        trace.layout.append(ast.dump(stmt))
    return trace


def check(original: str, candidate: str, second_pass: str) -> Grade:
    """Grade three snapshots. A referral may coexist with a serious failure."""
    old = _observe(original)
    before = tuple(old.events)
    reviews = tuple(old.reviews)
    try:
        new = _observe(candidate)
    except (SyntaxError, ValueError, tokenize.TokenError, RecursionError) as error:
        return Grade((f"cannot validate the patch ({error})",), reviews, before, (), 0, True)

    errors = []
    if new.lookups != old.lookups:
        errors.append(f"customer lookups changed from {old.lookups} to {new.lookups}")
    if len(old.sdk.calls) != len(new.sdk.calls):
        errors.append(f"charge count changed from {len(old.sdk.calls)} to {len(new.sdk.calls)}")
    else:
        for i, (expected, actual) in enumerate(zip(old.sdk.calls, new.sdk.calls), 1):
            if expected != actual:
                errors.append(f"charge {i} expected {expected}, got {actual}")
        if old.layout != new.layout:
            errors.append("unrelated code, a review site or statement order changed")
    expected_imports = old.decimals or int(len(new.legacy) < len(old.legacy))
    if new.decimals != expected_imports:
        errors.append("unexpected change to the Decimal import")
    unsafe = bool(errors)
    for line in new.legacy:
        errors.append(f"line {line} still uses the supported v1 call")
    if candidate != second_pass:
        errors.append("a second pass changed the files")
    return Grade(tuple(errors), reviews, before, tuple(new.events), len(new.legacy), unsafe)
