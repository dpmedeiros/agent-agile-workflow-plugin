"""Prepare and check local Knowledge Handoff conversations. Run with --help for commands."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from fixtures import HERE, SESSION, STATUS, TRACKED, fingerprint, git, prepare, private_inventory, private_path
from fixtures import project_key, read_json, record_paths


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


def project_session_state(root, profile, records, reminders):
    state = {"exists": False, "enrolled": 0, "pending": 0, "attempts": 0, "reference": None,
             "due": None, "has_reference": False}
    if not TRACKED[profile]:
        return state
    project = project_key(profile)
    learner = TRACKED[profile][0][0]
    path = private_path(root, SESSION, project, learner)
    owned = {scope: records[f"{owner}/{scope}"] for owner, scope in TRACKED[profile] if owner == learner}
    linked = {scope for scope, record in owned.items() if record.get("follow_up_action") == "project"}
    if not path.exists():
        if linked:
            raise ValueError("enrolled scopes have no project agenda")
        return state

    agenda = read_json(path)
    if (agenda["project"], agenda["learner"]) != (project, learner):
        raise ValueError("project agenda belongs to a different learner or project")
    scopes = agenda["scopes"]
    if not isinstance(scopes, list) or len(scopes) != len(linked) or set(scopes) != linked:
        raise ValueError("project agenda membership differs from the learner's enrolled scope records")
    follow_up = agenda["follow_up"] or {}
    due, reference = follow_up.get("due"), follow_up.get("reference")
    if reference is not None:
        expected = {"id": reference, "project": project, "learner": learner,
                    "scope": "project", "due": due, "state": "active"}
        if not any(all(row.get(key) == value for key, value in expected.items()) for row in reminders):
            raise ValueError("project reminder reference has no matching active appointment for this learner and date")

    # A scope that mastered its last objective still contributes its recorded attempt after leaving the agenda.
    state.update(exists=True, enrolled=len(scopes), pending=sum(row.get("pending", 0) for row in owned.values()),
                 attempts=sum(row.get("attempts", 0) for row in owned.values()), reference=reference,
                 due=due, has_reference=reference is not None)
    return state


def snapshot(root, initial, profile):
    project = root / "project"
    stories = project / "docs/stories"
    story = Path("STOR-2/STOR-2.md")
    accepted = (stories / "accepted" / story).is_file() and not (stories / "awaiting-acceptance" / story).exists()
    clean = (git(project, "rev-parse", "HEAD") == initial["head"]
             and not git(project, "--no-optional-locks", "status", "--porcelain"))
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
        "private_store_unchanged": private_inventory(root) == initial["personal"],
        "project_session": project_session_state(root, profile, records, reminders),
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
