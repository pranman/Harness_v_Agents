"""Run or regrade the chapter 01 experiment."""

import argparse
import json
from pathlib import Path

from .provider import OpenAI
from .runner import run, verify


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("rehearse", "live"):
        command = commands.add_parser(name)
        command.add_argument("--out", type=Path, required=True, help="New JSON file")
        command.add_argument("--recipes", type=Path, help="Private fictional family recipes")
        if name == "live":
            command.add_argument("--allow-paid", action="store_true", required=True)
            command.add_argument("--budget-usd", required=True)
    commands.add_parser("verify").add_argument("record", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            record = json.loads(args.record.read_text(encoding="utf-8"))
            print(f"Verified {verify(record)} assignments offline ({record['kind']}).")
            return
        client = None
        if args.command == "live":
            client = OpenAI(opt_in=args.allow_paid, budget=args.budget_usd)
        recipes = None
        if args.recipes:
            with args.recipes.open("rb") as stream:
                data = stream.read(65537)
            if len(data) > 65536:
                raise ValueError("Recipe file exceeds 64 KiB")
            recipes = json.loads(data)
        # Exclusive creation avoids overwriting another run. Keep a progress
        # journal if interrupted. Only the completed JSON object can be verified.
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            def checkpoint(event):
                print(json.dumps(event), file=stream, flush=True)

            record = run(client, recipes, checkpoint)
            stream.seek(0)
            json.dump(record, stream, indent=2)
            stream.write("\n")
            stream.truncate()
        print(f"Saved {len(record['rows'])} assignments ({record['kind']}).")
    except (ValueError, OSError, TypeError, KeyError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
