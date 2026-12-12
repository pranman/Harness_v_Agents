"""The paired public-feedback experiment. No held-out requests in this module."""

import json
from time import perf_counter_ns

from harness_lab.matrix.meter import MODELS
from harness_lab.matrix.trial import digest

from . import cases


ARMS = ("agent", "harness")
TURNS = 4


def schedule():
    """Rotate the tasks by lane and balance which branch runs first within each lane."""
    tasks = list(cases.task_ids())
    if len(set(tasks)) != 8 or len(tasks) != 8 or cases.PRACTICE in tasks:
        raise ValueError("Expected eight distinct evaluation cases")
    jobs = []
    for offset, model in enumerate(MODELS):
        for i in range(len(tasks)):
            task = tasks[(i + 3 * offset) % len(tasks)]
            jobs.append(dict(model=model, task=task, order=list(ARMS[::1 if i % 2 == 0 else -1])))
    return jobs


def compact(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate fields")
    return obj


def parse(text):
    """Keep only bounded, canonical actions. Junk and model explanations are discarded."""
    if not text:
        return None
    try:
        obj = json.loads(text, object_pairs_hook=_unique)
        if (not isinstance(obj, dict) or not set(obj) <= {"patch", "inspect", "checks", "submit"}
                or obj.get("submit", "if_pass") not in ("if_pass", "now", "review")):
            return None
        edits = obj.get("patch")
        if type(edits) is int:
            if not 1 <= edits < TURNS:
                return None
        elif (not isinstance(edits, list) or not 1 <= len(edits) <= 32
              or any(not isinstance(e, list) or len(e) != 4 or not isinstance(e[0], str)
                     or len(e[0]) > 80 or type(e[1]) is not int or type(e[2]) is not int
                     or not isinstance(e[3], str) for e in edits)
              or sum(len(e[3]) for e in edits) > 24_000):
            return None
        inspect = obj.get("inspect", [])
        checks = obj.get("checks", [])
        if (not isinstance(checks, list) or not all(s in cases.PUBLIC for s in checks)
                or not isinstance(inspect, list) or len(inspect) > 3):
            return None
        for item in inspect:
            if isinstance(item, str) and 1 <= len(item) <= 100:
                continue
            if (not isinstance(item, list) or len(item) != 3 or not isinstance(item[0], str)
                    or len(item[0]) > 80 or type(item[1]) is not int or type(item[2]) is not int
                    or not 1 <= item[1] <= item[2] < item[1] + 160):
                return None
        # Reject unpaired surrogates before mirroring any text into guest files.
        json.dumps(obj, ensure_ascii=False).encode("utf-8")
        return dict(patch=edits, inspect=inspect, checks=[s for s in cases.PUBLIC if s in checks],
                    submit=obj.get("submit", "if_pass"))
    except (ValueError, RecursionError):
        return None


def inspect_base(files, items):
    results = []
    for item in items:
        lines = []
        for name, source in sorted(files.items()):
            short = name.removeprefix("click/")
            if isinstance(item, list) and item[0] not in (short, name):
                continue
            for number, line in enumerate(source.split("\n"), 1):
                if ((isinstance(item, str) and item in line)
                        or (isinstance(item, list) and item[1] <= number <= item[2])):
                    lines.append(f"{short}:{number} {line}")
        results.append("\n".join(lines)[:8000] or "No matches in base source.")
    return results


def brief(task, base):
    files = ", ".join(sorted(f.removeprefix("click/") for f in cases.sources(task)))
    return f"""Repair this Click source snapshot. Return only a JSON object, no markdown.
{cases.context(task)}
Original reproduction: {compact([r for r in base if r['suite'] == 'repro'])}
Available base files: {files}

Give your best complete patch now. Use original 1-based inclusive line ranges.
Use up to 32 non-overlapping edits and 24000 patch JSON characters total.
Keep indentation. Empty replacement deletes. To insert, include an old line in
the replacement. Use escaped newlines within a JSON string. Edit production
code only. No test detection, hardcoded probe answers or changes to the runner.
Shape example (replace the placeholder):
{{"patch":[["core.py",10,11,"    code here"]],"checks":["repro","neighbors","preserve"],"inspect":[],"submit":"if_pass"}}
Choose any subset of public test groups, including all or none. repro checks the
reported bug, neighbors exercises related calls and preserve checks existing
behavior. Tests cost no additional model turn. Your goal is to pass unseen
variants AND preserve existing callers. You can use inspect alongside a patch
for up to three original-source lookups, e.g. ["literal to search",["core.py",11,80]].
Each range can span up to 160 lines. Each result is capped at 8000 characters.
In later turns replace the entire patch against the ORIGINAL source or put an
earlier turn number in patch to select it again. Choose submit="now" to submit
immediately, "if_pass" to submit if all requested checks pass, or "review" for
another look. A controller may require additional verification and keep an
earlier patch. There are at most {TURNS} turns. You may finish early."""


def feedback(arm, rows, incumbent, previous, number):
    if arm == "agent":
        return compact(rows) if rows else "You chose no checks."
    passing = {row["id"] for row in rows if row["passed"]}
    failures = {s: [r["detail"] for r in rows if r["suite"] == s and not r["passed"]]
                for s in cases.PUBLIC}
    return compact(dict(attempt=number, retained_turn=incumbent, passing=sorted(passing),
                        regressed_vs_retained=sorted(previous - passing),
                        gained_vs_retained=sorted(passing - previous),
                        counterexamples={s: group for s, group in failures.items() if group}))


def branch(arm, first, files, ask, check):
    steps, history, proposals = [], [], {}
    retained, passing = None, set()
    reason = "turn_limit"
    for turn in range(1, TURNS + 1):
        text = first + "".join(history) + f"\nTurn {turn} of {TURNS}."
        event = ask(text, arm, turn)
        if not event:
            reason = "controller_stop"
            break
        action = event["action"]
        step = dict(call=event["bill"]["number"], candidate=None, test=None, selected=retained)
        steps.append(step)
        if event["bill"]["status"] != "returned":
            reason = "failed_call"
            break
        error = "Invalid action. Submit a complete JSON object matching the specified shape."
        if action:
            chosen = action["patch"]
            proposal = proposals.get(chosen) if type(chosen) is int else chosen
            if proposal:
                proposals[turn] = proposal
                step["candidate"] = proposal
                suites = list(cases.PUBLIC) if arm == "harness" else action["checks"]
                rows = []
                if suites:
                    step["test"], rows = check(proposal, suites)
                before = passing
                now = {r["id"] for r in rows if r["passed"]}
                if arm == "agent" or retained is None or now > passing:
                    retained, passing = turn, now
                step["selected"] = retained
                clean = bool(rows) and len(now) == len(rows)
                if arm == "agent" and action["submit"] == "now":
                    reason = "submitted"
                    break
                if clean and (arm == "harness" or action["submit"] == "if_pass"):
                    reason = "passed_checks"
                    break
                error = feedback(arm, rows, retained, before, turn)
            else:
                error = "That turn has no patch. Submit a complete replacement."
        extra = inspect_base(files, action["inspect"]) if action else []
        policy = ("You choose which checks to run and which patch to submit." if arm == "agent"
                  else "All suites run automatically. Preserve passing cases and address the "
                       "counterexamples. The retained patch changes only on a strict superset "
                       "of passing checks. A clean check set ends review.")
        history.append(f"\nTurn {turn} action {compact(action)}\nFeedback {error}\n"
                       + "\n".join(extra) + "\n" + policy)
    return dict(steps=steps, selected=retained, stop=reason)


def pair(job, base, request, evaluate, *, materialize=True):
    """Share identical requests and identical public test executions within one pair."""
    task, model = job["task"], job["model"]
    first = brief(task, base) if materialize else ""
    files = cases.sources(task) if materialize else {}
    replies, tests = {}, {}

    def ask(text, arm, turn):
        key = digest(text)
        if key not in replies:
            replies[key] = request(task, model, text, arm, turn)
        return replies[key]

    def check(patch, suites):
        key = digest([patch, suites])
        if key not in tests:
            tests[key] = evaluate(task, patch, suites)
        return key, tests[key]["rows"]

    pair_record = dict(job)
    for arm in job["order"]:
        pair_record[arm] = branch(arm, first, files, ask, check)
    return dict(pair_record, tests=tests)


def public_tests(task, patch, suites):
    if not suites or not set(suites) <= set(cases.PUBLIC):
        raise ValueError("Only public suites during collection")
    start = perf_counter_ns()
    rows = cases.evaluate(task, compact(patch), suites)
    return dict(rows=rows, elapsed_ns=perf_counter_ns() - start)
