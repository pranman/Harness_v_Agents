"""Chapter 05. Test the tests against two deliberate, single-rule changes."""

import argparse
from typing import NamedTuple


def postage(basket, discount):
    return 0 if basket - discount >= 5000 else 399


def strict_boundary(basket, discount):
    return 0 if basket - discount > 5000 else 399


def ignore_discount(basket, discount):
    return 0 if basket >= 5000 else 399


class Case(NamedTuple):
    basket: int
    discount: int
    expected: int


# Expectations come from the ticket, independently of any of the functions.
ORIGINAL = (Case(2500, 0, 399), Case(6000, 100, 0))
BOUNDARY = Case(5000, 0, 0)
CROSSING = Case(5100, 200, 399)


def failures(rule, cases):
    differences = []
    for case in cases:
        actual = rule(case.basket, case.discount)
        if actual != case.expected:
            differences.append((case, actual))
    return differences


def report(label, cases):
    if failures(postage, cases):
        raise ValueError("check the expectation first, the reference also fails")
    print(f"\n{label} | {len(cases)} reference checks passed")
    for rule in (strict_boundary, ignore_discount):
        caught = failures(rule, cases)
        if caught:
            case, actual = caught[0]
            print(f"CAUGHT   {rule.__name__} | {case.basket} - {case.discount}p "
                  f"expected {case.expected}p postage, got {actual}p")
        else:
            print(f"SURVIVED {rule.__name__}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=int, nargs=3, metavar=("BASKET", "DISCOUNT", "POSTAGE"))
    args = parser.parse_args()
    print("Ticket | Free delivery from 5000p after discounts. Otherwise charge 399p.")
    report("Initial suite", ORIGINAL)
    if args.case:
        case = Case(*args.case)
        if not 0 <= case.discount <= case.basket:
            parser.error("choose a discount between zero and the basket value")
        try:
            report("Your extra case", ORIGINAL + (case,))
        except ValueError as error:
            parser.error(str(error))
    else:
        report("Add equality", ORIGINAL + (BOUNDARY,))
        report("Add a discount crossing the threshold", ORIGINAL + (BOUNDARY, CROSSING))


if __name__ == "__main__":
    main()
