"""A fresh generator with fan-out, shared dependencies and overlapping retries."""

import json
import random

from harness_lab.triage.exercise import Case
from harness_lab.triage.views import Ticket
from harness_lab.triage.workload import MESSAGES, SYMPTOMS


GROUPS = ("short", "wide", "joined", "double", "missing")
JOBS = ("compile", "render", "release", "schema", "manifest", "archive", "assets", "lint",
        "bundle", "registry", "codegen", "install", "validate", "package", "compress")


def vocabulary(raw):
    data = json.loads(raw)
    if not isinstance(data, dict) or data.keys() != MESSAGES.keys():
        raise ValueError("Invalid labels")
    seen = {text.casefold() for group in MESSAGES.values() for text in group}
    for phrases in data.values():
        if not isinstance(phrases, list) or not 12 <= len(phrases) <= 16:
            raise ValueError("Supply 12–16 messages per class")
        for phrase in phrases:
            if (not isinstance(phrase, str) or not 3 <= len(phrase) <= 90 or phrase != phrase.strip()
                    or not phrase.isascii() or not phrase.isprintable() or phrase.casefold() in seen):
                raise ValueError("Invalid or repeated diagnostic")
            seen.add(phrase.casefold())
    return {label: data[label] for label in MESSAGES}


def generate(rng, messages, group, build):
    events, labels = [], {}
    serial = 0

    def job():
        nonlocal serial
        serial += 1
        return f"{rng.choice(JOBS)}-{serial}"

    def emit(attempt, status, needs, message):
        rng.shuffle(needs)
        refs = ",".join(needs) or "-"
        events.append(f"{build} {attempt} {status} {refs} {message}")
        return attempt

    def branch(head):
        for _ in range(rng.randint(1, 2 if group == "short" else 4)):
            needs = [head, rng.choice(ok)] if rng.random() < .7 else [head]
            head = emit(job() + "@1", "ERROR", needs, rng.choice(SYMPTOMS))
        return head

    ok = [emit(job() + "@1", "OK", [], "completed") for _ in range(rng.randint(2, 5))]
    heads = []
    for _ in range(2 if group == "double" else 1):
        name = job()
        # An older attempt failed differently. The consumer pins attempt 2.
        emit(name + "@1", "ERROR", [], rng.choice(messages["timeout"]))
        leaf = name + "@2"
        if group != "missing":
            category = rng.choice(tuple(messages))
            labels[leaf] = category
            emit(leaf, "ERROR", rng.sample(ok, rng.randint(0, 2)), rng.choice(messages[category]))
        heads.extend(branch(leaf) for _ in range(2 if group == "joined" else 1))
        emit(name + "@3", "OK", [], "retry completed")
    if group == "wide":
        heads.extend(emit(job() + "@1", "OK", [rng.choice(ok)], "passed") for _ in range(10))
    emit("publish@1", "ERROR", heads + [rng.choice(ok)], rng.choice(SYMPTOMS))

    # Other failed jobs include their own cascades, and other builds reuse the same IDs.
    for _ in range(rng.randint(2, 5) if group == "short" else rng.randint(15, 28)):
        name = job()
        pos = rng.randrange(len(events))
        text = rng.choice(rng.choice(tuple(messages.values())))
        events.insert(pos, f"{build} {name}@1 ERROR - {text}")
        events.insert(rng.randint(pos + 1, len(events)), f"{build} {job()}@1 ERROR {name}@1 {rng.choice(SYMPTOMS)}")
    target = events[:]
    for n in range(2):
        other = f"{build}-{n}"
        for event in rng.sample(target, 6):
            events.insert(rng.randrange(len(events)), other + " " + event.split(" ", 1)[1])
    # Score the injected sites independently of the tools' dependency traversal.
    key = []
    for number, event in enumerate(events, 1):
        actual, attempt, _ = event.split(maxsplit=2)
        if build == actual and attempt in labels:
            key.append((number, labels[attempt]))
    return Case(group, Ticket(build, tuple(events)), tuple(key) or None)


def sample(seed, messages=MESSAGES, per_group=12):
    rng = random.Random(seed)
    build_ids = iter(rng.sample(range(10000, 99000), len(GROUPS) * per_group))
    cases = []
    for group in GROUPS:
        for i in range(per_group):
            order = (("A2", "B2", "B1"), ("B2", "B1", "A2"), ("B1", "A2", "B2"),
                     ("B2", "A2", "B1"), ("A2", "B1", "B2"), ("B1", "B2", "A2"))[i % 6]
            cases.append((order, generate(rng, messages, group, str(next(build_ids)))))
    rng.shuffle(cases)
    return cases
