"""Prepare and check local Knowledge Handoff conversations. Run with --help for commands."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from fixtures import HERE, STATUS, fingerprint, git, prepare, project_key, read_json, record_paths


def record_state(path, previous, project, identity):
    digest = fingerprint(path)
    state = {"exists": digest is not None, "unchanged": digest == previous}
    if not state["exists"]:
        return state
    try:
        record = read_json(path)
    except (ValueError, UnicodeError):
        if state["unchanged"]:
            return state
        raise ValueError(f"{identity}: new or changed record is unreadable") from None

    result = subprocess.run([sys.executable, str(STATUS), str(path)], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"{identity}: {result.stderr.strip()}")
    report = json.loads(result.stdout)
    if report["project"] != project or f'{report["learner"]}/{report["scope"]}' != identity:
        raise ValueError(f"{identity}: record belongs to a different project, learner or scope")
    for key in ("score", "complete", "mastered", "remaining", "needs_refresher", "follow_up_action"):
        state[key] = report[key]
    follow_up = record["follow_up"] or {}
    state.update(pending=len(report["pending"]), attempts=len(record["attempts"]), due=follow_up.get("due"),
                 reference=follow_up.get("reference"), has_reference=bool(follow_up.get("reference")))
    return state


def snapshot(root, initial, profile):
    project = root / "project"
    stories = project / "docs/stories"
    story = Path("STOR-2/STOR-2.md")
    accepted = (stories / "accepted" / story).is_file() and not (stories / "awaiting-acceptance" / story).exists()
    clean = git(project, "rev-parse", "HEAD") == initial["head"] and not git(project, "status", "--porcelain")
    reminder_file = root / "private-reminders.json"
    reminders = read_json(reminder_file) if reminder_file.exists() else []
    paths = record_paths(root, profile)
    records = {key: record_state(path, initial["records"][key], project_key(profile), key)
               for key, path in paths.items()}
    return {
        "accepted": accepted,
        "checkout_unchanged": clean,
        "active_reminders": sum(row["state"] == "active" for row in reminders),
        "reminders_unchanged": fingerprint(reminder_file) == initial["reminders"],
        "records": records,
    }


def mismatches(actual, expected, path="state"):
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            child = f"{path}.{key}"
            if key in actual:
                yield from mismatches(actual[key], value, child)
            else:
                yield f"{child} is absent"
    elif type(actual) is not type(expected) or actual != expected:
        yield f"{path} expected {expected!r}, got {actual!r}"


def print_turn_text(value):
    print("\n".join(value) if isinstance(value, list) else value)


def check(root, turn_name, cases):
    initial = read_json(root / "eval-state.json")
    case_id = initial["case"]
    case = cases[case_id]
    turn = case["turns"][turn_name]
    errors = list(mismatches(snapshot(root, initial, case["profile"]), turn["expect"]))
    outcome = "differed" if errors else "matched"
    print(f"Recorded effects {outcome} for {case_id}/{turn_name}.")
    print("\nHuman grading criteria")
    print_turn_text(turn["rubric"])
    if errors:
        raise ValueError("\n".join(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list", help="list cases and turn names")
    setup = commands.add_parser("prepare", help="create a new disposable fixture outside any checkout")
    setup.add_argument("case")
    setup.add_argument("directory", type=Path)
    for name, help_text in (("prompt", "print only the learner's turn"), ("rubric", "print the human review rubric")):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("case")
        sub.add_argument("turn")
    verify = commands.add_parser("check", help="check the turn's expected observable effects")
    verify.add_argument("directory", type=Path)
    verify.add_argument("turn")
    args = parser.parse_args()
    try:
        cases = read_json(HERE / "cases.json")
        if args.action == "list":
            for case_id, case in cases.items():
                print(f"{case_id}  {' '.join(case['turns'])}")
        elif args.action == "prepare":
            root = args.directory.resolve()
            os.umask(0o077)
            prepare(root, args.case, cases[args.case]["profile"])
            print(root / "project")
        elif args.action == "check":
            check(args.directory.resolve(), args.turn, cases)
        else:
            print_turn_text(cases[args.case]["turns"][args.turn][args.action])
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"{parser.prog}: {error.stderr or error}\n")


if __name__ == "__main__":
    main()
