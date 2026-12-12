"""Investigate a command that prints every record and still fails."""

import argparse
from functools import cache
from pathlib import Path
import sys

from ._click_history import END, REPAIR, START, Inconclusive, bisect, repository


INPUT_MERGE = "262bdf02288daf9a37b9e815b44acafd62b5c6fe"
FLAG_MERGE = "884af5c20fdc95c9c7352df35c37273391464fb9"

BRIEF = """Click 8.2.1    |    A command reads two records from standard input.
Both 'red' and 'blue' appear. The job still fails.

Which observation would catch the failure? Would rolling back to 8.2.0
also handle a prompt that runs out of input and an explicit --trace flag?

No upstream code has run. See chapters/15-click/README.md.
To run trusted historical Click code, use --repo PATH with a local Click
repository, or --fetch for a temporary download from github.com/pallets/click.
"""


def _choice(actual, normal, other, label):
    if actual == normal:
        return True
    if actual == other:
        return False
    raise Inconclusive(f"unrecognised {label} result")


def copies(row, *, controls=False):
    """Only the two-record case votes in the search."""
    outputs = ["red\nblue\n", "", "line one\n\nlast\n"]
    count = len(outputs) if controls else 1
    return _choice(row["files"][:count],
                   [[0, text, ""] for text in outputs[:count]],
                   [[1, text, "\nAborted!\n"] for text in outputs[:count]], "file")


def prompts(row):
    prefix = "Batch [daily]: "
    default = [0, prefix + "\nchoice=daily\n", ""]
    answers = []
    for key, echo in (("visible", "weekly"), ("hidden", "")):
        exhausted, blank, supplied = row[key]
        if blank != default or supplied != [0, prefix + echo + "\nchoice=weekly\n", ""]:
            raise Inconclusive(f"ordinary {key} prompt changed")
        end = prefix if key == "visible" else prefix + "\n\n"
        answers.append(_choice(exhausted, [1, end, "Aborted!\n"], default, key))
    if answers[0] != answers[1]:
        raise Inconclusive("visible and hidden prompts disagree")
    return answers[0]


def flags(row):
    """The reported case starts with tracing off and explicitly sets the type."""
    off, on = [0, "False\n", ""], [0, "True\n", ""]
    return _choice(row["typed"][0], [off, on], [off, off], "typed flag")


def check_flags(row, *, enabled, default_on):
    off, on = [0, "False\n", ""], [0, "True\n", ""]
    # Default-on flags changed semantics again after 8.2.1. Record them
    # separately so that a second change cannot vote in the bisection.
    if (flags(row) != enabled or row["inferred"][0] != [off, on]
            or row["typed"][1] != [on, on if default_on or not enabled else off]
            or row["inferred"][1] != [on, on if default_on else off]):
        raise Inconclusive("unexpected flag controls")


def locate(history, label, check, observe, merge, *, repair=False):
    def changed(sha):
        return check(observe(sha)) == repair

    found, trace = bisect(history, changed)
    # Compare with upstream only after searching. A merge and its topic
    # branch can carry the same source tree under different commit IDs.
    if (found not in history.parents(merge)
            or history.git("rev-parse", found + ":src/click")
            != history.git("rev-parse", merge + ":src/click")):
        raise Inconclusive(f"{label} transition differs from upstream")
    print(f"{label}    {len(trace)} search probes, excluding endpoints and verification")
    for sha, moved in trace:
        print(f"  {sha}  {'changed' if moved else 'original'}")
    print(f"  boundary  {found}")
    print(f"  parent    {' '.join(history.parents(found))}")
    return found


def replay(history):
    observe = cache(history.observe)
    print("Click 8.2.0 to 8.2.1    35 commits after the starting release")
    boundary = locate(history, "Standard input", copies, observe, INPUT_MERGE)
    flag_fix = locate(history, "Typed flag", flags, observe, FLAG_MERGE, repair=True)

    # Check the original report, extra inputs, prompt controls and upstream repair.
    # Earlier versions silently accepted a missing answer as the default.
    before = history.parents(boundary)[0]
    repair_parent = history.parents(REPAIR)[0]
    print("Revision                                  stdin  exhausted prompt  --trace (off/on defaults)")
    for sha, file_ok, prompt_ok, enabled, default_on in (
        (START, True, False, False, False),
        (history.parents(flag_fix)[0], True, False, False, False),
        (flag_fix, True, False, True, False),
        (before, True, False, True, False),
        (boundary, False, True, True, False),
        (END, False, True, True, False),
        (repair_parent, False, True, True, True),
        (REPAIR, True, True, True, True),
    ):
        row = observe(sha)
        actual = copies(row, controls=True), prompts(row)
        if actual != (file_ok, prompt_ok):
            raise Inconclusive(f"unexpected controls at {sha}")
        check_flags(row, enabled=enabled, default_on=default_on)
        values = [pair[1][1].strip() for pair in row["typed"]]
        prompt = "abort" if actual[1] else "default"
        print(f"{sha}  {row['files'][0][0]:5}  {prompt:16}  {' / '.join(values)}")
    print(f"8.2.1 [exit, stdout, stderr]  {observe(END)['files'][0]!r}")
    print(f"{observe.cache_info().misses} distinct snapshots checked twice. Repair verified.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--repo", type=Path, help="run trusted Click source from a local Git repository")
    mode.add_argument("--fetch", action="store_true", help="download and run pinned Click source")
    args = parser.parse_args()
    if args.repo is None and not args.fetch:
        print(BRIEF)
        return 0
    try:
        with repository(args.repo) as history:
            replay(history)
    except (Inconclusive, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print(f"Inconclusive. {exc}. Check Git and the pinned history.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
