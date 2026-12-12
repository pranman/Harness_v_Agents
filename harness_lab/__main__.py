"""Choose a local exercise or investigate a historical Click release. No API key needed."""

import argparse
from importlib import import_module
import sys


LESSONS = {
    "01": ("payments.__main__", "Payments migration", "Which calls can a tool rewrite?"),
    "02": ("regression.__main__", "Checkout regression", "Which commit broke free postage?"),
    "03": ("build_logs", "Build logs", "Which error caused the failure?"),
    "04": ("queries", "N+1 queries", "Can two queries return every order?"),
    "05": ("mutation", "Mutation testing", "Would the tests catch a one-character bug?"),
    "06": ("api", "API compatibility", "Which existing caller breaks?"),
    "07": ("intermittent", "Intermittent bugs", "Can two shoppers reserve the last item?"),
    "08": ("performance", "Slow function", "Does the faster version still agree?"),
    "09": ("migration", "Restartable migration", "Can a job stop halfway and resume?"),
    "10": ("reconciliation", "Reconciliation", "Which records went missing?"),
    "11": ("deployment", "Release rollback", "Did rollback restore the service?"),
    "12": ("recurrence", "Recurring defects", "Can a fix preserve a valid exception?"),
    "13": ("economics", "Economics", "When does the upfront cost pay off?"),
    "14": ("judgement", "When to stop", "Should you automate this at all?"),
    "15": ("click_case", "Click release history", "Would rolling back fix both bugs?"),
}


def main():
    index = "\n".join(f"  {number}  {title:22} {question}"
                      for number, (_, title, question) in LESSONS.items())
    parser = argparse.ArgumentParser(
        prog="python -m harness_lab",
        usage="%(prog)s [chapter] [lesson options]",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            f"Chapters\n{index}\n\n"
            "  python -m harness_lab 01              Start with the payments ticket\n"
            "  python -m harness_lab 13 --help       See what you can change\n"
            "  python -m harness_lab 13 --monthly 1  Try one ticket per month\n"
            "  python -m harness_lab 15              Read the Click case offline\n\n"
            "Use Python 3.11 or newer. Chapter 02 also needs Git 2.28+ on PATH.\n"
            "The optional Chapter 15 replay needs Git and runs historical Click code.\n"
            "Open site/index.html for the field guide or chapters/ for walkthroughs."
        ),
    )
    parser.add_argument("chapter", nargs="?", help="chapter number from 01 to 15")
    parser.add_argument("options", nargs=argparse.REMAINDER, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.chapter is None:
        parser.print_help()
        return 0
    number = args.chapter.zfill(2)
    if number not in LESSONS:
        parser.error("choose a chapter from 01 to 15 or run python -m harness_lab for the list")

    module = import_module(f"harness_lab.{LESSONS[number][0]}")
    # Each chapter owns its option parsing, help and exit status.
    original = sys.argv
    try:
        sys.argv = [f"{parser.prog} {number}", *args.options]
        return module.main()
    finally:
        sys.argv = original


if __name__ == "__main__":
    raise SystemExit(main())
