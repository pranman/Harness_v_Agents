"""Chapter 08. Check ordered output first, then time the complete operation."""

import argparse
from statistics import median
from timeit import Timer


def scan(lines, allowed):
    return [sku for sku in lines if sku in allowed]


def shortcut(lines, allowed):
    return sorted(set(lines).intersection(allowed))


def indexed(lines, allowed):
    # Include construction in the cost of every request.
    available = set(allowed)
    return [sku for sku in lines if sku in available]


def workloads():
    catalogue = list(range(1000))
    return (
        ("small", [3, 1, 3, 9], [1, 2, 3]),
        ("first hit", [0] * 200, catalogue),
        ("last hit", [999] * 200, catalogue),
        ("all missing", [-1] * 200, catalogue),
        ("mixed", [999, 0, 27, -1, 27] * 40, catalogue),
    )


def compare(lines, allowed, *, candidate=indexed, samples=7, calls=10):
    if candidate(lines, allowed) != scan(lines, allowed):
        raise ValueError("ordered results differ")
    timers = [Timer(lambda: scan(lines, allowed)), Timer(lambda: candidate(lines, allowed))]
    results = ([], [])
    for repeat in range(samples):
        # Alternate which runs first to reduce systematic ordering effects.
        for i in ((0, 1) if repeat % 2 == 0 else (1, 0)):
            seconds = timers[i].timeit(number=calls)
            results[i].append(1_000_000 * seconds / calls)
    return results


def summary(values):
    return f"{median(values):8.2f} [{min(values):.2f}, {max(values):.2f}]"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=7, help="paired samples, 3 to 31")
    args = parser.parse_args()
    if not 3 <= args.samples <= 31:
        parser.error("choose 3 to 31 samples")
    print("Ticket | Keep eligible shipment lines in request order, including repeats.")
    _, lines, allowed = workloads()[0]
    print(f"REJECT sorted intersection | expected {scan(lines, allowed)}, got {shortcut(lines, allowed)}")
    print(f"Local timings | {args.samples} samples of 10 calls per method, microseconds per call")
    print("Input        List median [min, max]        Set median [min, max]")
    for label, lines, allowed in workloads():
        baseline, proposed = compare(lines, allowed, samples=args.samples)
        print(f"{label:12} {summary(baseline):29} {summary(proposed)}")


if __name__ == "__main__":
    main()
