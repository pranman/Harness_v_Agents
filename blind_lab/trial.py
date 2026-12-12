"""Two controllers with access only to a bug report, a base tree and authored tests."""

import json
from time import perf_counter_ns

from harness_lab.matrix.meter import MODELS
from harness_lab.matrix.trial import digest

from . import pack


ARMS = ("agent", "harness")
TURNS = 10
SMOKE = 5
HISTORY = 56_000
LOOKUPS = 6
READ_LIMIT = 20_000


def schedule(practice=False):
    tasks = list(pack.task_ids())
    if len(tasks) != 8 or len(set(tasks)) != 8 or pack.PRACTICE in tasks:
        raise ValueError("Expected eight scored bugs and a separate practice bug")
    jobs = []
    for offset, model in enumerate(MODELS):
        if practice:
            jobs.append(dict(model=model, task=pack.PRACTICE, arm=ARMS[offset % 2], lane=offset))
            continue
        for i in range(8):
            task = tasks[(i + offset * 3) % 8]
            for arm in ARMS[::1 if i % 2 == 0 else -1]:
                jobs.append(dict(model=model, task=task, arm=arm, lane=2 * offset + i // 4))
    return jobs


def compact(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Repeated fields")
    return obj


def _query(item):
    if isinstance(item, list):
        return (len(item) == 3 and isinstance(item[0], str) and len(item[0]) <= 220
                and type(item[1]) is int and type(item[2]) is int
                and 1 <= item[1] <= item[2] < item[1] + 240)
    if not isinstance(item, dict) or any(not isinstance(v, str) or len(v) > 220 for v in item.values()):
        return False
    return set(item) == {"files"} or (set(item) <= {"find", "in"} and bool(item.get("find")))


def parse(text):
    """Keep the solver's bounded tool arguments. Discard any malformed message."""
    if not text:
        return None
    try:
        obj = json.loads(text, object_pairs_hook=_unique)
        if (not isinstance(obj, dict) or not obj
                or not set(obj) <= {"inspect", "tests", "patch", "run", "submit"}
                or obj.get("run", "none") not in ("base", "patch", "both", "none")
                or obj.get("submit", "review") not in ("now", "if_pass", "review")):
            return None
        items = obj.get("inspect", [])
        if not isinstance(items, list) or len(items) > LOOKUPS or not all(map(_query, items)):
            return None
        if "tests" in obj and type(obj["tests"]) is not int:
            if not isinstance(obj["tests"], str) or len(obj["tests"]) > 12_000:
                return None
        if "patch" in obj and type(obj["patch"]) is not int:
            edits = obj["patch"]
            if (not isinstance(edits, list) or len(edits) > 32 or len(compact(edits)) > 24_000
                    or any(not isinstance(e, list) or len(e) != 4 or not isinstance(e[0], str)
                           or type(e[1]) is not int or type(e[2]) is not int
                           or not isinstance(e[3], str) for e in edits)):
                return None
        json.dumps(obj, ensure_ascii=False).encode("utf-8")
        return obj
    except (ValueError, RecursionError):
        return None


def browse(tree, items):
    """No filesystem paths are resolved. All reads stay in the pinned original tree."""
    result = []
    for query in items:
        lines = []
        if isinstance(query, list):
            name, first, last = query
            if name in tree:
                code = tree[name].split("\n")
                lines = [f"{n}|{code[n-1]}" for n in range(first, min(last, len(code)) + 1)]
        elif "files" in query:
            lines = [k for k in sorted(tree) if k.startswith(query["files"])]
        else:
            needle = query["find"].casefold()
            for path in sorted(k for k in tree if k.startswith(query.get("in", ""))):
                for n, line in enumerate(tree[path].split("\n"), 1):
                    if needle in line.casefold():
                        lines.append(f"{path}:{n}|{line[:400]}")
                        if len(lines) >= 80:
                            break
                if len(lines) >= 80:
                    break
        result.append("\n".join(lines) or "No matches in original tree.")
    # Split space fairly when several queries return long result sets.
    remaining = READ_LIMIT
    for used, i in enumerate(sorted(range(len(result)), key=lambda j: len(result[j]))):
        limit = remaining // (len(result) - used)
        if len(result[i]) > limit:
            result[i] = result[i][:limit - 12] + " [truncated]"
        remaining -= len(result[i])
    return result


def brief(task, arm, tree):
    entries = sorted({k.split("/")[0] + ("/" if "/" in k else "") for k in tree})
    instructions = """You have a historical Python repository and a bug report. Deliver BOTH
useful regression tests and a production fix. Exercise the reported problem and
nearby behavior that should keep working. Work from observable behavior. Do not
inspect the runner, detect tests, hardcode examples or change the test machinery.
Only your own authored tests run. Use the tools below. Respond with ONE JSON
object per turn, no markdown, explanations or additional fields.

All fields are optional. Combine actions freely. Omitted tests and patch persist.
* inspect: a list of up to six lookups against the ORIGINAL repository. To list
files by path prefix send {"files":""}. For case-insensitive literal search use
{"find":"text","in":"optional/path/prefix"} or {"find":"text"}. Up to 80 matches
per search. To read source use ["relative/path.py",1,120] (1-based inclusive,
up to 240 lines). Example action: {"inspect":[{"files":""},{"find":"keyword"}]}.
The total returned text per turn is capped at 20000 characters.
* tests: one Python source string, up to 12000 characters. Import click or
click.testing.CliRunner and standard library modules as needed. Define 1 to 8
top-level, undecorated zero-argument functions named test_* (names up to 96
characters). Use plain assert
on Click behavior in each test. Helpers are fine. No pytest or fixtures,
external files, subprocesses or network. The guest is CPython 3.15.2 WASI.
Tests share a guest in definition order. Keep them independent. A test must
call Click during its execution and reach a meaningful plain assert.
Use try/except to check exceptions. If an unexpected exception demonstrates
the bug, turn it into a clear failed assertion on the observed behavior.
An uncaught exception is an error. Use assertion messages to see differences.
* patch: a JSON list of [file,first,last,replacement] edits to production Python
in the package. Use repository paths, original inclusive line numbers and
original indentation. An empty replacement deletes. Include one original line
to insert next to it. Use escaped newlines in strings. At most 32 simultaneous
non-overlapping edits, 24000 characters of compact patch JSON. Each new tests
or patch value replaces the whole corresponding artifact. An integer instead
of that value restores it from an earlier turn.
* run: "base", "patch", "both" or "none" (default). Runs the current tests on
the original and/or current production patch. No additional model turn needed.
* submit: "review" (default) to continue, "now" to finish, or "if_pass" to
run your tests on the patch and finish if they all pass. At the turn
limit your current work is submitted. A lookup on the final turn will not
be seen. You can submit both artifacts together."""
    if arm == "agent":
        policy = "You control investigation, testing, revisions and final selection."
    else:
        policy = """Use a test-first review loop. Reproduce the defect and add a neighboring
guard. Confirm an assertion failure and a passing guard on the original before
editing. Review failed tests for mistakes. The controller runs your tests on the
original and any patch automatically. With a valid reproducer and guard it
locks the suite once patching begins. It retains a patch across revisions,
replacing it only on a strict increase in the set of passing tests. Fix losses
and recheck. Submit once satisfied. If reproducing proves difficult, still
deliver your best tests and production patch."""
    return (instructions + "\n" + policy + "\n\nRepository root\n" + " ".join(entries)
            + "\n\nBug report\n" + pack.report(task))


def run_tests(task, tests, patch):
    start = perf_counter_ns()
    rows = pack.test(task, tests, patch)
    return dict(rows=rows, elapsed_ns=perf_counter_ns() - start)


def green(rows):
    return bool(rows) and all(r["status"] == "pass" for r in rows)


def witness(rows):
    return {r["status"] for r in rows} == {"assertion", "pass"}


def solve(job, request, execute, *, materialize=True):
    """A fresh branch. During archive replay the controller needs no repository."""
    task, arm = job["task"], job["arm"]
    cap = SMOKE if task == pack.PRACTICE else TURNS
    guided = arm == "harness"
    tree = pack.tree(task) if materialize else {}
    prefix = brief(task, arm, tree) if materialize else ""
    history, drafts, steps, runs = [], [], [], {}
    tests, patch = "", []
    locked, retained, passing = None, None, set()
    reason = "limit"

    def run(edits):
        key = digest([tests, edits])
        if key not in runs:
            runs[key] = execute(task, tests, edits)
        return key, runs[key]["rows"]

    for turn in range(1, cap + 1):
        current = dict(tests=tests, patch=patch)
        if guided:
            current.update(locked_at=locked, retained_turn=retained)
        text = (prefix + "\n\nRecent observations\n" + "\n".join(history)[-HISTORY:]
                + "\nWorking copy\n" + compact(current) + f"\nTurn {turn} of {cap}.")
        if guided and turn >= 5 and not patch:
            text += " Allocate time for your production patch now, even if tests need work."
        if turn == cap:
            text += " Final submission. Return both artifacts or keep those already supplied."
        event = request(job, turn, text)
        if not event:
            reason = "controller_stop"
            break
        action = event["action"]
        step = dict(call=event["bill"]["number"], base=None, patched=None, selected=retained,
                    locked=locked, inspect_sha256=None)
        steps.append(step)
        if event["bill"]["status"] != "returned":
            reason = "failed_call"
            break
        notes = []
        if not action:
            notes.append("Invalid action. Check the JSON keys, field sizes and lookup limits.")
            action = {}
        for field, value in (("tests", action.get("tests")), ("patch", action.get("patch"))):
            if value is None:
                continue
            if type(value) is int:
                if not 1 <= value <= len(drafts):
                    notes.append("Unknown earlier turn for " + field)
                    continue
                value = drafts[value - 1][field]
            if field == "patch":
                patch = value
            elif locked and tests != value:
                notes.append("The original witnessed suite is locked. Test change ignored.")
            else:
                tests = value
        drafts.append(dict(tests=tests, patch=patch))
        queries = action.get("inspect", [])
        if queries:
            if materialize:
                source = browse(tree, queries)
                step["inspect_sha256"] = digest(source)
                notes.extend(f"{compact(q)}\n{result}" for q, result in zip(queries, source, strict=True))
        mode = action.get("run", "none")
        base, edited = [], []
        if tests and (guided or mode in ("base", "both")):
            step["base"], base = run([])
            notes.append("Original: " + compact(base))
        if tests and patch and (guided or mode in ("patch", "both") or action.get("submit") == "if_pass"):
            step["patched"], edited = run(patch)
            notes.append("Patched: " + compact(edited))
        if mode != "none" and not tests:
            notes.append("No tests supplied.")
        if mode in ("patch", "both") and not patch:
            notes.append("No patch supplied.")

        if guided and not locked and patch and witness(base):
            locked = turn
            retained = None
            notes.append("Locked the witnessed suite. Preserve every passing guard.")
        if locked:
            now = {r["name"] for r in edited if r["status"] == "pass"}
            if not retained or now > passing:
                retained, passing = turn, now
            notes.append(compact(dict(retained_turn=retained, lost=sorted(passing - now),
                                      still_failing=[r["name"] for r in edited
                                                     if r["status"] != "pass"])))
        else:
            retained = turn
            if guided and tests:
                notes.append("Check the reproducer and guard before patching."
                             if witness(base) else "Verify that one assertion fails and a guard passes.")
        step.update(selected=retained, locked=locked, test_sha256=digest(tests), patch_sha256=digest(patch))
        history.append(f"Turn {turn} observations\n" + "\n".join(notes))
        if action.get("submit") == "now":
            reason = "submitted"
            break
        if action.get("submit") == "if_pass" and green(edited):
            reason = "passed_own_tests"
            break

    selected = drafts[retained - 1] if retained else dict(tests="", patch=[])
    return dict(**job, steps=steps, runs=runs, stop=reason, selected=retained, locked=locked,
                tests=selected["tests"], patch=selected["patch"])
