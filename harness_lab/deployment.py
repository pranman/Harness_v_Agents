"""Chapter 11. Exercise an in-memory rollout and verify the actual rollback."""

import argparse
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Release:
    version: str
    shipping_per_item: bool
    healthy: bool = True

    def quote(self, prices):
        parcels = len(prices) if self.shipping_per_item else 1
        return sum(prices) + parcels * 300


@dataclass(frozen=True)
class Observation:
    release: Release
    totals: tuple[int, ...]

    @property
    def passed(self):
        return self.release.healthy and self.totals == tuple(expected for _, expected in PROBES)


# Each test has an independent expected amount, in pence. A single-item probe
# cannot distinguish per-item postage from a charge per order.
PROBES = (((800,), 1100), ((800, 800), 1900))
PREVIOUS = Release("v1", False)
CANDIDATE = Release("v2", True)


def observe(release):
    return Observation(release, tuple(release.quote(prices) for prices, _ in PROBES))


def rollout(candidate, *, restore_config=True, previous=PREVIOUS):
    active = previous
    history = [observe(active)]
    if not history[0].passed:
        return "HALT | baseline failed", history
    active = candidate
    history.append(observe(active))
    if history[-1].passed:
        return "PASS | candidate retained", history
    # Simulate reverting code but forgetting the independently stored setting.
    active = previous if restore_config else replace(active, version=previous.version)
    history.append(observe(active))
    if history[-1] != history[0] or not history[-1].passed:
        return "HALT | rollback incomplete", history
    return "RECOVERED | previous release and behaviour restored", history


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("bad", "good", "partial"), default="bad")
    case = parser.parse_args(argv).case
    candidate = replace(CANDIDATE, shipping_per_item=case != "good")
    result, history = rollout(candidate, restore_config=case != "partial")
    print("Simulation only | expected one item 1100p, two items 1900p")
    for stage, observation in zip(("baseline", "candidate", "rollback"), history):
        release = observation.release
        health = "green" if release.healthy else "red"
        rule = "item" if release.shipping_per_item else "order"
        verdict = "PASS" if observation.passed else "FAIL"
        print(f"{stage} {release.version} | health {health} | shipping per {rule} | "
              f"totals {observation.totals} pence | {verdict}")
    print(result)


if __name__ == "__main__":
    main()
