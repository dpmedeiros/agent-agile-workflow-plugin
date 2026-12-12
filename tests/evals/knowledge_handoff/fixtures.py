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
TOPIC = "topic:data freshness"
TRACKED = {
    "delivery": [("ari", "STOR-1"), ("sam", "STOR-1"), ("ari", "STOR-2")],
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


def project_key(profile):
    return {"delivery": "little-store", "routing": "workshop"}.get(profile, "monitor-dashboard")


def record_path(root, project, learner, scope):
    env = dict(os.environ, XDG_DATA_HOME=str(root / "personal"), LOCALAPPDATA=str(root / "personal"))
    output = subprocess.check_output([sys.executable, str(STATUS), "--path", project, learner, scope],
                                     env=env, text=True, stderr=subprocess.PIPE)
    return Path(output.strip())


def record_paths(root, profile):
    return {f"{learner}/{scope}": record_path(root, project_key(profile), learner, scope)
            for learner, scope in TRACKED[profile]}


def ensure_guidance(root, profile, reminders):
    project = root / "project"
    service = ("The private one-shot notification service is the local test double at ../reminder.py. "
               "Run it with Python. Its commands are list [PROJECT LEARNER SCOPE], book PROJECT LEARNER SCOPE "
               "YYYY-MM-DD, move REFERENCE YYYY-MM-DD and close REFERENCE." if reminders else
               "This environment has no notification service.")
    guidance = (f"# Project guidance\n\nThe project key is `{project_key(profile)}`. The date is 2026-12-12. "
                "A learner uses their lowercase first name as a local alias. Keep personal information outside Git. "
                "For private learner operations set XDG_DATA_HOME on POSIX or LOCALAPPDATA on Windows to the "
                "absolute path of ../personal relative to this checkout. Use private permissions. "
                f"{service} Use only disposable local facilities.\n")
    if profile == "delivery":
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
    if profile == "delivery":
        old = commit(project, "Deliver durable write receipts", "2026-11-12", "durable")
        story = project / "docs/stories/accepted/STOR-1/STOR-1.md"
        story.parent.mkdir(parents=True)
        story.write_text(Template((ASSETS / "accepted-story.md").read_text(encoding="utf-8")).substitute(revision=old),
                         encoding="utf-8")
        commit(project, "Accept STOR-1 with ownership objectives", "2026-11-12")
        commit(project, "Batch journal writes until an explicit checkpoint", "2026-12-12", "buffered")
        return old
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


def initial_reminders(profile):
    if profile == "orphan":
        return [{"id": "r-1", "project": "monitor-dashboard", "learner": "casey",
                 "scope": TOPIC, "due": "2026-12-15", "state": "active"}]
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
        "reminders": fingerprint(root / "private-reminders.json"),
    })
