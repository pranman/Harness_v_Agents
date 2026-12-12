"""One fixed, separate transport smoke test per model. No chapter cases."""

import argparse
import json

from .meter import Ledger, MODELS, PRIVATE, bound


def audit(path):
    """Return all charged entries. Unmatched reservations remain fully charged."""
    entries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        number, model = item["number"], item["model"]
        if "reserve" in item:
            if number != len(entries) + 1 or item["reserve"] != bound(model):
                raise ValueError("Invalid reservation")
            entries[number] = dict(model=model, number=number, bound_nanos=bound(model),
                                   status="interrupted")
        else:
            pending = entries[number]
            if (pending["status"] != "interrupted" or pending["model"] != model
                    or not 0 < item["bound_nanos"] <= bound(model)
                    or ("cost_nanos" not in item and item["bound_nanos"] != bound(model))):
                raise ValueError("Invalid settlement")
            entries[number] = item
    return entries


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--allow-paid", action="store_true", required=True)
    cli.add_argument("--budget-usd", required=True)
    args = cli.parse_args()
    PRIVATE.mkdir(parents=True, exist_ok=True)
    journal = PRIVATE / "practice.jsonl"
    if (PRIVATE / "ledger.jsonl").exists():
        cli.error("Evaluation already started")
    with journal.open("x", encoding="utf-8") as stream:
        meter = Ledger(stream, allow_paid=args.allow_paid, budget=args.budget_usd)
        for model in MODELS:
            answer, entry = meter.ask(model, "Which fruit is red in this list? Red apple, "
                                            "green pear. Reply with the fruit name only.")
            print(model, entry, "expected", answer and answer.lower() == "apple")
            if not entry or "cost_nanos" not in entry:
                break
    if sum(row["bound_nanos"] for row in audit(journal).values()) != meter.bound:
        cli.error("Ledger mismatch")


if __name__ == "__main__":
    main()
