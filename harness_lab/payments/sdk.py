"""A fake SDK. Both versions write the same kind of receipt."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Charge:
    customer: str
    amount: Decimal
    currency: str


class Payments:
    def __init__(self):
        self.calls: list[Charge] = []

    def charge(self, customer: str, pence: int, currency: str) -> None:
        """v1. Place the decimal point without rounding through a float."""
        if type(pence) is not int or pence < 0:
            raise ValueError("expected non-negative integer pence")
        pounds, remainder = divmod(pence, 100)
        self.calls.append(Charge(customer, Decimal(f"{pounds}.{remainder:02}"), currency))

    def create_charge(self, *, customer_id: str, amount: Decimal, currency: str) -> None:
        """v2. Catch accidental floats even if the value happens to be exact."""
        if not isinstance(amount, Decimal) or not amount.is_finite() or amount < 0:
            raise ValueError("expected a non-negative finite Decimal")
        self.calls.append(Charge(customer_id, amount, currency))

    def reset(self) -> None:
        self.calls.clear()
