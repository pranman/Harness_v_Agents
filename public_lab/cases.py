"""Apply bounded edits to pinned Click sources and grade guest observations."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from .checks import HELD, INPUTS, PUBLIC
from .probes import driver
from .snapshots import HERE, PINS, prepare, snapshot
from .tickets import BRIEFS


PRACTICE = "hint"
ORACLE = json.loads((HERE / "oracle.json").read_bytes())


def task_ids() -> list[str]:
    return [name for name in PINS if name != PRACTICE]


def manifest() -> dict:
    files = ("cases.py", "checks.py", "oracle.json", "pins.json", "probes.py",
             "runtime.py", "snapshots.py", "tickets.py")
    return {
        "pins": PINS,
        "practice": PRACTICE,
        "suites": {name: {k: len(v) for k, v in cases.items()} for name, cases in INPUTS.items()},
        "sha256": {name: sha256((HERE / name).read_text(encoding="utf-8").encode()).hexdigest()
                   for name in files},
    }


def sources(task_id: str) -> dict[str, str]:
    return snapshot(task_id)


def context(task_id: str) -> str:
    files = sources(task_id)
    brief, blocks = BRIEFS[task_id]
    sections = ["Pallets Click. " + brief,
                "Public suites: repro checks the reported symptom, neighbors exercises "
                "related failures, preserve checks existing behavior. The examples are "
                "not exhaustive. Additional cases will test both correctness and preservation.",
                "Numbered source excerpts from the original snapshot. Line numbers are "
                "one-based, and the vertical bar separates them from the unmodified code."]
    for filename, ranges in blocks.items():
        lines = files["click/" + filename].split("\n")
        for start, end in ranges:
            sections.append(filename + "\n" + "\n".join(
                f"{i}|{line}" for i, line in enumerate(lines[start - 1:end], start)
            ))
    return "\n\n".join(sections)


def apply_patch(files: dict[str, str], patch: str) -> dict[str, str]:
    """Apply simultaneous one-based inclusive edits in memory only. [] is the base."""
    if not isinstance(patch, str) or len(patch) > 24_000:
        raise ValueError("expected a JSON string of at most 24000 characters")
    try:
        edits = json.loads(patch)
    except (ValueError, RecursionError):
        raise ValueError("invalid patch JSON") from None
    if type(edits) is not list or len(edits) > 32:
        raise ValueError("expected a list of at most 32 edits")
    updated = files.copy()
    pending = {}
    for edit in edits:
        if type(edit) is not list or len(edit) != 4:
            raise ValueError("each edit must be [file, first, last, replacement]")
        name, first, last, text = edit
        if type(name) is not str or type(text) is not str or "\0" in text:
            raise ValueError("expected filename and source text without NULs")
        try:
            text.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError("invalid source encoding") from None
        path = name if name.startswith("click/") else "click/" + name
        if path not in files:
            raise ValueError("unknown source file")
        if (type(first) is not int or type(last) is not int or
                not 1 <= first <= last <= len(files[path].removesuffix("\n").split("\n"))):
            raise ValueError("expected a one-based inclusive line range in the original file")
        pending.setdefault(path, []).append((first, last, text))
    for path, changes in pending.items():
        # str.splitlines() treats form feed as a line break, unlike the Python lexer.
        lines = files[path].split("\n")
        boundary = len(lines) + 1
        for first, last, text in sorted(changes, reverse=True):
            if last >= boundary:
                raise ValueError("overlapping edits")
            boundary = first
            replacement = text.replace("\r\n", "\n").removesuffix("\n").split("\n")
            lines[first - 1:last] = replacement if text else []
        updated[path] = "\n".join(lines)
    return updated


def _rows(task_id, suites):
    if not suites or len(set(suites)) != len(suites) or not set(suites) <= set(PUBLIC + HELD):
        raise ValueError("expected distinct named suites")
    rows = []
    for suite in suites:
        pairs = zip(INPUTS[task_id][suite], ORACLE[task_id][suite], strict=True)
        for i, (args, expected) in enumerate(pairs, 1):
            rows.append((f"{task_id}/{suite}/{i}", suite, args, expected))
    return rows


def _failure(rows, detail):
    return [dict(id=key, suite=suite, passed=False, detail=detail)
            for key, suite, _, _ in rows]


def _grade(task_id, files, rows):
    from .runtime import execute, GuestError

    # A fresh guest for this submission. No reference code, expected results or
    # decisions cross this boundary. Only the caller's selected inputs do.
    try:
        raw = execute(files, driver(task_id, [row[2] for row in rows]))
    except GuestError as exc:
        return _failure(rows, str(exc)[:600])
    try:
        observations = json.loads(raw)
    except (ValueError, RecursionError):
        observations = None
    if (type(observations) is not list or len(observations) != len(rows)
            or any(type(item) is not str for item in observations)):
        return _failure(rows, "invalid observation stream")

    results = []
    for (key, suite, args, expected), actual in zip(rows, observations, strict=True):
        passed = actual == expected
        detail = ""
        if not passed and suite in PUBLIC:
            # Escape all control characters in guest output before reporting it.
            detail = f"{task_id}{args!r}, expected {expected}, observed {ascii(actual)[:500]}"
        results.append(dict(id=key, suite=suite, passed=passed, detail=detail))
    return results


def evaluate(task_id: str, patch: str, suites: list[str]) -> list[dict]:
    rows = _rows(task_id, suites)
    original = sources(task_id)
    try:
        files = apply_patch(original, patch)
    except ValueError as exc:
        return _failure(rows, f"invalid patch: {exc}")
    return _grade(task_id, files, rows)


def check(task_id: str) -> dict:
    """Every correction must distinguish the two revisions. No guard may do so."""
    rows = _rows(task_id, PUBLIC + HELD)
    counts = {}
    for version in ("base", "fixed"):
        results = _grade(task_id, snapshot(task_id, version), rows)
        for result in results:
            required = version == "fixed" or result["suite"] in ("preserve", "preservation")
            if result["passed"] != required:
                raise RuntimeError(f"{version} control failed at {result['id']}: {result['detail']}")
        counts[version] = sum(result["passed"] for result in results)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    origin = parser.add_mutually_exclusive_group()
    origin.add_argument("--repo", type=Path, help="read a local full Click clone")
    origin.add_argument("--fetch", action="store_true", help="download the pinned revisions")
    parser.add_argument("--check", action="store_true", help="exercise both controls in WASI")
    args = parser.parse_args()
    if args.repo or args.fetch:
        prepare(args.repo)
        print("Verified and cached all Click source snapshots.")
    for task_id in PINS:
        print(task_id, check(task_id) if args.check else BRIEFS[task_id][0])


if __name__ == "__main__":
    main()
