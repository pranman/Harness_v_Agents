"""Chapter 01 fixtures, experimental unit and predeclared decision rules."""

from dataclasses import asdict, dataclass
from hashlib import sha256
import json


def fingerprint(data):
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(encoded.encode()).hexdigest()


@dataclass(frozen=True)
class Ticket:
    family: str
    sources: tuple[str, ...]
    copies: int = 1

    def workspace(self):
        # Never a path. Each virtual file is a fresh value in a disposable mapping.
        return {f"service_{n:04d}.py": self.sources[n % len(self.sources)]
                for n in range(len(self.sources) * self.copies)}

    def describe(self):
        files = self.workspace()
        return dict(id=self.family, files=len(files),
                    calls=sum(s.count(".charge(") + s.count(".create_charge(")
                              for s in files.values()))


DEVELOPMENT = (
    Ticket("checkout", ('import payments\npayments.charge(customer, 1299, "GBP")\n',)),
    Ticket("counter", ('import payments as card\ncard.charge(customer, 5, "GBP")\n'
                       'battery.charge(5)\n',)),
)

# A scale control followed by independent arrivals. Repeated files intentionally
# introduce no new opportunities for reuse and receive no extra statistical weight.
PUBLIC = (
    Ticket("batch", tuple(f'import payments\npayments.charge(customer, {n}, "GBP")\n'
                          'payments.charge(customer, 910, "GBP")\n'
                          for n in range(10, 110, 10)), copies=100),
    Ticket("harbour", ('import payments\npayments.charge(lookup(), 1, "GBP")\n',)),
    Ticket("market", ('import payments as till\ntill.charge(customer, 500, "GBP")\n'
                      'till.charge(lookup(), 8, "GBP")\n',)),
    Ticket("station", ('import payments\npayments.charge(customer, total, "GBP")\n'
                       'payments.charge(customer, 701, "GBP")\n',)),
    Ticket("renewal", ('from decimal import Decimal\nimport payments\n'
                       'payments.create_charge(customer_id=customer, amount=Decimal("7.50"), '
                       'currency="GBP")\npayments.charge(customer, 0, "GBP")\n',)),
    Ticket("donation", ('import payments as pay\npay.charge(customer, 305, "EUR")\n',)),
    Ticket("parcel", ('import payments\nbattery.charge(5)\n'
                      'payments.charge(customer, 999999999, "GBP")\n',
                      'import payments as ship\nship.charge(lookup(), 600, "GBP")\n')),
    Ticket("studio", ('import payments\ngateway.charge(customer, 2500, "GBP")\n',)),
    Ticket("kiosk", ('import payments as sdk\n# The late branch\n'
                     'sdk.charge(customer, 40, "GBP")\n'
                     'sdk.charge(customer, 50, "GBP")\nbattery.charge(5)\n',)),
)


def protocol(tickets=PUBLIC):
    families = [ticket.family for ticket in DEVELOPMENT + tickets]
    if len(families) != len(set(families)) or not tickets:
        raise ValueError("Each service family must belong to exactly one split")
    if {src for t in DEVELOPMENT for src in t.sources}.intersection(
            src for t in tickets for src in t.sources):
        raise ValueError("Development source leaked into evaluation")
    return {
        "version": 1, "development": [asdict(t) for t in DEVELOPMENT],
        "workload": [dict(**t.describe(), sha256=fingerprint(t.workspace())) for t in tickets],
        "repeats": 2, "attempts_per_decision": 2,
        "selection": "First valid program passing visible development checks",
        "carry": {"A": "optional saved program", "B": "none",
                  "C": "frozen development program", "D": "conventional script"},
        "human_help": "none", "grading": "after all tickets and repeats",
        "quality": {"minimum_automatic": 0.8, "maximum_unsafe": 0},
        "practical_difference": {"automatic_points": 10, "cost_pct": 10, "elapsed_pct": 10},
        "eligibility": "No superiority claims on public cases or scripted runs",
    }
