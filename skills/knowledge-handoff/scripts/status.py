"""Locate a learner's private handoff record or report its cumulative objective coverage."""
import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import sys


IDENTITY_FIELDS = ("project", "learner", "scope")


def text_field(row: dict, key: str, choices: tuple[str, ...] = ()) -> str:
    value = row.get(key) if isinstance(row, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be nonempty text")
    if choices and value not in choices:
        raise ValueError(f"{key} must be one of {', '.join(choices)}")
    return value


def identity(record: dict) -> tuple[str, ...]:
    return tuple(text_field(record, field) for field in IDENTITY_FIELDS)


def is_checkout_root(directory: Path) -> bool:
    gitdir = directory / ".git"
    if gitdir.is_file():
        pointer = os.fsdecode(gitdir.read_bytes()).rstrip("\r\n")
        if pointer.startswith("gitdir: "):
            gitdir = directory / pointer.removeprefix("gitdir: ")
    return (gitdir / "HEAD").is_file()


def private_record_path(project: str, learner: str, scope: str) -> Path:
    keys = identity({"project": project, "learner": learner, "scope": scope})
    return private_data_path(keys)


def private_data_path(keys: tuple[str, ...]) -> Path:
    digest = hashlib.sha256(json.dumps(keys, ensure_ascii=True, separators=(",", ":")).encode("ascii")).hexdigest()
    variable, fallback = {
        "darwin": ("XDG_DATA_HOME", "Library/Application Support"),
        "win32": ("LOCALAPPDATA", "AppData/Local"),
    }.get(sys.platform, ("XDG_DATA_HOME", ".local/share"))
    root = Path(os.environ.get(variable, ""))
    if not root.is_absolute():
        root = Path.home() / fallback
    path = (root / "agile-workflow" / "knowledge-handoff" / f"{digest}.json").resolve()
    if any(is_checkout_root(parent) for parent in path.parents):
        raise ValueError("private record path is inside a Git checkout. Choose a private local data directory")
    return path


def date_field(row: dict, key: str) -> None:
    value = text_field(row, key)
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError(f"{key} must be a date in YYYY-MM-DD form")


def rows(record: dict, key: str) -> list:
    value = record.get(key)
    if not isinstance(value, list):
        raise ValueError(f"{key} must be a list")
    return value


def index_objectives(record: dict) -> dict:
    objectives = {}
    for row in rows(record, "objectives"):
        identifier = text_field(row, "id")
        if identifier in objectives:
            raise ValueError(f"duplicate objective {identifier}")
        text_field(row, "criterion")
        text_field(row, "importance", ("required", "critical"))
        text_field(row, "revision")
        if "refresh_from" in row:
            text_field(row, "refresh_from")
        objectives[identifier] = row
    return objectives


def current_attempts(record: dict, objectives: dict) -> dict:
    latest = {}
    used = set()
    for row in rows(record, "attempts"):
        identifier = text_field(row, "objective")
        if identifier not in objectives:
            raise ValueError(f"unknown objective {identifier}")
        revision = text_field(row, "revision")
        date_field(row, "date")
        scenario = text_field(row, "scenario")
        question = (identifier, " ".join(scenario.casefold().split()))
        if question in used:
            raise ValueError(f"repeated scenario for {identifier}")
        used.add(question)
        outcome = text_field(row, "outcome", ("pending", "gap", "demonstrated"))
        if outcome != "pending":
            text_field(row, "basis")
        if revision != objectives[identifier]["revision"]:
            continue
        if "refresh_from" in objectives[identifier]:
            raise ValueError(f"explain the changed behavior for {identifier} before recording a current attempt")
        if latest.get(identifier, {}).get("outcome") == "pending":
            raise ValueError(f"resume the pending question for {identifier} before adding another")
        latest[identifier] = row
    return latest


def follow_up_action(follow_up: dict | None, walkthrough: str, complete: bool) -> str:
    reference = None
    if follow_up is not None:
        date_field(follow_up, "due")
        reference = follow_up["reference"]
        if reference is not None:
            text_field(follow_up, "reference")
        if "session" in follow_up:
            text_field(follow_up, "session", ("project",))
            if reference is not None:
                raise ValueError("the project agenda owns the reminder reference for an enrolled scope")
            return "project"
    if walkthrough == "open":
        return "none"
    if complete:
        return "cancel" if reference else "none"
    if follow_up is None:
        return "arrange"
    return "scheduled" if reference else "manual"


def status(record: dict) -> dict:
    project, learner, scope = identity(record)
    text_field(record, "revision")
    walkthrough = text_field(record, "walkthrough", ("open", "complete", "unrecorded"))
    objectives = index_objectives(record)
    latest = current_attempts(record, objectives)

    mastered = [key for key in objectives if latest.get(key, {}).get("outcome") == "demonstrated"]
    demonstrated = set(mastered)
    remaining = [key for key in objectives if key not in demonstrated]
    complete = bool(objectives) and not remaining and walkthrough != "open"
    return {
        "project": project,
        "learner": learner,
        "scope": scope,
        "score": 100 * len(mastered) // len(objectives) if objectives else 0,
        "mastered": mastered,
        "remaining": remaining,
        "needs_refresher": [key for key in objectives if "refresh_from" in objectives[key]],
        "critical_remaining": [key for key in remaining if objectives[key]["importance"] == "critical"],
        "pending": [row for row in latest.values() if row["outcome"] == "pending"],
        "complete": complete,
        "follow_up_action": follow_up_action(record["follow_up"], walkthrough, complete),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--path", nargs=3, metavar=("PROJECT", "LEARNER", "SCOPE"),
                        help="print the default private record path without creating it")
    source.add_argument("record", type=Path, nargs="?", help="path to the learner's private handoff JSON")
    args = parser.parse_args()
    try:
        if args.path:
            print(private_record_path(*args.path))
        else:
            record = json.loads(args.record.read_text(encoding="utf-8"))
            print(json.dumps(status(record), indent=2))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
