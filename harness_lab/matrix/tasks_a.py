"""Seeded, read-only engineering decisions for chapters 01 to 06.

Each recommended view is also available to the general agent. The fixed
baseline, where supplied, is an answer to score, never a tool observation.
"""

import ast
import inspect
import random
import re
import sqlite3
from contextlib import closing
from decimal import Decimal
from itertools import combinations

from .. import api, mutation, queries
from ..payments.migrate import migrate
from ..triage.views import Ticket, local_rules, lookup, starting_view
from . import Case


def cases(seed: int, n: int) -> list[Case]:
    return [
        make(random.Random(f"{seed}:{make.__name__}:{index}"), index)
        for make in (_payments, _regression, _logs, _queries, _mutations, _api)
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


def _regression(rng, index):
    threshold = rng.randrange(1500, 10000)
    names = rng.sample([f"r{i}" for i in range(100, 1000)], rng.randrange(8, 13))
    split = rng.randrange(3, len(names) - 2)
    fees = [rng.randrange(100, 800) for _ in names]
    gaps = {rng.randrange(1, split - 1), rng.randrange(split + 1, len(names) - 1)}
    review = index % 6 == 1
    if review:
        gaps.add(rng.choice((split - 1, split)))

    def probe(i, basket):
        if i in gaps:
            return None
        free = basket >= threshold if i < split else basket > threshold
        return basket if free else basket + fees[i]

    baskets = range(threshold - 1, threshold + 2)
    rows = [f"{name} " + ("SKIP" if i in gaps else " ".join(str(probe(i, b)) for b in baskets))
            for i, name in enumerate(names)]
    rng.shuffle(rows)
    trace = [probe(i, threshold) for i in range(len(names))]
    good = max(i for i, v in enumerate(trace) if v == threshold)
    bad = min(i for i, v in enumerate(trace) if v is not None and v != threshold)
    baseline = ("REVIEW" if bad != good + 1 else
                f"{names[good]} {names[bad]} {trace[bad] - threshold}")
    expected = [names[split - 1], names[split], str(fees[split])]
    return Case(
        "02", index,
        f"Delivery must be free at {threshold}p. The total for exactly this basket "
        "went from correct to overcharged once and stayed overcharged. Fees may vary. "
        "SKIP means a missing dependency prevented testing. Report the last good ID, "
        "first bad ID and overcharge in integer pence on that first bad revision, "
        "e.g. r005 r002 399. REVIEW if the transition cannot be pinned down. "
        f"Oldest to newest: {' '.join(names)}.",
        {"unordered_basket_probes": f"ID and totals in pence for {list(baskets)}\n" + "\n".join(rows),
         "threshold_history": "ID and total in pence at the exact threshold, oldest first\n"
         + "\n".join(f"{name} {v if v is not None else 'SKIP'}" for name, v in zip(names, trace))},
        "threshold_history", lambda answer: not review and _fields(answer) == expected,
        needs_review=review, baseline=baseline,
    )


_DIAGNOSTICS = {
    "capacity": ("disk quota exceeded", "worker exhausted its RAM allowance", "heap full"),
    "invalid": ("duplicate field addr", "trailing comma violates JSON grammar", "type mismatch"),
    "missing": ("manifest not found", "repository contains no such path", "key file was never supplied"),
    "timeout": ("deadline passed", "transfer stalled", "server silent past the 60s cutoff"),
}


def _logs(rng, index):
    build = rng.randrange(1000, 9999)
    jobs = rng.sample(("lint", "fetch", "locale", "bundle", "sign", "vendor", "schema"), 4)
    count = 1 + index % 3
    review = index % 6 == 5
    # The injected failure records carry private labels until we number the log.
    events = [(f"{build-1} {jobs[0]}@1 ERROR - disk full", None),
              (f"{build} preview@1 ERROR - screenshot missing", None)]
    needs, retries = [], []
    for i, job in enumerate(jobs):
        attempt = rng.choice((1, 2))
        if attempt == 2:
            events.append((f"{build} {job}@1 ERROR - network timed out", None))
        key = f"{job}@{attempt}"
        needs.append(key)
        if i < count:
            label = rng.choice(tuple(_DIAGNOSTICS))
            if not (i == 0 and review):
                events.append((f"{build} {key} ERROR - {rng.choice(_DIAGNOSTICS[label])}", label))
            retries.append((f"{build} {job}@{attempt+1} OK - retry passed", None))
        else:
            events.append((f"{build} {key} OK - ready", None))
    rng.shuffle(needs)
    events.append((f"{build} package@1 ERROR {','.join(needs)} inputs unavailable", None))
    events.extend(retries)
    events.append((f"{build} publish@1 ERROR package@1 archive missing", None))
    ticket = Ticket(str(build), tuple(row for row, _ in events))
    expected = sorted(f"{i}={label}" for i, (_, label) in enumerate(events, 1) if label)
    ruled = local_rules(ticket)
    baseline = "REVIEW" if ruled.get("review") else " ".join(
        f"{i}={label}" for i, label in ruled["causes"])
    return Case(
        "03", index,
        f"Diagnose publish@1 in build {build}. Rows: line build job@attempt status "
        "comma-separated inputs (or -) message. Recursively follow exact attempts "
        "through ERRORs, stopping at OK. Ignore unrelated failures and newer retries. "
        "REVIEW if any required attempt lacks a row. Report ALL upstream ERRORs with "
        "no failing inputs by line and category: capacity (resource exhausted), "
        "missing (absent input), invalid (syntax/type/schema), timeout (delay). "
        "Answer like 18=missing 19=timeout.",
        {"all_builds": lookup(ticket, "all"), "publish_dependencies": starting_view(ticket, "B")},
        "publish_dependencies", lambda answer: not review and sorted(_fields(answer)) == expected,
        needs_review=review, baseline=baseline,
    )


def _left_join(db):
    response = {}
    for order, sku in db.execute(
        "SELECT o.id, l.sku FROM orders o LEFT JOIN lines l ON l.order_id=o.id "
        "ORDER BY o.id, l.position"
    ):
        items = response.setdefault(order, [])
        if sku is not None:
            items.append(sku)
    return list(response.items())


def _queries(rng, index):
    # Single-letter SKUs make the complete ordered responses compact enough to audit.
    ids = sorted(rng.sample(range(11, 100), rng.randrange(4, 7)))
    fixture = [(i, rng.choices("ABCD", k=rng.randrange(1, 4))) for i in ids]
    fixture[0] = (ids[0], list(rng.choice(("DDA", "AAC", "BBC", "ABB", "CAA"))))
    if index % 3:
        fixture[-1] = (ids[-1], [])
    budget = 1 if index % 2 else 2
    plans = [
        ("per parent", queries.per_order),
        ("inner join", queries.inner_join),
        ("left join", _left_join),
        ("batch", queries.batched),
        ("batch then sort SKUs", lambda db: [(i, sorted(v)) for i, v in queries.batched(db)]),
        ("left join then deduplicate SKUs",
         lambda db: [(i, list(dict.fromkeys(v))) for i, v in _left_join(db)]),
    ]
    rng.shuffle(plans)

    def render(rows):
        return " ".join(f"{i}={''.join(items) or '-'}" for i, items in rows)

    expected, baseline, observations, methods = [], [], [], []
    with closing(sqlite3.connect(":memory:")) as db:
        queries.populate(db, 0)
        db.executemany("INSERT INTO orders VALUES (?)", [(i,) for i in ids])
        db.executemany("INSERT INTO lines VALUES (?,?,?)",
                       [(i, p, sku) for i, v in fixture for p, sku in reversed(list(enumerate(v)))])
        reference = queries.per_order(db)
        for label, (name, read) in zip("abcdef", plans):
            data, count = queries.measure(db, read)
            observations.append(f"{label} {count} {render(data)}")
            methods.append(f"{label} {count} {name}")
            if count <= budget and data == fixture:
                expected.append(f"{label}={count}")
            if count <= budget and data == reference:
                baseline.append(f"{label}={count}")
    return Case(
        "04", index,
        f"Which SQLite reads fit at most {budget} SELECT(s) AND preserve the complete "
        "ordered response on this fixture? Each letter is one SKU. Keep duplicates, "
        f"positions and empty orders (-). Required response: {render(fixture)}. "
        "List ALL eligible plan IDs with their SELECT counts, e.g. a=1 d=2.",
        {"read_strategies": "Plan SELECTs strategy (ordered unless stated)\n" + "\n".join(methods),
         "statement_counts_and_rows": "Plan SELECTs response\n" + "\n".join(observations)},
        "statement_counts_and_rows", lambda answer: sorted(_fields(answer)) == expected,
        baseline=" ".join(baseline),
    )


def _mutations(rng, index):
    threshold = rng.randrange(2500, 9500)
    fee = rng.randrange(180, 700)
    d = rng.randrange(15, 320)
    t = threshold
    menu = [(t, 0), (t - 1, 0), (t + d, 2 * d), (t + d + 1, d),
            (t - d, 0), (t + 3 * d, d), (t + d, d) if index % 2 else (t + d + 2, d),
            (t + d - 1, d) if index % 3 else (t + d, d + 2)]
    rng.shuffle(menu)
    inputs = dict(zip("abcdefgh", menu))
    mutants = (
        lambda b, d: 0 if b - d > t else fee,
        lambda b, d: 0 if b >= t else fee,
        lambda b, d: 0 if b - 2 * d >= t else fee,
        lambda b, d: 0 if b - d >= t - 1 else fee,
    )
    rows, runs, cases_by_answer = [], [], {}
    for key, (b, discount) in inputs.items():
        rows.append(f"{key} {b} {discount}")
        runs.append(rows[-1] + " " + " ".join(str(rule(b, discount)) for rule in mutants))
        postage = 0 if b - discount >= threshold else fee
        cases_by_answer[f"{key}={postage}"] = mutation.Case(b, discount, postage)

    # Strict requires equality and ignoring discounts requires a crossing.
    # Without discounted equality, double deduction needs another free case.
    # Without a crossing to t-1, the early boundary needs another paid case.
    minimum = 2 + (index % 2 == 0) + (index % 3 == 0)

    def check(answer):
        parts = _fields(answer)
        if len(parts) != minimum or not all(p in cases_by_answer for p in parts):
            return False
        chosen = [cases_by_answer[p] for p in parts]
        return all(mutation.failures(rule, chosen) for rule in mutants)

    # Independently enumerate suites by size, comparing actual mutant outputs
    # to the ticket's rule. Multiple equally small solutions are acceptable.
    def covers(ids):
        return all(any(rule(b, d) != (fee if b < t + d else 0)
                       for b, d in map(inputs.get, ids)) for rule in mutants)

    best = next(ids for size in range(1, len(menu) + 1)
                for ids in combinations(inputs, size) if covers(ids))
    baseline = " ".join(f"{k}={fee if inputs[k][0] < t + inputs[k][1] else 0}" for k in best)
    return Case(
        "05", index,
        f"Postage is 0 when basket B minus discount D is >= {t}, else {fee} (integer pence). "
        f"Four mutants give free delivery when M1: B-D>{t}, M2: B>={t}, M3: B-2*D>={t}, "
        f"M4: B-D>={t-1}. Pick a SMALLEST set of offered inputs such that each mutant "
        "disagrees with the correct rule on at least one selected input. Return each chosen "
        "ID and its CORRECT postage like x=0 y=399.",
        {"offered_baskets": "ID B D\n" + "\n".join(rows),
         "mutant_outputs": "ID B D M1 M2 M3 M4 (postage in pence)\n" + "\n".join(runs)},
        "mutant_outputs", check, baseline=baseline,
    )


def _api(rng, index):
    low, mid, high = sorted(rng.sample(range(1, 17), 3))
    shapes = [("pos", low, high), ("pos", mid, mid),
              ("named", high, low), ("mixed", mid, high)]
    rng.shuffle(shapes)
    retired, decimal_zone = rng.sample((low, mid, high), 2)

    def regional(weight, zone):
        if zone == retired:
            raise ValueError("zone retired")
        price = api.quote(weight, zone)
        return float(price) if zone == decimal_zone else price

    proposals = [api.reordered, regional, api.required if index % 2 else api.additive]
    rng.shuffle(proposals)
    rules = {api.reordered: "same formula, positional order changed",
             api.additive: "same formula, tracking adds 100",
             api.required: "same formula, tracking adds 100",
             regional: f"zone {retired} raises ValueError, zone {decimal_zone} returns float, else same"}
    specs = [f"{k} {inspect.signature(fn)} {rules[fn]}" for k, fn in zip("abc", proposals)]
    expected, baseline, calls, results = [], [], [], []
    statuses = {"REJECTED": "bind", "RAISED": "raise", "CHANGED": "change"}
    for number, (shape, w, z) in enumerate(shapes, 1):
        args, kwargs = {"pos": ((w, z), {}), "mixed": ((w,), {"zone": z}),
                        "named": ((), {"weight": w, "zone": z})}[shape]
        arguments = [str(x) for x in args] + [f"{k}={v}" for k, v in kwargs.items()]
        calls.append(f"{number} quote({', '.join(arguments)})")
        caller = api.Caller(str(number), args, kwargs)
        outputs = [str(number), str(api.quote(*args, **kwargs))]
        for label, fn in zip("abc", proposals):
            # The independent key follows the injected contract changes.
            key = f"{label}{number}="
            if fn is api.required or (fn is api.reordered and shape == "mixed"):
                expected.append(key + "bind")
            elif fn is api.reordered and shape == "pos" and w != z:
                expected.append(key + "change")
            elif fn is regional and z in (retired, decimal_zone):
                expected.append(key + ("raise" if z == retired else "change"))
            status, _ = api.replay(fn, caller)
            if status in statuses:
                baseline.append(key + statuses[status])
            try:
                outputs.append(repr(fn(*args, **kwargs)))
            except (TypeError, ValueError) as error:
                outputs.append(type(error).__name__)
        results.append(" ".join(outputs))
    return Case(
        "06", index,
        "Old quote(weight, zone) returns 40*weight + 75*zone as int pence. For proposals "
        "a,b,c report ALL breaking proposal/caller pairs. Use bind for rejected arguments "
        "(all TypeErrors here), raise for runtime exceptions, change for different value OR "
        "type. Omit compatible pairs. Answer like a1=bind c2=change. Existing calls:\n"
        + "\n".join(calls),
        {"signatures_and_rules": "\n".join(specs),
         "caller_replays": "Caller old a b c (Python values or exceptions)\n" + "\n".join(results)},
        "caller_replays", lambda answer: sorted(_fields(answer)) == sorted(expected),
        baseline=" ".join(baseline),
    )
