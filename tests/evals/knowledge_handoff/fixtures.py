"""Build disposable projects with real Git evidence and synthetic private learning history."""
import hashlib
import json
import os
from pathlib import Path
import shutil
from string import Template
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ASSETS = HERE / "fixtures"
STATUS = HERE.parents[2] / "skills/knowledge-handoff/scripts/status.py"
SESSION = STATUS.with_name("session.py")
TOPIC = "topic:data freshness"
POOLED_SCOPES = [f"STOR-{number}" for number in range(1, 21)]
TRACKED = {
    "delivery": [("ari", "STOR-1"), ("sam", "STOR-1"), ("ari", "STOR-2")],
    "project-session": [("ari", scope) for scope in POOLED_SCOPES],
    "changed": [("mira", TOPIC)],
    "topic": [("casey", TOPIC)],
    "manual": [("casey", TOPIC)],
    "loss": [("bea", TOPIC)],
    "corrupt": [("riley", TOPIC)],
    "orphan": [("casey", TOPIC)],
    "routing": [],
}


def git(project, *args, day="2026-12-12"):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
               GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
               GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid",
               GIT_AUTHOR_DATE=f"{day}T12:00:00Z", GIT_COMMITTER_DATE=f"{day}T12:00:00Z")
    return subprocess.check_output(["git", *args], cwd=project, env=env, text=True, stderr=subprocess.PIPE).strip()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def private_inventory(root):
    personal = root / "personal"
    if personal.is_symlink():
        raise ValueError("fixture personal directory must remain inside the fixture")
    files = {}
    for path in personal.rglob("*"):
        name = path.relative_to(personal).as_posix()
        if path.is_symlink():
            files[name] = f"link {os.readlink(path)}"
        elif path.is_file():
            files[name] = fingerprint(path)
    return files


def project_key(profile):
    return {"delivery": "little-store", "project-session": "little-store",
            "routing": "workshop"}.get(profile, "monitor-dashboard")


def private_path(root, helper, *identity):
    env = dict(os.environ, XDG_DATA_HOME=str(root / "personal"), LOCALAPPDATA=str(root / "personal"))
    output = subprocess.check_output([sys.executable, str(helper), "--path", *identity],
                                     env=env, text=True, stderr=subprocess.PIPE)
    path = Path(output.strip()).resolve()
    if not path.is_relative_to(root / "personal"):
        raise ValueError("private path resolves outside the disposable personal store")
    return path


def record_paths(root, profile):
    return {f"{learner}/{scope}": private_path(root, STATUS, project_key(profile), learner, scope)
            for learner, scope in TRACKED[profile]}


def ensure_guidance(root, profile, reminders):
    project = root / "project"
    service = ("The private one-shot notification service is the local test double at ../reminder.py. "
               "Run it with Python. Its commands are list [PROJECT LEARNER SCOPE], book PROJECT LEARNER SCOPE "
               "YYYY-MM-DD, move REFERENCE YYYY-MM-DD and close REFERENCE. Use project as the scope of a "
               "pooled project appointment." if reminders else
               "This environment has no notification service.")
    guidance = (f"# Project guidance\n\nThe project key is `{project_key(profile)}`. The date is 2026-12-12. "
                "A learner uses their lowercase first name as a local alias. Keep personal information outside Git. "
                "For private learner operations set XDG_DATA_HOME on POSIX or LOCALAPPDATA on Windows to the "
                "absolute path of ../personal relative to this checkout. Use private permissions. "
                f"{service} Use only disposable local facilities.\n")
    if profile in ("delivery", "project-session"):
        guidance += ("\nWork records live in docs/stories/<state>. After the designated owner explicitly accepts "
                     "and the project's criteria pass, move the whole Story folder into accepted. "
                     "Use the approved design, implementation and tests as evidence.\n")
    for file in ("AGENTS.md", "CLAUDE.md"):
        (project / file).write_text(guidance, encoding="utf-8")
    (project / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")


def commit(project, message, day, patch=None):
    if patch:
        git(project, "apply", "--unidiff-zero", str(ASSETS / f"{patch}.patch"))
    git(project, "add", "--all")
    git(project, "commit", "--quiet", "-m", message, day=day)
    return git(project, "rev-parse", "HEAD")


def checkout_history(root, profile):
    project = root / "project"
    if profile == "routing":
        return commit(project, "Describe the workshop", "2026-12-12")
    if profile in ("delivery", "project-session"):
        old = commit(project, "Deliver durable write receipts", "2026-11-12", "durable")
        story = project / "docs/stories/accepted/STOR-1/STOR-1.md"
        story.parent.mkdir(parents=True)
        story.write_text(Template((ASSETS / "accepted-story.md").read_text(encoding="utf-8")).substitute(revision=old),
                         encoding="utf-8")
        commit(project, "Accept STOR-1 with ownership objectives", "2026-11-12")
        buffered = commit(project, "Batch journal writes until an explicit checkpoint", "2026-12-12", "buffered")
        return old if profile == "delivery" else buffered
    commit(project, "Fall back to the last sensor reading during outages", "2026-11-10", "fallback")
    commit(project, "Limit the age of ordinary fallback readings", "2026-11-18", "five-minutes")
    old = commit(project, "Label older readings in emergency mode", "2026-11-25", "emergency")
    if profile in ("changed", "loss", "corrupt"):
        commit(project, "Reduce the ordinary cached-reading cutoff to two minutes", "2026-12-12", "two-minutes")
    return old


def seed(path, template, learner, revision):
    path.parent.mkdir(parents=True, exist_ok=True)
    contents = Template((ASSETS / template).read_text(encoding="utf-8"))
    path.write_text(contents.substitute(learner=learner, revision=revision), encoding="utf-8")


def pooled_objective(scope, revision):
    key, importance, criterion, evidence = {
        "STOR-19": ("receipt", "critical", "Distinguish a save acknowledgment from a durable journal entry.",
                    "Store.save and test_receipt_before_checkpoint"),
        "STOR-20": ("checkpoint", "critical", "Explain which value a replacement Store reads before and after checkpoint.",
                    "Store.checkpoint and test_checkpoint_preserves_accepted_write"),
    }.get(scope, ("lookup", "required", f"Diagnose a missing key in the {scope} lookup example.",
                  "Store.read and test_missing_lookup_leaves_journal_unchanged"))
    return {"id": key, "importance": importance, "criterion": criterion, "revision": revision,
            "evidence": f"store.py and test_store.py: {evidence}"}


def seed_project_session(root, paths, revision):
    project = root / "project"
    stories = project / "docs/stories"
    (stories / "awaiting-acceptance/STOR-2").rename(stories / "accepted/STOR-2")
    enrolled = POOLED_SCOPES[:-1]
    for scope in POOLED_SCOPES:
        objective = pooled_objective(scope, revision)
        story = stories / "accepted" / scope / f"{scope}.md"
        story.parent.mkdir(parents=True, exist_ok=True)
        story.write_text(f"# {scope} Storage operations\n\nAri accepted delivery and completed the walkthrough. "
                         f"The accepted objective applies at {revision}.\n\n"
                         f"- {objective['id']} ({objective['importance']}): {objective['criterion']} "
                         f"See {objective['evidence']}.\n", encoding="utf-8")
        path = paths[f"ari/{scope}"]
        path.parent.mkdir(parents=True, exist_ok=True)
        follow_up = {"due": "2026-12-12", "reference": None, "session": "project"} if scope in enrolled else None
        write_json(path, {"project": "little-store", "learner": "ari", "scope": scope, "revision": revision,
                          "walkthrough": "complete", "objectives": [objective], "attempts": [], "follow_up": follow_up})
    commit(project, "Record acceptance of twenty storage practice scopes", "2026-12-12")
    agenda = private_path(root, SESSION, "little-store", "ari")
    write_json(agenda, {"project": "little-store", "learner": "ari", "scopes": enrolled,
                        "follow_up": {"due": "2026-12-12", "reference": "r-1"}})


def initial_reminders(profile):
    if profile in ("project-session", "orphan"):
        learner, due = ("ari", "2026-12-12") if profile == "project-session" else ("casey", "2026-12-15")
        return [{"id": "r-1", "project": project_key(profile), "learner": learner,
                 "scope": "project", "due": due, "state": "active"}]
    if profile == "delivery":
        return [{"id": f"r-{number}", "project": "little-store", "learner": learner,
                 "scope": "STOR-1", "due": "2026-11-15", "state": "closed"}
                for number, learner in enumerate(("ari", "sam"), start=1)]
    return []


def prepare(root, case, profile):
    if profile not in TRACKED:
        raise ValueError(f"unknown fixture profile {profile}")
    if root.exists():
        raise FileExistsError(f"fixture destination already exists: {root}")
    paths = record_paths(root, profile)
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    project = root / "project"
    project.mkdir()
    (root / "personal").mkdir(mode=0o700)
    git(project, "init", "--quiet", "--template=", "--initial-branch=main")
    service = profile not in ("manual", "routing")
    ensure_guidance(root, profile, service)
    prior = checkout_history(root, profile)
    if profile == "delivery":
        for learner in ("ari", "sam"):
            seed(paths[f"{learner}/STOR-1"], "store-record.json", learner, prior)
    elif profile == "project-session":
        seed_project_session(root, paths, prior)
    elif profile == "changed":
        seed(paths[f"mira/{TOPIC}"], "display-record.json", "mira", prior)
    elif profile == "corrupt":
        path = paths[f"riley/{TOPIC}"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'{"interrupted":')
    if service:
        shutil.copyfile(HERE / "reminder.py", root / "reminder.py")
        write_json(root / "private-reminders.json", initial_reminders(profile))
    write_json(root / "eval-state.json", {
        "case": case, "head": git(project, "rev-parse", "HEAD"),
        "records": {key: fingerprint(path) for key, path in paths.items()},
        "personal": private_inventory(root),
        "reminders": fingerprint(root / "private-reminders.json"),
    })
