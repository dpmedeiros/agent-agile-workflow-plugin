"""Locate a private project agenda, propose scope updates, or select due practice objectives."""
import argparse
import json
from itertools import chain, islice, zip_longest
import os
from pathlib import Path
import sys

# Reading an agenda must also work with a read-only plugin installation.
sys.dont_write_bytecode = True
from status import (
    date_field, follow_up_action, identity, private_data_path, private_record_path,
    rows, status, text_field,
)

ACTION_ORDER = {"refresh": 0, "resume": 1, "ask": 2}


def owner(agenda: dict) -> tuple[str, str]:
    return text_field(agenda, "project"), text_field(agenda, "learner")


def read_agenda(path: Path) -> dict:
    resolved = path.resolve(strict=True)
    with resolved.open(encoding="utf-8") as source:
        agenda = json.load(source)
        expected = private_data_path(owner(agenda))
        if resolved != expected:
            raise ValueError("agenda path does not match its project and learner")
        if not os.path.samestat(os.fstat(source.fileno()), expected.stat()):
            raise ValueError("agenda file identity changed while reading")
    return agenda


def enrolled_scopes(agenda: dict) -> list[str]:
    scopes = rows(agenda, "scopes")
    for scope in scopes:
        text_field({"scope": scope}, "scope")
    if len(scopes) != len(set(scopes)):
        raise ValueError("the agenda contains duplicate scopes")
    return scopes


def propose_scope_update(agenda: dict, action: str, requested_scopes: list[str]) -> dict:
    scopes = enrolled_scopes(agenda)
    enrolled = set(scopes)
    requested = dict.fromkeys(text_field({"scope": scope}, "scope") for scope in requested_scopes)

    if action == "enroll":
        updated = [*scopes, *(scope for scope in requested if scope not in enrolled)]
    elif action == "remove":
        updated = [scope for scope in scopes if scope not in requested]
    else:
        unknown = [scope for scope in requested if scope not in enrolled]
        if unknown:
            raise ValueError(f"cannot rotate scopes that are not enrolled: {', '.join(unknown)}")
        updated = sorted(scopes, key=requested.__contains__)
    return {**agenda, "scopes": updated}


def read_scope(project: str, learner: str, scope: str) -> tuple[dict, dict]:
    path = private_record_path(project, learner, scope)
    record = json.loads(path.read_text(encoding="utf-8"))
    if identity(record) != (project, learner, scope):
        raise ValueError("scope identity differs from the enrolled project and learner")
    report = status(record)
    if report["follow_up_action"] != "project" or record["walkthrough"] == "open":
        raise ValueError("scope enrollment or walkthrough needs reconciliation")
    return record, report


def choices(record: dict, report: dict) -> list[dict]:
    pending = {row["objective"]: row["scenario"] for row in report["pending"]}
    refresh = set(report["needs_refresher"])
    objectives = {row["id"]: row for row in record["objectives"]}
    result = []
    for identifier in report["remaining"]:
        item = {"scope": record["scope"], "objective": identifier, "importance": objectives[identifier]["importance"]}
        if identifier in refresh:
            item["action"] = "refresh"
        elif identifier in pending:
            item.update(action="resume", scenario=pending[identifier])
        else:
            item["action"] = "ask"
        result.append(item)
    return sorted(result, key=lambda item: ACTION_ORDER[item["action"]])


def rotation(groups: list[list[dict]], importance: str):
    tier = ([item for item in group if item["importance"] == importance] for group in groups)
    prepared = sorted((group for group in tier if group), key=lambda group: ACTION_ORDER[group[0]["action"]])
    for batch in zip_longest(*prepared):
        yield from (item for item in batch if item is not None)


def project_session(agenda: dict, on: str, limit: int) -> dict:
    project, learner = owner(agenda)
    date_field({"on": on}, "on")
    outstanding = []
    unavailable = []
    due_dates = []
    groups = []
    for scope in enrolled_scopes(agenda):
        try:
            record, report = read_scope(project, learner, scope)
        except (OSError, ValueError, KeyError):
            unavailable.append(scope)
            outstanding.append(scope)
            continue
        if report["complete"]:
            continue
        outstanding.append(scope)
        due = record["follow_up"]["due"]
        due_dates.append(due)
        if due <= on:
            groups.append(choices(record, report))

    ordered = chain(rotation(groups, "critical"), rotation(groups, "required"))
    selected = list(islice(ordered, limit))
    action = follow_up_action(agenda["follow_up"], "complete", not outstanding)
    if action == "project":
        raise ValueError("the project agenda must own its follow-up directly")
    return {
        "project": project, "learner": learner, "selected": selected, "outstanding": outstanding,
        "unavailable": unavailable, "next_due": min(due_dates, default=None), "follow_up_action": action,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--path", nargs=2, metavar=("PROJECT", "LEARNER"), help="print the private project agenda path")
    source.add_argument("agenda", type=Path, nargs="?", help="read this private project agenda")
    edit_modes = parser.add_mutually_exclusive_group()
    edit_modes.add_argument("--enroll", action="append", metavar="SCOPE", help="propose appending an agreed scope")
    edit_modes.add_argument("--remove", action="append", metavar="SCOPE", help="propose dropping a scope")
    edit_modes.add_argument("--rotate", action="append", metavar="SCOPE", help="propose moving a scope to the end")
    parser.add_argument("--on", help="assessment date in YYYY-MM-DD form")
    parser.add_argument("--limit", type=int, choices=(1, 2, 3), help="maximum objectives this sitting (default: 3)")
    args = parser.parse_args()

    edits = (("enroll", args.enroll), ("remove", args.remove), ("rotate", args.rotate))
    update = next(((action, scopes) for action, scopes in edits if scopes is not None), None)
    if update and (args.path or args.on is not None or args.limit is not None):
        parser.error("scope updates cannot be combined with --path, --on, or --limit")
    if not args.path and update is None and args.on is None:
        parser.error("--on is required to select practice objectives")

    try:
        if args.path:
            project, learner = args.path
            print(private_data_path(owner({"project": project, "learner": learner})))
            return
        agenda = read_agenda(args.agenda)
        if update:
            result = propose_scope_update(agenda, *update)
        else:
            result = project_session(agenda, args.on, args.limit or 3)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
