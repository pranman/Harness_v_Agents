"""Illustrative GBP projections under an explicit equal-quality assumption."""

from dataclasses import dataclass, replace
from fractions import Fraction


@dataclass(frozen=True)
class Costs:
    setup: float
    execution: float
    review: float  # minutes per ticket
    repair: float
    maintenance: float  # monthly, prorated by expected ticket frequency

    def curve(self, tickets, monthly, hourly):
        if not 1 <= tickets <= 10000 or not 1 <= monthly <= 10000:
            raise ValueError("Ticket counts must be between 1 and 10000")
        inputs = (self.setup, self.execution, self.review, self.repair, self.maintenance, hourly)
        if not all(0 <= x <= 10**9 for x in inputs):
            raise ValueError("Use non-negative finite assumptions up to one billion")
        investment, execution, minutes, repair, maintenance, rate = map(
            lambda value: Fraction(str(value)), inputs)
        running = execution + minutes * rate / 60 + repair + maintenance / monthly
        return [investment + running * n for n in range(tickets + 1)]


DEFAULTS = {
    "A": Costs(0, 4, 16, 2, 0),
    "B": Costs(90, 3, 9, 1, 5),
    "C": Costs(240, 0.2, 3, 0.8, 10),
    "D": Costs(320, 0.2, 2, 0.8, 10),
}


def crossover(candidate, alternative):
    """Include setup at N=0. Separate first catch-up from lasting savings."""
    ahead = [a <= b for a, b in zip(candidate, alternative, strict=True)]
    first = next((i for i, enough in enumerate(ahead) if enough), None)
    last_loss = max((i for i, enough in enumerate(ahead) if not enough), default=-1)
    return dict(first=first, sustained_from=last_loss + 1 if ahead[-1] else None)


def per_success(total, successes):
    return total / successes if total is not None and successes else None


def forecast(tickets=24, monthly=10, hourly=60, overrides=()):
    costs = DEFAULTS.copy()
    for field, setting in overrides:
        arm, _, value = setting.partition("=")
        if arm not in costs or field not in Costs.__dataclass_fields__:
            raise ValueError("Use a setting such as --review C=3")
        costs[arm] = replace(costs[arm], **{field: float(value)})
    curves = {arm: cost.curve(tickets, monthly, hourly) for arm, cost in costs.items()}
    return dict(kind="projection", currency="GBP", quality="equal quality assumed",
                tickets=tickets, tickets_per_month=monthly, hourly=hourly,
                assumptions={arm: vars(cost) for arm, cost in costs.items()},
                total={arm: round(float(curve[-1]), 2) for arm, curve in curves.items()},
                catches_up={arm: {other: crossover(curve, curves[other])
                                  for other in curves if other != arm}
                            for arm, curve in curves.items()})
