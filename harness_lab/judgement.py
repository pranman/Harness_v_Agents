"""Chapter 14. Choose the next experiment for a recurring task."""

import argparse


OPTIONS = {
    "recurrence": ("once", "rare", "recurring", "unknown"),
    "impact": ("reversible", "irreversible", "unknown"),
    "check": ("independent", "ambiguous", "unknown"),
    "rule": ("exact", "varied", "unknown"),
}
EXAMPLE = dict(recurrence="recurring", impact="reversible", check="independent", rule="varied")


def assess(*, recurrence, impact, check, rule):
    """Return a decision, its reason and a concrete next step. No weighted scores."""
    answers = dict(recurrence=recurrence, impact=impact, check=check, rule=rule)
    for name, value in answers.items():
        if value not in OPTIONS[name]:
            raise ValueError(f"Unsupported answer for {name}")
    if impact == "irreversible":
        return ("Keep human approval", "A wrong action cannot be undone reliably.",
                "Draft a proposal on a copy. Ask an owner to verify the evidence before acting.")
    if check == "ambiguous":
        return ("Resolve disagreement", "The team cannot independently recognise a safe result.",
                "Ask two reviewers to label the same examples and reconcile their disagreements.")
    if recurrence == "once":
        return ("Solve this ticket", "There is no expected second use to repay a reusable tool.",
                "Keep the acceptance test and the reviewed change. Revisit if another ticket arrives.")
    if recurrence == "rare":
        return ("Keep a checklist", "The next ticket may arrive after the assumptions change.",
                "Record review minutes and the next arrival. Compare upkeep with avoided work.")
    missing = [name for name, value in answers.items() if value == "unknown"]
    if missing:
        return ("Gather evidence", "Missing evidence for " + ", ".join(missing) + ".",
                "Observe a real example and establish a safe check before automating.")
    if rule == "exact":
        return ("Try a conventional script", "An explicit rule and an independent check exist.",
                "Test a valid input, a near miss and a second pass. Route exceptions to review.")
    return ("Run a controlled trial", "The work repeats and can be checked, but the steps vary.",
            "Hold out a new service. Compare a script and a guided agent on separate copies. "
            "Stop on any unsafe change and count review time.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", help="Your own ticket. Omitted answers then remain unknown.")
    for key, options in OPTIONS.items():
        parser.add_argument("--" + key, choices=options)
    args = parser.parse_args(argv)
    if args.task is not None and not args.task.strip():
        parser.error("Give your task a name")
    defaults = EXAMPLE if args.task is None else {}
    answers = {key: getattr(args, key) or defaults.get(key, "unknown") for key in OPTIONS}
    title, reason, action = assess(**answers)
    print(args.task or "Example | Diagnose recurring checkout regressions on a disposable copy")
    print(" | ".join(f"{name}={value}" for name, value in answers.items()))
    print(f"\n{title}\n{reason}\n{action}")


if __name__ == "__main__":
    main()
