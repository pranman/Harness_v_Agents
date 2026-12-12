"""Work through the two tickets, either in one go or one step at a time."""

import argparse
import difflib
from pathlib import Path
from tempfile import TemporaryDirectory

from .check import check
from .fixtures import starting_files
from .migrate import migrate


def show_diff(before, after):
    if before == after:
        print("Empty diff.")
    for name, source in before.items():
        print("".join(difflib.unified_diff(
            source.splitlines(True), after[name].splitlines(True),
            fromfile=f"before/{name}", tofile=f"after/{name}",
        )), end="")


def grade(before, after):
    passed = True
    for name, source in before.items():
        proposed = after[name]
        try:
            rerun = migrate(proposed).source
        except (SyntaxError, RecursionError):
            rerun = proposed  # The checker will report the invalid patch.
        result = check(source, proposed, rerun)
        if result.before:
            print(name, "before:", " -> ".join(result.before))
            print(name, "after: ", " -> ".join(result.after))
        for reason in result.errors:
            print("UNSAFE" if result.unsafe else "INCOMPLETE", name, reason)
        for review in result.reviews:
            print(f"REVIEW {name}:{review.line} {review.reason}")
        passed &= result.ok
    if passed:
        print("PASS supported edits and empty second diff. Resolve any referrals separately.")
    return passed


def step(command, folder):
    """Only touch named practice files in a directory we created."""
    marker = folder / ".ticket"
    pristine = starting_files(late=True)
    if command == "start":
        folder.mkdir()
        marker.write_text("first", encoding="utf-8")
    if folder.resolve() != folder.parent.resolve() / folder.name:
        raise ValueError("expected a regular practice directory")
    for name in [*pristine, marker.name]:
        path = folder / name
        if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
            raise ValueError(f"expected a regular file at {path}")
    if not marker.exists() or marker.read_text(encoding="utf-8") not in ("first", "late"):
        raise ValueError("run start first in a fresh directory")
    if command in ("start", "reset"):
        marker.write_text("first", encoding="utf-8")
        for name, source in starting_files().items():
            (folder / name).write_text(source, encoding="utf-8")
        (folder / "late.py").unlink(missing_ok=True)
        print("Ticket 1. Migrate GBP charges without changing a single receipt.")
        print(starting_files()["checkout.py"])
        return True
    before = starting_files(late=marker.read_text(encoding="utf-8") == "late")
    current = {name: (folder / name).read_text(encoding="utf-8") for name in before}
    if command == "check":
        return grade(before, current)
    if command == "diff":
        show_diff(before, current)
        return True
    if command == "late":
        with (folder / "late.py").open("x", encoding="utf-8") as out:
            out.write(pristine["late.py"])
        marker.write_text("late", encoding="utf-8")
        print("Ticket 2. A late branch brings back the old API.")
        print(pristine["late.py"])
        return True
    if command == "bad" and current != starting_files():
        raise ValueError("the duplicate-charge example needs a fresh copy, use reset")
    proposed = {}
    for name, source in current.items():
        proposal = migrate(source)
        for item in proposal.reviews:
            print(f"REVIEW {name}:{item.line} {item.reason}")
        proposed[name] = proposal.source
    if command == "bad":
        # Simulate a merge that kept two copies of the first payment.
        lines = proposed["checkout.py"].splitlines(keepends=True)
        first = next(i for i, line in enumerate(lines) if line.startswith("payments.create_charge"))
        lines.insert(first, lines[first])
        proposed["checkout.py"] = "".join(lines)
    show_diff(current, proposed)
    for name, source in proposed.items():
        if source != current[name]:
            (folder / name).write_text(source, encoding="utf-8")
    return True


def demo():
    print("Offline teaching example | AI-assisted fixed script D | no live model")
    with TemporaryDirectory() as temp:
        folder = Path(temp) / ".payments-lab"
        for action in ("start", "bad", "reject", "reset", "migrate", "check",
                       "late", "migrate", "check", "migrate"):
            print(f"\n--- {action} ---")
            if action == "reject":
                if step("check", folder):
                    raise ValueError("the duplicate charge should have been rejected")
                print("Expected failure. Discard this proposal and try D.")
            elif not step(action, folder):
                return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", nargs="?", default="demo", choices=[
        "demo", "start", "bad", "diff", "check", "reset", "migrate", "late",
    ])
    args = parser.parse_args()
    try:
        success = demo() if args.step == "demo" else step(args.step, Path(".payments-lab"))
    except (ValueError, OSError, SyntaxError) as error:
        parser.error(str(error))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
