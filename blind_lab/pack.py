"""The repair interface sees a report, the original tree and the solver's own tests."""

from hashlib import sha256
import json
import re

from public_lab import snapshots
from .guest import program
from .reports import REPORTS
from .repository import HERE, tree

PRACTICE = "hint"
STATUSES = ("pass", "assertion", "error", "invalid")


def task_ids() -> list[str]:
    return [name for name in snapshots.PINS if name != PRACTICE]


def report(task: str) -> str:
    return REPORTS[task]


def manifest() -> dict:
    from public_lab.cases import manifest as previous

    files = ("pack.py", "guest.py", "reports.py", "repository.py", "trees.json",
             "scoring.py", "variants.py")
    return {
        "practice": PRACTICE,
        "tasks": task_ids(),
        "reports": REPORTS,
        "trees": json.loads((HERE / "trees.json").read_bytes()),
        "sha256": {name: sha256((HERE / name).read_text(encoding="utf-8").encode()).hexdigest()
                   for name in files},
        "upstream": previous(),
    }


def _edits(patch: list) -> str:
    if type(patch) is not list or len(patch) > 32:
        raise ValueError("expected a list of at most 32 edits")
    edits = []
    for edit in patch:
        if type(edit) is not list or len(edit) != 4 or type(edit[0]) is not str:
            raise ValueError("each edit must be [file, first, last, replacement]")
        name = edit[0]
        if name.startswith("src/click/"):
            name = name[4:]
        edits.append([name, *edit[1:]])
    try:
        return json.dumps(edits, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError, RecursionError):
        raise ValueError("invalid edit list") from None


def _invalid(detail):
    return [dict(name="<suite>", status="invalid", detail=detail[:500])]


def _clean(detail):
    # Stabilise object reprs without discarding the author's assertion messages.
    return re.sub(r"0x[0-9a-fA-F]{5,}", "0x...", detail).encode(
        "utf-8", "backslashreplace").decode("utf-8")[:500]


def _run(files: dict[str, str], tests: str) -> list[dict]:
    from public_lab.runtime import execute, GuestError

    if (type(tests) is not str or not tests.strip() or len(tests) > 12_000
            or "\0" in tests or re.search("[\ud800-\udfff]", tests)):
        return _invalid("Submit Python test source of 1 to 12000 characters.")
    driver = program(tests)
    if len(driver) > 128_000:
        return _invalid("Test source exceeds the guest limit after escaping.")
    try:
        raw = execute(files, driver)
    except GuestError as exc:
        return _invalid(_clean(str(exc)))
    try:
        rows = json.loads(raw)
    except (ValueError, RecursionError):
        rows = None
    bad = _invalid("Invalid test output.")
    if type(rows) is not list or not 1 <= len(rows) <= 8:
        return bad
    seen = set()
    for row in rows:
        if (type(row) is not dict or row.keys() != {"name", "status", "detail"}
                or row["status"] not in STATUSES or type(row["detail"]) is not str):
            return bad
        name = row["name"]
        if (type(name) is not str or len(name) > 96 or name in seen or
                not (name.startswith("test_") and name.isidentifier()
                     or name == "<suite>" and len(rows) == 1 and row["status"] == "invalid")):
            return bad
        seen.add(name)
        row["detail"] = _clean(row["detail"])
    return rows


def test(task: str, tests: str, patch: list) -> list[dict]:
    """Execute authored tests only, against the parent or edits to that parent."""
    from public_lab.cases import apply_patch

    try:
        files = apply_patch(snapshots.snapshot(task), _edits(patch))
    except ValueError as exc:
        return _invalid("Invalid patch: " + str(exc))
    return _run(files, tests)


def grade(task: str, tests: str, patch: list) -> dict:
    """For frozen artifacts only. Never use this operation during repair."""
    from .scoring import grade_submission

    return grade_submission(task, tests, patch)
