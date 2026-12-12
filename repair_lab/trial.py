"""Pair two repair policies on one physical stream. No scoring calls in collection."""

from dataclasses import asdict
from itertools import permutations
import json
import random
from time import perf_counter_ns

from harness_lab.matrix.meter import MODELS, RATES, ROOT, SETTINGS, bound
from harness_lab.matrix.trial import digest

from . import compat

N = 12
TURNS = 3
ARMS = ("optional", "automatic")
LIMIT = 15_000_000_000
PRIOR = 3_438_721_825
PRIVATE = ROOT / ".study-local" / "repair"
PUBLIC = ROOT / "results" / "repair.json"


def schedule(seed):
    """Two blocks of all six model orders. Reverse branch order in the second."""
    sample = compat.tickets(seed, N)
    if (len({t.task for t in sample}) != N or compat.PRACTICE.task in {t.task for t in sample}
            or {t.index for t in sample} != set(range(N))):
        raise ValueError("Duplicate assignment or practice overlap")
    rng = random.Random(seed)
    rng.shuffle(sample)
    orders = list(permutations(MODELS))
    rng.shuffle(orders)
    return [(ticket, model, ARMS if (i // 6 + i % 6 + k) % 2 == 0 else ARMS[::-1])
            for i, ticket in enumerate(sample) for k, model in enumerate(orders[i % 6])]


def registration(seed, scoring_seed):
    jobs = schedule(seed)
    sample = [ticket for ticket, _, _ in jobs[::len(MODELS)]]
    sources = [ROOT / "repair_lab" / "PROTOCOL.md"]
    for package in ("repair_lab", "harness_lab"):
        sources.extend((ROOT / package).rglob("*.py"))
    code = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in sources}
    return dict(protocol=1, seed=seed, n=N, turns=TURNS, models=MODELS, settings=SETTINGS,
                rates_nanos=RATES, cap_nanos=LIMIT, source_sha256=digest(code),
                sample_sha256=digest([(asdict(t), t.task, m, order) for t, m, order in jobs]),
                scoring_sha256=compat.scoring_digest(sample, scoring_seed))


def prompt(ticket, history):
    request = (
        "\nReturn only one compact JSON object: the four adapter fields above, plus "
        'a fifth boolean field "probe". No markdown. The five examples are always checked. '
        'Choose true to run eight additional local compatibility and feature checks on this '
        'proposal, false to submit it if the five examples pass. Requesting checks costs no '
        'model turn. A failing check gives one counterexample and a chance to replace the '
        'whole adapter if turns remain. Aim to pass all calls in the contract.'
    )
    for plan, feedback in history:
        request += f"\nPrevious adapter: {plan or 'invalid'}\nCheck: {feedback}"
    return ticket.task + request + f"\nProposal {len(history)+1} of {TURNS}."


def _unique(items):
    data = dict(items)
    if len(data) != len(items):
        raise ValueError("Duplicate field")
    return data


def proposal(ticket, text):
    """Retain only the validated expression language and a single decision bit."""
    if not text:
        return None, False
    try:
        obj = json.loads(text, object_pairs_hook=_unique)
        if not isinstance(obj, dict) or type(obj.get("probe")) is not bool:
            return None, False
        requested = obj.pop("probe")
        plan = json.dumps(obj, separators=(",", ":"))
    except (ValueError, RecursionError):
        return None, False
    return compat.assess(ticket, plan, probes=False).canonical or None, requested


def improves(current, new):
    """Keep prior successes. A tie or a trade-off favours the earlier submission."""
    if not new.valid:
        return False
    if not current.valid:
        return True
    return current.mask != new.mask and all(not old or now for old, now in
                                             zip(current.mask, new.mask, strict=True))


def branch(ticket, arm, ask):
    steps, history, seen = [], [], set()
    reason = "limit"
    for _ in range(TURNS):
        result = ask(prompt(ticket, history))
        if result is None:
            reason = "stopped"
            break
        plan = result["plan"]
        requested = result["requested"]
        available = plan is not None
        ran = available and (arm == "automatic" or requested)
        check = compat.assess(ticket, plan, probes=ran)
        steps.append(dict(call=result["bill"]["number"], available=available,
                          requested=requested, ran=ran, visible=check.visible, probes=check.probes,
                          informative=ran and check.feedback.startswith("probe ")))
        if result["bill"]["status"] != "returned":
            reason = "failed_call"
            break
        if check.passed:
            reason = "passed" if ran else "submitted"
            break
        if plan in seen:
            reason = "repeat"
            break
        seen.add(plan)
        history.append((plan, check.feedback))
    return dict(steps=steps, stop=reason)


def choose(ticket, branch_record, events):
    """One additional, blinded verification of each submitted plan. No feedback."""
    selected = None
    best = None
    checked = 0
    for step in branch_record["steps"]:
        plan = events[step["call"] - 1]["plan"]
        check = compat.assess(ticket, plan)
        checked += check.valid
        step["replace"] = check.valid and (best is None or improves(best, check))
        if step["replace"]:
            selected, best = step["call"], check
    branch_record.update(gated=selected, verification_suites=checked)


def collect(seed, request):
    """Use the same physical answer whenever two branches see the same history."""
    events, assignments = [], []
    for ticket, model, order in schedule(seed):
        cache = {}

        def ask(text):
            if text not in cache:
                event = request(ticket, model, text)
                cache[text] = event
                if event is not None:
                    events.append(event)
                    if event["bill"]["number"] != len(events):
                        raise ValueError("Unexpected physical request sequence")
            return cache[text]

        pair = dict(ticket=ticket.index, model=model)
        for arm in order:
            pair[arm] = branch(ticket, arm, ask)
        for arm in ARMS:
            choose(ticket, pair[arm], events)
        assignments.append(pair)
    return dict(events=events, assignments=assignments)


class Controller:
    """One serial ledger for all models. Stop new requests on unmetered failures."""

    def __init__(self, meter):
        self.meter = meter
        self.stop = None

    def __call__(self, ticket, model, text):
        if self.stop:
            return None
        start = perf_counter_ns()
        reply, entry = self.meter.ask(model, text)
        elapsed = perf_counter_ns() - start
        self.stop = self.meter.stop
        if not entry:
            if not self.stop:
                raise ValueError("Missing reservation")
            return None
        if "cost_nanos" not in entry or entry["status"] == "provider_error":
            self.stop = entry["status"]
        plan, requested = proposal(ticket, reply)
        return dict(prompt_sha256=digest(text), bill=entry, plan=plan, requested=requested,
                    elapsed_ns=elapsed)
