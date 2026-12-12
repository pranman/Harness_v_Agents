"""Inject labelled failures before interleaving terminal records.

This module constructs the answer key from the injection sites. No graph
traversal, context selection or message classifier contributes to that key.
"""

import json
import random

from .exercise import Case
from .views import Ticket


GROUPS = ("short", "busy", "double", "truncated")
MESSAGES = {
    "capacity": ("no space left on device", "worker exceeded its memory limit",
                 "artifact quota exhausted", "allocator could not reserve another 64 MiB"),
    "timeout": ("connection timed out waiting for headers", "transfer stalled for 90s",
                "dependency fetch exceeded deadline", "no bytes received in 120 seconds"),
    "invalid": ("syntax error near closing brace", "expected integer but got string",
                "invalid schema for item", "field declared twice in input model"),
    "missing": ("input bundle not found", "required file does not exist",
                "no such directory in checkout", "manifest absent from source tree"),
}
SYMPTOMS = ("archive unavailable", "no output to copy", "skipping upload after upstream error",
            "cannot find generated files", "deployment blocked", "bundle failed validation")
JOBS = ("compile", "index", "types", "render", "bundle", "assemble", "export",
        "icons", "docs", "lint", "css", "client", "verify", "test", "fetch")


def vocabulary(raw):
    """Allow independent fictional wordings with fixed classes and bounded length."""
    data = json.loads(raw)
    if not isinstance(data, dict) or data.keys() != MESSAGES.keys():
        raise ValueError("Invalid labels")
    phrases = set()
    for values in data.values():
        if not isinstance(values, list) or not 6 <= len(values) <= 10:
            raise ValueError("Supply 6–10 messages per label")
        for value in values:
            if (not isinstance(value, str) or not 3 <= len(value) <= 70
                    or not value.isascii() or not value.isprintable() or value in phrases):
                raise ValueError("Invalid or repeated message")
            phrases.add(value)
    return {label: data[label] for label in MESSAGES}


def inject(rng, group, build, neighbours, messages):
    names = iter(rng.sample(JOBS, len(JOBS)))
    stream, labels, heads = [], {}, []
    # A recovered job is used by several consumers.
    recovered = next(names)
    stream.extend([f"{recovered}@1 ERROR - {rng.choice(messages['timeout'])}",
                   f"{recovered}@2 OK - completed on retry"])
    for _ in range(2 if group == "double" else 1):
        job = next(names)
        attempt = f"{job}@1"
        if group != "truncated":
            label = rng.choice(tuple(messages))
            labels[attempt] = label
            stream.append(f"{attempt} ERROR {recovered}@2 {rng.choice(messages[label])}")
        # Every branch passes through at least two more consumers.
        head = attempt
        for _ in range(rng.randint(2, 4)):
            prev, head = head, next(names) + "@1"
            inputs = [prev]
            if rng.choice([True, False]):
                inputs.append(recovered + "@2")
                rng.shuffle(inputs)
            stream.append(f"{head} ERROR {','.join(inputs)} {rng.choice(SYMPTOMS)}")
        heads.append(head)
        # Consumption was pinned to attempt 1 even if a retry later succeeded.
        stream.append(f"{job}@2 OK - completed on retry")
    rng.shuffle(heads)
    stream.append(f"publish@1 ERROR {','.join(heads)} {rng.choice(SYMPTOMS)}")
    record = [f"{build} {line}" for line in stream]
    count = rng.randint(3, 8) if group == "short" else rng.randint(36, 72)
    for i in range(count):
        name = f"{rng.choice(JOBS)}-{rng.randrange(100, 999)}-{i}@1"
        if i % 3:
            row = f"{name} ERROR - {rng.choice(rng.choice(tuple(messages.values())))}"
        else:
            row = f"{name} OK - finished"
        record.insert(rng.randrange(len(record)), f"{build} {row}")
    # Interleave other builds with the same job names, preserving local order.
    for other in neighbours:
        start = 0
        for job in (*rng.sample(JOBS, 8), "publish"):
            start = rng.randint(start, len(record))
            record.insert(start, f"{other} {job}@1 ERROR - {rng.choice(SYMPTOMS)}")
            start += 1
    key = []
    for n, line in enumerate(record, 1):
        source, attempt, _ = line.split(maxsplit=2)
        if source == build and attempt in labels:
            key.append((n, labels[attempt]))
    return Case(group, Ticket(str(build), tuple(record)), tuple(key) or None)


def sample(seed, messages=MESSAGES):
    """Shuffle 12 builds per group with six A-first and six B-first in each."""
    rng = random.Random(seed)
    cases = []
    ids = iter(map(str, rng.sample(range(1000, 10000), 144)))
    for group in GROUPS:
        for i in range(12):
            case = inject(rng, group, next(ids), (next(ids), next(ids)), messages)
            cases.append(("AB" if i < 6 else "BA", case))
    rng.shuffle(cases)
    return cases
