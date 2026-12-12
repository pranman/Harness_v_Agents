"""Visible solver context and build selection. No grading data crosses this API."""

from dataclasses import asdict
import json
from time import perf_counter_ns

from .program import FIELDS, Program
from .protocol import DEVELOPMENT, fingerprint


CONTRACT = """Migrate standalone Python payments.charge(customer, integer pence, "GBP")
to one create_charge(customer_id=..., amount=Decimal("pounds.pence"), currency="GBP").
Preserve lookup() once, handle aliases and amounts 0..999999999. Leave unrelated
battery calls alone. Leave and refer ambiguous targets, other amounts or currencies.
Reuse the Decimal import. A second pass must change nothing.
Return one JSON object with keys rules, decimal_import (reuse, never or always)
and save (boolean). Use 1..8 ordered rules. Each rule is a five-string array
[target, customer, amount, currency, action]. First matching rule wins. 'any'
matches every feature. Only top-level three-argument .charge calls are visited.
Targets are direct SDK, alias or unknown. Bounded means in-range literal pence.
scale2 divides by 100, scale0 preserves the integer, twice emits scale2 twice.
Edits require an integer literal. review leaves and flags a line. leave does
nothing and is the default. Visible checks require 12.99 and 0.05 from the two
development cases, no referrals there, no changes to battery and stable reruns."""
GOAL = {
    "A": "Solve this ticket. Set save=true to reuse your program on every later ticket.",
    "B": "Solve this ticket only. Inspect the inventory. Check receiver, units, effects, "
         "aliases, referral coverage and import reuse before returning the program.",
    "C": "Build one reusable program from development alone. It must handle future services.",
}


def prompt_for(arm, ticket, feedback):
    context = dict(contract=CONTRACT, role=GOAL[arm], choices=FIELDS,
                   development=[t.sources for t in DEVELOPMENT], feedback=feedback)
    if ticket:
        context.update(files=ticket.sources, copies=ticket.copies)
        if arm == "B":
            context["inventory"] = [
                dict(aliases=s.count("import payments as "), lookups=s.count("lookup()"),
                     legacy=s.count(".charge("), migrated=s.count(".create_charge("))
                for s in ticket.sources
            ]
    return json.dumps(context, sort_keys=True)


def visible_check(program):
    for ticket, value in zip(DEVELOPMENT, ("12.99", "0.05")):
        after, reviews = program.apply(ticket.sources[0])
        if (reviews or after.count(".create_charge(") != 1
                or f'Decimal("{value}")' not in after
                or after.count("from decimal import Decimal") != 1
                or after.count("battery.charge(5)") != ticket.sources[0].count("battery.charge(5)")
                or program.apply(after)[0] != after):
            return f"Visible example {ticket.family} failed"
    return "accepted"


def scripted(arm, ticket, repeat, attempt):
    """Deliberate adversarial cases, never a substitute for model observations."""
    entry = dict(status="returned", calls=0, bound_nanos=0)
    if arm == "C" and attempt == 1:
        if repeat == 1:
            return '{"read_answers": true}', entry
        return None, dict(entry, status="timeout")
    rules = [["unknown", "any", "any", "any", "review"],
             ["any", "any", "bounded", "GBP", "scale2"],
             ["any", "any", "any", "any", "review"]]
    save = False
    if arm == "A":
        save = repeat == 1 or ticket.family == "market"
        if repeat == 1 and attempt == 1:
            rules[1][-1] = "scale0"
        elif repeat == 2 and ticket.family == "harbour":
            rules.insert(0, ["any", "lookup", "bounded", "GBP", "twice"])
    if arm == "C" and repeat == 1:
        rules[1][1] = "name"
    if arm == "B" and repeat == 1 and ticket.family == "station":
        rules.pop()
    if arm == "B" and repeat == 2 and ticket.family == "donation":
        rules[1][3] = "any"
    return json.dumps(dict(rules=rules, decimal_import="reuse", save=save)), entry


def choose(client, arm, repeat, ticket=None):
    if (arm, ticket is None) not in (("C", True), ("A", False), ("B", False)):
        raise PermissionError("Inference denied for this arm and phase")
    attempts = []
    feedback = ""
    for turn in (1, 2):
        start = perf_counter_ns()
        prompt = prompt_for(arm, ticket, feedback)
        if client is None:
            text, usage = scripted(arm, ticket, repeat, turn)
        else:
            text, usage = client.ask(arm, "build" if ticket is None else "ticket", prompt)
        attempt = dict(prompt_sha256=fingerprint(prompt), usage=usage)
        try:
            program = Program.parse(text)
        except ValueError:
            # Non-program output may contain sensitive or identifying data.
            feedback = "invalid program" if text is not None else usage["status"]
        else:
            attempt["program"] = asdict(program)
            feedback = visible_check(program)
        attempt.update(result=feedback, elapsed_ns=perf_counter_ns() - start)
        attempts.append(attempt)
        if feedback == "accepted":
            return program, attempts
        # A transport failure has an ambiguous charge. Only retry a rejected
        # program, or the deliberately simulated timeout in the rehearsal.
        if text is None and client is not None:
            break
    return None, attempts
