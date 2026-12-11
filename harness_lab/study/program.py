"""A small ordered rule language. Candidate data has no I/O or Python operations."""

import ast
from dataclasses import dataclass
import json


# This is the entire instruction set. A model must choose predicates, order,
# scale and import handling. No arbitrary patterns, templates or executable text.
FIELDS = {
    "target": ("direct", "alias", "unknown", "any"),
    "customer": ("name", "lookup", "any"),
    "amount": ("bounded", "other", "any"),
    "currency": ("GBP", "other", "any"),
    "action": ("scale2", "scale0", "twice", "review", "leave"),
}
MAX_RULES = 8
MAX_BYTES = 4096


@dataclass(frozen=True)
class Program:
    rules: tuple[tuple[str, ...], ...]
    decimal_import: str
    save: bool

    @classmethod
    def parse(cls, text):
        if not isinstance(text, str) or len(text.encode()) > MAX_BYTES:
            raise ValueError("Program too large")
        try:
            raw = json.loads(text)
        except RecursionError as error:
            raise ValueError("Program too deep") from error
        if type(raw) is not dict or set(raw) != {"rules", "decimal_import", "save"}:
            raise ValueError("Unknown instruction")
        rules = raw["rules"]
        if (type(rules) is not list or not 1 <= len(rules) <= MAX_RULES
                or raw["decimal_import"] not in ("reuse", "never", "always")
                or type(raw["save"]) is not bool):
            raise ValueError("Invalid program settings")
        for rule in rules:
            if (type(rule) is not list or len(rule) != len(FIELDS)
                    or any(word not in options for word, options in zip(rule, FIELDS.values()))):
                raise ValueError("Invalid rule")
        return cls(tuple(map(tuple, rules)), raw["decimal_import"], raw["save"])

    def apply(self, source):
        if len(source.encode()) > MAX_BYTES:
            raise ValueError("Source too large")
        # Sources come from the trusted ticket loader. Never parse solver-supplied
        # Python. The candidate only selects operations over an immutable source.
        lines = source.splitlines(keepends=True)
        targets = {}
        reviews = []
        edited = False
        for node in ast.parse(source).body:
            if isinstance(node, ast.Import):
                for item in node.names:
                    if item.name == "payments":
                        targets[item.asname or item.name] = "alias" if item.asname else "direct"
            if not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call):
                continue
            call = node.value
            if (not isinstance(call.func, ast.Attribute) or call.func.attr != "charge"
                    or not isinstance(call.func.value, ast.Name) or len(call.args) != 3):
                continue
            name = call.func.value.id
            customer, amount, currency = call.args
            literal = isinstance(amount, ast.Constant) and type(amount.value) is int
            features = (
                targets.get(name, "unknown"),
                "name" if isinstance(customer, ast.Name) else "lookup",
                "bounded" if literal and 0 <= amount.value <= 999_999_999 else "other",
                "GBP" if isinstance(currency, ast.Constant) and currency.value == "GBP" else "other",
            )
            action = next((rule[-1] for rule in self.rules
                           if all(cond in ("any", feature)
                                  for cond, feature in zip(rule[:-1], features))), "leave")
            if action == "review":
                reviews.append({"line": node.lineno, "reason": "Check " + "/".join(features)})
            elif action != "leave" and literal:
                pence = amount.value
                value = str(pence) if action == "scale0" else f"{pence // 100}.{pence % 100:02}"
                line = (f"{name}.create_charge(customer_id={ast.unparse(customer)}, "
                        f'amount=Decimal("{value}"), currency={ast.unparse(currency)})\n')
                lines[node.lineno - 1] = line * (2 if action == "twice" else 1)
                edited = True
        statement = "from decimal import Decimal\n"
        if edited and (self.decimal_import == "always"
                       or self.decimal_import == "reuse" and statement not in lines):
            lines.insert(0, statement)
        return "".join(lines), reviews
