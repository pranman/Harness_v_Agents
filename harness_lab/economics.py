"""Chapter 13. Inspect quality before comparing a reusable tool with a baseline."""

import argparse

from .study.forecast import DEFAULTS, Costs, crossover, per_success


def compare(candidate, baseline, *, tickets, monthly, hourly, automatic=None,
            unsafe=0, baseline_automatic=None):
    """Treat the counts as explicit scenario assumptions over one paired workload."""
    if automatic is None:
        automatic = tickets - unsafe
    if baseline_automatic is None:
        baseline_automatic = tickets
    if (not 0 <= unsafe <= tickets or not 0 <= automatic <= tickets - unsafe
            or not 0 <= baseline_automatic <= tickets):
        raise ValueError("Each assigned ticket must have exactly one outcome")
    tool = candidate.curve(tickets, monthly, hourly)
    reference = baseline.curve(tickets, monthly, hourly)
    block = None
    if unsafe:
        block = "An unsafe edit blocks a cost recommendation."
    elif min(automatic, baseline_automatic) * 5 < tickets * 4:
        block = "At least one approach falls below 80% automatic coverage."
    elif automatic != baseline_automatic:
        block = "Coverage differs. Compare equally successful workloads first."
    return dict(automatic=automatic, reference_automatic=baseline_automatic,
                totals=(tool[-1], reference[-1]),
                per_completion=(per_success(tool[-1], automatic),
                                per_success(reference[-1], baseline_automatic)),
                block=block, crossing=None if block else crossover(tool, reference))


def _money(value):
    return "undefined" if value is None else f"GBP {float(value):,.2f}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--against", choices=("A", "B", "D"), default="A")
    parser.add_argument("--tickets", type=int, default=24)
    parser.add_argument("--monthly", type=int, default=10, help="Independent arrivals per month")
    parser.add_argument("--hourly", type=float, default=60, help="Labour in GBP per hour")
    parser.add_argument("--automatic", type=int, help="Safe automatic completions for C")
    parser.add_argument("--unsafe", type=int, default=0, help="Unsafe tickets for C")
    parser.add_argument("--baseline-automatic", type=int, help="Completions for the safe baseline")
    for field in Costs.__dataclass_fields__:
        parser.add_argument("--" + field, type=float, default=getattr(DEFAULTS["C"], field),
                            help={"review": "Review minutes per ticket",
                                  "maintenance": "GBP per month",
                                  "setup": "Upfront GBP"}.get(field, "GBP per assigned ticket"))
    args = parser.parse_args(argv)
    candidate = Costs(**{name: getattr(args, name) for name in Costs.__dataclass_fields__})
    baseline = DEFAULTS[args.against]
    try:
        result = compare(candidate, baseline, tickets=args.tickets, monthly=args.monthly,
                         hourly=args.hourly, automatic=args.automatic, unsafe=args.unsafe,
                         baseline_automatic=args.baseline_automatic)
    except ValueError as error:
        parser.error(str(error))

    print(f"Projection only | {args.tickets} tickets | {args.monthly} per month | "
          f"{_money(args.hourly)}/hour")
    print(f"Quality | C {result['automatic']}/{args.tickets} automatic, {args.unsafe} unsafe | "
          f"{args.against} {result['reference_automatic']}/{args.tickets} automatic, 0 unsafe")
    if result["block"]:
        print(result["block"])
    for i, (arm, cost) in enumerate((("C", candidate), (args.against, baseline))):
        print(f"\n{arm} | setup {_money(cost.setup)}")
        print(f"  Per ticket | execution {_money(cost.execution)}, "
              f"review {_money(cost.review * args.hourly / 60)} ({cost.review:g} min), "
              f"repair {_money(cost.repair)}, maintenance {_money(cost.maintenance / args.monthly)}")
        print(f"  Total {_money(result['totals'][i])} | per safe automatic completion "
              f"{_money(result['per_completion'][i])}")
    if not result["block"]:
        crossing = result["crossing"]
        first, sustained = crossing["first"], crossing["sustained_from"]
        if first is None:
            print(f"\nNo catch-up within {args.tickets} tickets.")
        else:
            point = "at setup" if first == 0 else f"at ticket {first}"
            print(f"\nC first costs no more than {args.against} {point}.")
            if sustained is None:
                print("That advantage does not last through this workload.")
            else:
                print(f"C stays at or below the alternative through ticket {args.tickets}.")


if __name__ == "__main__":
    main()
