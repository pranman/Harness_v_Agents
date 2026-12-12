"""Seeded quote adapters. Only the ticket text and public checks go to a solver."""

from dataclasses import dataclass
from functools import lru_cache
import hashlib
from inspect import Parameter, Signature
import json
import operator
import random


VISIBLE = 5
FAMILIES = ("tier", "cap", "rebate", "excess")


@dataclass(frozen=True)
class Ticket:
    index: int
    family: str
    args: tuple[str, str]
    rates: tuple[int, int]
    default: int
    option: str
    threshold: int
    fee: int
    rate: int

    @property
    def task(self):
        a, b = self.args
        k, fee, r = self.threshold, self.fee, self.rate
        change = {
            "tier": f"add {fee}p for {a} below {k} and {2 * fee}p for {a} >= {k}",
            "cap": (f"for {a} >= {k} add {r}p per {b}, with a minimum extra of 40p "
                    f"and a maximum extra of {fee}p"),
            "rebate": f"for {a} >= {k} deduct {r}% of the old price, rounding the deduction down",
            "excess": f"for {a} >= {k} add {fee}p plus {r}p for every unit of {a} above {k}",
        }[self.family]
        examples = "\n".join(f"{call} -> {expected}" for call, expected in _visible(self))
        return (
            f"Extend quote({a}, {b}={self.default}). Both inputs are integers 1..40. Preserve "
            f"positional, named, mixed and omitted arguments. The old result is integer pence, "
            f"{self.rates[0]}*{a} + {self.rates[1]}*{b}. Add the keyword-only boolean "
            f"{self.option}=False. Only when true, {change}. In all other cases keep the old price.\n"
            'Adapter JSON fields: "args" (two existing parameter names in positional order), '
            '"default" (integer default of the second), "option" (new flag name), '
            '"price" (entire result expression). Use integer constants, parameter names as '
            'strings or nested prefix arrays. Binary operators + - * // min max < <= > >= =. '
            'Use ["if",condition,yes,no] for a choice. Example expression ["*",2,"x"]. '
            'Maximum 1024 characters, 9 levels including leaves, constants -100000..100000.\n'
            'Five existing checks:\n' + examples
        )


PRACTICE = Ticket(-1, "tier", ("weight", "zone"), (40, 75), 1, "tracked", 10, 100, 10)


def tickets(seed: int, count: int) -> list[Ticket]:
    result = []
    for i in range(count):
        rng = random.Random(f"adapter:{seed}:{i}")
        result.append(Ticket(
            i, FAMILIES[i % 4], rng.choice((("weight", "zone"), ("items", "distance"),
                                           ("units", "area"), ("boxes", "miles"))),
            tuple(rng.sample(range(25, 91, 5), 2)), rng.randint(2, 5),
            rng.choice(("tracked", "express", "signed", "priority")),
            rng.randint(7, 15), rng.randint(90, 145), rng.randint(8, 15),
        ))
    return result


def demo(ticket, fault=""):
    """Reference and deliberate mistakes for offline checks. Never used to propose repairs."""
    a, b = ticket.args
    flag, fee, r, k = ticket.option, ticket.fee, ticket.rate, ticket.threshold
    base = ["+", ["*", ticket.rates[0], a], ["*", ticket.rates[1], b]]
    extra = {
        "tier": fee * 2,
        "cap": ["min", fee, ["max", 40, ["*", r, b]]],
        "rebate": ["-", 0, ["//", ["*", base, r], 100]],
        "excess": ["+", fee, ["*", r, ["-", a, k]]],
    }[ticket.family]
    threshold = [">" if fault == "boundary" else ">=", a, k]
    change = ["if", threshold, extra, fee if ticket.family == "tier" else 0]
    price = ["+", base, ["if", flag, change, 0]]
    if fault == "feature":
        price = base
    elif fault == "always":
        price = ["+", base, change]
    elif fault == "type":
        price = ["if", flag, ["=", a, b], base]
    elif fault not in ("", "swap", "boundary", "default"):
        raise ValueError("Unknown demonstration fault")
    return json.dumps(dict(args=[b, a] if fault == "swap" else [a, b],
                           default=ticket.default + (fault == "default"), option=flag,
                           price=price), separators=(",", ":"))


# The checker computes prices directly from the ticket, independently of the
# plan interpreter and the example solution. An omitted argument uses the old
# default, even if the proposed adapter gives it a different one.
def _expected(t, x, y, enabled):
    price = x * t.rates[0] + y * t.rates[1]
    if not enabled:
        return price
    if t.family == "tier":
        return price + (t.fee if x < t.threshold else 2 * t.fee)
    if x < t.threshold:
        return price
    if t.family == "cap":
        return price + max(40, min(y * t.rate, t.fee))
    if t.family == "rebate":
        return price - (price * t.rate // 100)
    return price + t.fee + (x - t.threshold) * t.rate


@dataclass(frozen=True)
class Call:
    args: tuple
    kwargs: tuple

    def __str__(self):
        parts = [str(v) for v in self.args] + [f"{k}={v}" for k, v in self.kwargs]
        return "quote(" + ", ".join(parts) + ")"


def _example(t, shape, x, y, flag=None):
    a, b = t.args
    args, kwargs = {
        "named": ((), {a: x, b: y}), "pos": ((x, y), {}),
        "mixed": ((x,), {b: y}), "default": ((x,), {}),
    }[shape]
    if shape == "default":
        y = t.default
    if flag is not None:
        kwargs[t.option] = flag
    return Call(args, tuple(kwargs.items())), _expected(t, x, y, flag)


def _visible(t):
    return [_example(t, "named", x, y) for x, y in ((2, 3), (4, 1), (1, 4))] + [
        _example(t, "pos", x, x) for x in (1, 4)]


_OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "//": operator.floordiv,
        "min": min, "max": max, "<": operator.lt, "<=": operator.le, ">": operator.gt,
        ">=": operator.ge, "=": operator.eq}


def _compile(expr, names, level=1):
    """Translate a bounded expression to closures over integers and booleans only."""
    if level > 9:
        raise ValueError("expression too deep")
    if type(expr) is int and abs(expr) <= 100_000:
        return lambda values: expr
    if isinstance(expr, str) and expr in names:
        return lambda values: values[expr]
    if not isinstance(expr, list) or not expr or not isinstance(expr[0], str):
        raise ValueError("unknown expression or parameter")
    op = expr[0]
    if op == "if" and len(expr) == 4:
        cond, yes, no = (_compile(e, names, level + 1) for e in expr[1:])
        return lambda values: yes(values) if cond(values) else no(values)
    if op not in _OPS or len(expr) != 3:
        raise ValueError("unknown operator or wrong number of arguments")
    left, right = (_compile(e, names, level + 1) for e in expr[1:])
    return lambda values: _OPS[op](left(values), right(values))


def _distinct(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("duplicate field")
    return values


def _adapter(ticket, answer):
    if not isinstance(answer, str) or not 1 <= len(answer) <= 1024:
        raise ValueError("expected one adapter of up to 1024 characters")
    try:
        obj = json.loads(answer, object_pairs_hook=_distinct)
    except (ValueError, RecursionError):
        raise ValueError("malformed JSON or duplicate field") from None
    if type(obj) is not dict or set(obj) != {"args", "default", "option", "price"}:
        raise ValueError("expected args, default, option and price")
    if (type(obj["args"]) is not list or len(obj["args"]) != 2
            or not all(name in obj["args"] for name in ticket.args)
            or obj["option"] != ticket.option or type(obj["default"]) is not int
            or not 1 <= obj["default"] <= 40):
        raise ValueError("invalid argument names, option or default")
    a, b = obj["args"]
    signature = Signature([Parameter(a, Parameter.POSITIONAL_OR_KEYWORD),
                           Parameter(b, Parameter.POSITIONAL_OR_KEYWORD, default=obj["default"]),
                           Parameter(ticket.option, Parameter.KEYWORD_ONLY, default=False)])
    price = _compile(obj["price"], signature.parameters)

    def run(call):
        try:
            bound = signature.bind(*call.args, **dict(call.kwargs))
        except TypeError:
            return "argument binding error"
        bound.apply_defaults()
        try:
            result = price(bound.arguments)
        except ArithmeticError:
            return "arithmetic error"
        if type(result) is not int:
            return "wrong return type"
        return result if abs(result) < 10**9 else "out of range"

    return run, json.dumps(obj, sort_keys=True, separators=(",", ":"))


@lru_cache(maxsize=128)
def witnesses(t):
    """Each additional probe must accept a good plan and expose its assigned defect."""
    k = t.threshold
    checks = (
        ("swap", _example(t, "pos", 2, 3)),
        ("swap", _example(t, "mixed", 2, 3)),
        ("default", _example(t, "default", 6, None)),
        ("always", _example(t, "named", k + 2, 20, False)),
        ("type", _example(t, "mixed", k - 1, 21, True)),
        ("boundary", _example(t, "pos", k, 2, True)),
        ("feature", _example(t, "default", k + 1, None, True)),
        ("feature", _example(t, "named", k + 2, 24, True)),
    )
    reference, _ = _adapter(t, demo(t))
    for fault, (call, expected) in checks:
        mutant, _ = _adapter(t, demo(t, fault))
        if reference(call) != expected or mutant(call) == expected:
            raise ValueError(f"Unverified {fault} probe")
    return checks


@dataclass(frozen=True)
class Check:
    valid: bool
    canonical: str
    mask: tuple[bool, ...]
    feedback: str
    visible_total: int = VISIBLE

    @property
    def visible(self):
        return sum(self.mask[:VISIBLE])

    @property
    def probes(self):
        return sum(self.mask[VISIBLE:])

    @property
    def total(self):
        return len(self.mask) - VISIBLE

    @property
    def passed(self):
        return all(self.mask)


def assess(ticket, answer, *, probes=True):
    """Keep every public result for regression detection. Reveal one failure at a time."""
    examples = _visible(ticket)
    if probes:
        examples.extend(example for _, example in witnesses(ticket))
    try:
        execute, canonical = _adapter(ticket, answer)
    except ValueError as error:
        return Check(False, "", (False,) * len(examples), f"invalid {error}")
    mask = []
    feedback = ""
    for i, (call, expected) in enumerate(examples):
        actual = execute(call)
        mask.append(actual == expected)
        if actual != expected and not feedback:
            group = "visible" if i < VISIBLE else "probe"
            feedback = f"{group} {call} expected {expected}, got {actual}"
    return Check(True, canonical, tuple(mask), feedback)


def _scoring(t, seed):
    """Separate random stream, unseen calls only. Keep grading out of assess()."""
    rng = random.Random(f"grading:{seed}:{t.index}")
    seen = {call for call, _ in _visible(t)}
    seen.update(call for _, (call, _) in witnesses(t))
    for flag in (None, False, True):
        for shape in ("pos", "mixed", "named", "default"):
            for x in (t.threshold - 1, t.threshold, t.threshold + 1,
                      rng.randint(1, t.threshold - 2), rng.randint(t.threshold + 3, 40)):
                # A defaulted call has no second input to vary. If a public
                # probe used that call, choose another first argument instead.
                for value in rng.sample(range(1, 41), 40):
                    if shape == "default":
                        call, price = _example(t, shape, x, None, flag)
                        x = value
                    else:
                        call, price = _example(t, shape, x, value, flag)
                    if call not in seen:
                        break
                else:
                    raise ValueError("No unused caller available")
                seen.add(call)
                yield flag is True, call, price


def scoring_digest(sample, seed):
    records = [(t.index, active, str(call), value) for t in sample
               for active, call, value in _scoring(t, seed)]
    return hashlib.sha256(json.dumps(records, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Grade:
    preservation: bool
    feature: bool

    @property
    def passed(self):
        return self.preservation and self.feature


def grade_details(ticket, answer, seed):
    """Grade the frozen submission on the five originals and fresh calls, never probe scores."""
    try:
        run, _ = _adapter(ticket, answer)
    except ValueError:
        return Grade(False, False)
    good = [all(run(call) == value for call, value in _visible(ticket)), True]
    for active, call, value in _scoring(ticket, seed):
        if run(call) != value:
            good[active] = False
    return Grade(*good)


def grade(ticket, answer, seed):
    return grade_details(ticket, answer, seed).passed
