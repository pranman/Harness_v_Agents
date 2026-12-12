"""Bisect a fresh, local Git history. No remote or original repository needed."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

PROBE = [Path(sys.executable).as_posix(), "-I", "-B", "-S", Path(__file__).with_name("probe.py").as_posix()]
CHANGES = (
    "Launch checkout",
    "Add order summary",
    "Show dispatch window",
    "Adjust delivery settings",
    "Display postage on receipts",
    "Simplify threshold rule",
    "Update confirmation copy",
)


def checkout(revision, missing):
    postage = "from rate_card import POSTAGE" if revision == missing else "POSTAGE = 399"
    comparison = ">=" if revision < 6 else ">"
    return f"""# {CHANGES[revision - 1]}
{postage}


def total(basket):
    if basket {comparison} 5000:
        return basket
    return basket + POSTAGE
"""


def investigate(root, *, gap=False):
    repo = root / "shop"
    repo.mkdir()
    # Do not inherit GIT_DIR, templates, signing, credentials or a remote.
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "COMSPEC", "TMP", "TEMP") if k in os.environ}
    env.update(HOME=str(root), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_ALLOW_PROTOCOL="", LC_ALL="C", GIT_AUTHOR_NAME="Checkout Lab",
               GIT_AUTHOR_EMAIL="lab@example.invalid", GIT_COMMITTER_NAME="Checkout Lab",
               GIT_COMMITTER_EMAIL="lab@example.invalid", GIT_AUTHOR_DATE="2024-01-01T12:00:00Z",
               GIT_COMMITTER_DATE="2024-01-01T12:00:00Z")

    def run(*args, allowed=(0,)):
        result = subprocess.run(args, cwd=repo, env=env, text=True, encoding="utf-8",
                                errors="replace", capture_output=True, timeout=30)
        if result.returncode not in allowed:
            raise RuntimeError(f"{args[0]} exited {result.returncode}\n{result.stdout}{result.stderr}")
        return result

    def git(*args):
        return run("git", *args).stdout.strip()

    git("init", "--template=", "--initial-branch=lesson", "--quiet")
    missing = 5 if gap else 4
    for revision, message in enumerate(CHANGES, 1):
        (repo / "checkout.py").write_text(checkout(revision, missing), encoding="utf-8", newline="\n")
        git("add", "--", "checkout.py")
        git("commit", "--quiet", "-m", f"v{revision} {message} (#21)")
    history = git("rev-list", "--reverse", "HEAD").splitlines()
    if git("remote"):
        raise RuntimeError("expected a local-only history")

    def verify(revision, expected):
        git("switch", "--quiet", "--detach", history[revision - 1])
        observation = run(*PROBE, allowed=(expected,))
        print(f"v{revision}   {observation.stdout.strip()}")

    print("Ticket | Delivery should be free at 5000p, including the boundary.")
    print("Check the two endpoints")
    verify(1, 0)
    verify(7, 1)
    print("A missing module would fool a test that treats every error as a regression.")
    verify(missing, 125)
    git("switch", "--quiet", "lesson")

    print("\ngit bisect run | 0 good, 1 bad, 125 skip")
    git("bisect", "start", history[-1], history[0])
    try:
        run("git", "bisect", "run", *PROBE, allowed=(0, 2))
        for entry in git("bisect", "log").splitlines():
            if entry.startswith("# ") and "v" in entry and "] " in entry:
                print(entry.split(":", 1)[0][2:].upper().ljust(7), entry.split("] ", 1)[1])
        # A skipped commit next to the boundary remains a possible culprit.
        good = git("for-each-ref", "--format=%(objectname)", "refs/bisect/good-*").splitlines()
        suspects = git("rev-list", "--reverse", "refs/bisect/bad", "--not", *good).splitlines()
        revisions = [history.index(commit) + 1 for commit in suspects]
    finally:
        git("bisect", "reset")

    if len(revisions) == 1:
        first = revisions[0]
        print(f"\nFirst bad revision v{first} | {CHANGES[first - 1]}")
        print(git("diff", "--unified=1", f"{suspects[0]}^", suspects[0], "--", "checkout.py"))
        print("Reproduce on the parent and suspect")
        verify(first - 1, 0)
        verify(first, 1)
    else:
        print("\nINCONCLUSIVE | possible first bad revisions", ", ".join(f"v{r}" for r in revisions))
        print("Restore the missing rate_card and rerun before naming a culprit.")
    return revisions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gap", action="store_true", help="make the boundary's parent untestable")
    args = parser.parse_args()
    try:
        with TemporaryDirectory() as directory:
            investigate(Path(directory), gap=args.gap)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
