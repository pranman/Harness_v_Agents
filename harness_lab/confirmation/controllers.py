"""Controllers receive tickets only. No injected labels or expected diagnoses."""

from dataclasses import dataclass
import re
from time import perf_counter_ns

from harness_lab.triage.trial import solve as original
from harness_lab.triage.views import RULES, lookup, rows, upstream


MAX_CALLS = 4
DEADLINE_NS = 90_000_000_000
# Extend the original dictionary with common toolchain and operating system terms.
PATTERNS = {
    "capacity": RULES["capacity"] + r"|\bram\b|out of space|full\b|space exhausted|filesystem|volume|free bytes|reserve .*blocks",
    "timeout": RULES["timeout"] + r"|time out|took longer|time budget|watchdog|silence|idle|no response|elapsed|seconds|\d+ ?(?:ms|s)\b|cutoff",
    "missing": RULES["missing"] + r"|not present|could not (?:find|locate|open)|cannot (?:locate|open)|"
    r"not supplied|not provided|not exist|no file|not available|no .* found|not installed|not generated|not in |vanished",
    "invalid": RULES["invalid"] + r"|schema|mismatch|token|delimiter|unterminated|unmatched|unclosed|"
    r"unknown field|twice|incompatible|illegal|unrecognised|unrecognized|indentation|must be|allowed|not valid|supplied where",
}
CATEGORIES = ("invalid", "missing", "capacity", "timeout")
LEGEND = ("invalid = syntax, schema or type error; missing = absent input; "
          "capacity = memory, disk or quota exhausted; timeout = deadline or stalled transfer.")


def classify(text):
    matches = [name for name, pattern in PATTERNS.items() if re.search(pattern, text, re.I)]
    return matches[0] if len(matches) == 1 else None


@dataclass(frozen=True)
class Trace:
    leaves: tuple
    gaps: tuple
    evidence: str


def trace(ticket):
    index = {r.job: r for r in rows(ticket) if r.build == ticket.build}
    jobs = upstream(index)
    gaps = tuple(sorted(jobs - index.keys()))
    leaves, evidence = [], []
    for row in index.values():
        if row.job not in jobs:
            continue
        role = "OK"
        if row.status == "ERROR":
            inputs = [] if row.needs == "-" else row.needs.split(",")
            blocked = any(x not in index or index[x].status != "OK" for x in inputs)
            role = "downstream" if blocked else "root"
            if not blocked:
                leaves.append(row)
        evidence.append(f"{role} | {row.show()}")
    evidence.extend("gap | " + name for name in gaps)
    return Trace(tuple(leaves), gaps, "\n".join(evidence))


def initial(ticket):
    build = [r for r in rows(ticket) if r.build == ticket.build]
    target = next(r for r in build if r.job == "publish@1")
    direct = set(target.needs.split(","))
    return "\n".join([target.show(), *(r.show() for r in build if r.job in direct)])


def tool(ticket, action):
    if action == {"trace": True}:
        return trace(ticket).evidence
    if isinstance(action, dict) and set(action) == {"search"}:
        try:
            return lookup(ticket, action["search"]) or "No matches"
        except ValueError:
            pass
    return None


INSPECT = """Select the best evidence for investigating publish@1 in build {build}.
The preview below contains only publish and its direct dependencies. Choose a view.
trace = all relevant attempts, marked as root, downstream or gap (recommended)
build = full target build
all = every build
Return exactly one JSON object with the key view and your choice of trace, build or all.
"""


TASK = """Investigate publish@1 in build {build} using the evidence below.
Row: line build job@attempt status comma-separated-inputs-or-dash message.
Only follow failed inputs of the exact attempt. Stop at OK. Ignore later retries.
Return ONE JSON object. You have {left} responses left.
Final answer: {{"review":true}} if ANY required attempt is missing (gap).
Otherwise return ALL and ONLY root line numbers and message categories.
For example, two roots: {{"causes":[[13,"missing"],[17,"capacity"]]}}.
{legend}
A partial answer counts as wrong. Never include downstream errors.
"""


def valid(answer, allowed):
    if not isinstance(answer, dict):
        return False
    if set(answer) == {"review"} and answer["review"] is True:
        return True
    pairs = answer.get("causes")
    return (set(answer) == {"causes"} and isinstance(pairs, list) and bool(pairs)
            and all(isinstance(p, list) and len(p) == 2 and type(p[0]) is int
                    and p[0] in allowed and p[1] in CATEGORIES for p in pairs)
            and len({p[0] for p in pairs}) == len(pairs))


def autonomous(ticket, ask, actions):
    preview = initial(ticket)
    context = ""
    allowed = {r.number for r in rows(ticket) if r.build == ticket.build and r.status == "ERROR"}
    for left in range(MAX_CALLS, 0, -1):
        if not context:
            choice = ask(INSPECT.format(build=ticket.build) + preview)
            view = choice.get("view") if isinstance(choice, dict) else None
            if view in ("trace", "all", "build"):
                action = {"trace": True} if view == "trace" else {"search": view}
                actions.append(next(iter(action)))
                context = tool(ticket, action)
            else:
                actions.append("repair")
                preview += '\nAnswer with one JSON object such as {"view":"trace"}.'
            continue
        instruction = TASK.format(build=ticket.build, left=left, legend=LEGEND)
        if left > 1:
            instruction += ('If needed, {"search":"job@1"} retrieves a substring of up to 64 characters, '
                            '"build" or "all" gets a full log, and {"trace":true} follows the dependency tree.\n')
        answer = ask(instruction + context)
        if valid(answer, allowed):
            return answer
        output = tool(ticket, answer)
        if output is not None:
            actions.append(next(iter(answer)))
            context += "\nTool output:\n" + output
        else:
            actions.append("repair")
            context += "\nNo usable response. Check JSON keys, exact ERROR line numbers and categories."
    return None


def guided(ticket, ask, actions):
    graph = trace(ticket)
    actions.append("trace")
    if graph.gaps:
        return {"review": True}
    pairs = []
    for row in graph.leaves:
        label = classify(row.message)
        if label is None:
            if ask is None:
                return {"review": True}
            text = (f"Classify one build diagnostic. {LEGEND}\nDiagnostic: {row.message}\n"
                    'Return JSON with one key "category" and the best matching category.')
            for _ in range(2):
                answer = ask(text)
                if (isinstance(answer, dict) and set(answer) == {"category"}
                        and answer["category"] in CATEGORIES):
                    label = answer["category"]
                    break
                actions.append("repair")
                text += '\nUse exactly {"category":"invalid"} or replace invalid with missing, capacity or timeout.'
            if label is None:
                return {"review": True}
        pairs.append([row.number, label])
    return {"causes": pairs}


def solve(ticket, arm, meter=None):
    if arm == "B1":
        return dict(original(ticket, "B", meter), actions=[])
    start = perf_counter_ns()
    entries, actions = [], []

    def ask(question):
        if len(entries) >= MAX_CALLS or perf_counter_ns() - start >= DEADLINE_NS:
            actions.append("limit")
            return None
        answer, entry = meter.ask(arm[0], question)
        entries.append(entry)
        return answer

    if arm == "A2":
        answer = autonomous(ticket, ask, actions)
    elif arm in ("B2", "D2"):
        answer = guided(ticket, ask if arm == "B2" else None, actions)
    else:
        raise ValueError("Unknown arm")
    elapsed = perf_counter_ns() - start
    local = elapsed - sum(e["provider_ns"] for e in entries)
    return dict(answer=answer, requests=entries, actions=actions, local_ns=local)
