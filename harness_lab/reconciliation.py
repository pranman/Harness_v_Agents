"""Chapter 10. Match fictional one-payment orders to a settlement export."""

import argparse
from collections import defaultdict


ORDERS = (("A17", 1200), ("B28", 500), ("C39", 500))
EXPORTS = {
    "duplicate": (ORDERS[0], ORDERS[1], ORDERS[1]),
    "shifted": (("A17", 1100), ("B28", 600), ORDERS[2]),
    "corrected": tuple(reversed(ORDERS)),
}


def group(rows):
    grouped = defaultdict(list)
    for order, pence in rows:
        if not isinstance(order, str) or not order.strip() or type(pence) is not int or pence < 0:
            raise ValueError("Expected an order ID and non-negative integer pence")
        grouped[order].append(pence)
    return grouped


def reconcile(orders, export):
    """Return every mismatch with all observed amounts. Never resolve duplicates by position."""
    expected, observed = group(orders), group(export)
    issues = []
    for order in sorted(expected.keys() | observed.keys()):
        left, right = expected[order], observed[order]
        reasons = []
        if not left:
            reasons.append("unexpected settlement")
        if not right:
            reasons.append("missing settlement")
        if len(left) > 1 or len(right) > 1:
            reasons.append("repeated ID needs review")
        if left and right and sorted(left) != sorted(right):
            reasons.append("different amounts or counts")
        if reasons:
            issues.append((order, ", ".join(reasons), left, right))
    return issues


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=EXPORTS, default="duplicate")
    export = EXPORTS[parser.parse_args(argv).case]
    for name, rows in (("Orders", ORDERS), ("Settlement", export)):
        print(f"{name} | {len(rows)} rows | {sum(v for _, v in rows)} pence | {rows}")
    issues = reconcile(ORDERS, export)
    for order, reason, left, right in issues:
        print(f"REVIEW {order} | {reason} | ordered {left} | settled {right}")
    print("Hold the export for review." if issues else "PASS | Every ID and amount agrees once.")


if __name__ == "__main__":
    main()
