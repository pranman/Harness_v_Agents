"""Use the already sealed OpenAI client and prices with a new, separate allowance."""

from harness_lab.matrix.meter import MODELS, RATES, ROOT
from harness_lab.study.provider import budget_nanos
from public_lab.billing import SETTINGS, TIMEOUT, charges, client, reserve


PRIOR = 10_244_499_650
LIMIT = 45_000_000_000
PRIVATE = ROOT / ".study-local" / "blind-trial"
PUBLIC = ROOT / "results" / "blind-click.json"


def confirm_budget(allow, amount):
    if (allow is not True or not amount or budget_nanos(amount) != LIMIT
            or PRIOR + LIMIT > 100_000_000_000):
        raise ValueError("Requires explicit --allow-paid --budget-usd 45")


def audit(phase, prior=0):
    """Include concurrent reservations at full value until a metered settlement."""
    pending, bills = {}, {}
    bound = prior
    for event in phase["journal"]:
        model, number = event["model"], event["number"]
        if "reserve" in event:
            if number != len(bills) + len(pending) + 1 or event["reserve"] != reserve(model):
                raise ValueError("Invalid reservation")
            pending[number] = model
            bound += reserve(model)
            if bound > LIMIT:
                raise ValueError("Peak exposure exceeded the registered limit")
        else:
            if pending.pop(number, None) != model:
                raise ValueError("Invalid settlement")
            bills[number] = event
            bound += event["bound_nanos"] - reserve(model)
    by_start = [e["bill"] for e in phase["events"]]
    if (pending or [bills[n] for n in sorted(bills)] != by_start
            or bound != prior + charges(by_start)["bound_nanos"] or bound != phase["bound_nanos"]):
        raise ValueError("Journal mismatch")
    return bound
