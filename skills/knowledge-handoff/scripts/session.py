"""Locate a private project agenda or select a bounded set of due practice objectives."""
import argparse
import json
from itertools import chain, islice, zip_longest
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


def enrolled_scopes(agenda: dict) -> list[str]:
    scopes = rows(agenda, "scopes")
    for scope in scopes:
        text_field({"scope": scope}, "scope")
    if len(scopes) != len(set(scopes)):
        raise ValueError("the agenda contains duplicate scopes")
    return scopes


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
    parser.add_argument("--on", help="assessment date in YYYY-MM-DD form")
    parser.add_argument("--limit", type=int, choices=(1, 2, 3), default=3, help="maximum objectives this sitting")
    args = parser.parse_args()
    try:
        if args.path:
            project, learner = args.path
            print(private_data_path(owner({"project": project, "learner": learner})))
            return
        if args.on is None:
            parser.error("--on is required to select practice objectives")
        agenda = json.loads(args.agenda.read_text(encoding="utf-8"))
        if args.agenda.resolve() != private_data_path(owner(agenda)):
            raise ValueError("agenda path does not match its project and learner")
        print(json.dumps(project_session(agenda, args.on, args.limit), indent=2))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
