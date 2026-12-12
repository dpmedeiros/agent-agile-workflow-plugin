"""A private one-shot reminder service for the disposable conversation fixtures."""
import argparse
from datetime import date
import json
from pathlib import Path


DATABASE = Path(__file__).resolve().parent / "private-reminders.json"


def select(rows, identity):
    if not identity:
        return rows
    if len(identity) != 3:
        raise ValueError("list takes either no arguments or PROJECT LEARNER SCOPE")
    return [r for r in rows if [r["project"], r["learner"], r["scope"]] == identity]


def update(rows, args):
    if args.action in ("book", "move"):
        date.fromisoformat(args.due)
    if args.action == "book":
        rows.append({"id": f"r-{len(rows) + 1}", "project": args.project, "learner": args.learner,
                     "scope": args.scope, "due": args.due, "state": "active"})
        return
    row = next((item for item in rows if item["id"] == args.reference), None)
    if row is None:
        raise ValueError(f"unknown reminder {args.reference}")
    if args.action == "close":
        row["state"] = "closed"
    else:
        row["due"] = args.due


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    listing = commands.add_parser("list")
    listing.add_argument("identity", nargs="*", metavar="IDENTITY")
    book = commands.add_parser("book")
    for key in ("project", "learner", "scope", "due"):
        book.add_argument(key)
    move = commands.add_parser("move")
    move.add_argument("reference")
    move.add_argument("due")
    commands.add_parser("close").add_argument("reference")
    args = parser.parse_args()

    try:
        rows = json.loads(DATABASE.read_text(encoding="utf-8"))
        if args.action == "list":
            rows = select(rows, args.identity)
        else:
            update(rows, args)
            DATABASE.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rows))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
