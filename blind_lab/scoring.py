"""Independent post-submission scoring. The repair tools do not import this module."""

from public_lab import cases, snapshots

from .pack import PRACTICE, _edits, _run, test


def classify(runs: dict[str, list[dict]]) -> list[dict]:
    """Give credit only for assertion failures that accept the upstream change."""
    status = {version: {row["name"]: row["status"] for row in rows}
              for version, rows in runs.items()}
    names = dict.fromkeys([*status["base"], *status["fixed"]])
    if len(names) > 1:
        names.pop("<suite>", None)
    results = []
    for name in names:
        base = status["base"].get(name, "invalid")
        fixed = status["fixed"].get(name, "invalid")
        if "invalid" in (base, fixed):
            kind = "invalid"
        elif fixed == "assertion":
            kind = "false_failure"
        elif "error" in (base, fixed):
            kind = "error"
        elif base == "assertion":
            kind = "reproducer"
        else:
            kind = "guard"
        caught = []
        if kind in ("reproducer", "guard"):
            caught = [key for key in ("partial", "regression")
                      if status.get(key, {}).get(name) == "assertion"]
        results.append(dict(name=name, kind=kind, caught=caught))
    return results


def _status(rows):
    # Do not publish free-form guest diagnostics or let them affect scoring.
    return [dict(name=r["name"], status=r["status"]) for r in rows]


def grade_submission(task: str, tests: str, patch: list) -> dict:
    runs = {
        "base": _status(test(task, tests, [])),
        "fixed": _status(_run(snapshots.snapshot(task, "fixed"), tests)),
        "submission": _status(test(task, tests, patch)),
    }
    if task != PRACTICE:
        from .variants import variants

        for key, files in variants(task).items():
            runs[key] = _status(_run(files, tests))
    try:
        encoded = _edits(patch)
    except ValueError:
        encoded = "null"
    # Separate, fresh guest. Even a module that changes global Click state has
    # no effect on the behavior checked here. The test code is never supplied.
    checks = cases.evaluate(task, encoded, cases.PUBLIC + cases.HELD)
    return {
        "tests": runs,
        "quality": classify(runs),
        "checks": [{k: row[k] for k in ("id", "suite", "passed")} for row in checks],
    }
