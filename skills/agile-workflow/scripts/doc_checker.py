"""Review a staged or committed Git candidate without changing its documents or index."""

import argparse
from contextlib import contextmanager
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from typing import Callable, NamedTuple
from urllib.parse import unquote, urlsplit


REGULAR_MODES = {"100644", "100755"}
DOCUMENT_SUFFIXES = {".md", ".markdown", ".rst", ".txt", ".adoc"}
MARKDOWN_SUFFIXES = {".md", ".markdown"}
GIT_LOCATION_VARIABLES = {
    "GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_PREFIX",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT", "GIT_TEMPLATE_DIR",
}
OFFER_MARKER = "agile-workflow-doc-checker-offered"
HOOK_MARKER = "# Agile Workflow documentation checker"
OBJECT_NAME = re.compile(r"[a-f0-9]{40}|[a-f0-9]{64}")
FENCE = re.compile(r"^ {0,3}(~{3,}|`{3,})(.*)$")
BLOCK_QUOTE = re.compile(r"^ {0,3}>")
LIST_MARKER = re.compile(r"^ {0,3}(?:[-+*]|([0-9]{1,9})[.)])(?=[ \t]|$)")
THEMATIC_BREAK = re.compile(r"^ {0,3}(?:(?:-[ \t]*){3,}|(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
INLINE_LITERAL = re.compile(r"\\[\\`_<]|" + CODE_SPAN.pattern)
HTML_TAG = re.compile(r'''</?[A-Za-z][A-Za-z0-9-]*(?:[ \t](?:"[^"]*"|'[^']*'|[^<>"'])*)?/?>''')
UNDERSCORE_EMPHASIS = re.compile(r"(?<!\w)(_{1,3})(?![\s_])(.+?)(?<![\s_])\1(?!\w)")
DESTINATION = r"(?:<(?P<angle>[^>]+)>|(?P<bare>(?:\\.|[^()\s<>\\]|\([^()\s]*\))*))"
INLINE_LINK = re.compile(r"(?<!\\)\[(?P<label>(?:\\.|[^\]\\])*)\]\(\s*" + DESTINATION + r"(?=\s|\))")
REFERENCE_LINK = re.compile(r"^ {0,3}\[(?!\^)[^\]]+\]:\s*" + DESTINATION + r"(?=\s|$)")
HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]+|$)(.*?)(?:[ \t]+#+[ \t]*)?$")
SETEXT = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")


class Candidate(NamedTuple):
    entries: list[dict]
    paths: list[str]
    delta: bytes
    staged_head: str | None = None
    base: str | None = None


class LinkIndex(NamedTuple):
    entries: dict[str, dict]
    directories: set[str]
    opaque: set[str]
    anchors: dict[str, set[str]]


class _AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors: set[str] = set()

    def handle_starttag(self, tag, attributes):
        self.anchors.update(value for name, value in attributes
                            if value and (name == "id" or (tag == "a" and name == "name")))


def _git_process(root: Path, *arguments: str, environment: dict | None = None,
                 input_bytes: bytes | None = None) -> subprocess.CompletedProcess:
    # A partial clone may otherwise try to fetch a missing comparison object.
    environment = dict(os.environ if environment is None else environment, GIT_NO_LAZY_FETCH="1")
    return subprocess.run(["git", "--no-replace-objects", "-C", str(root), *arguments],
                          env=environment, input=input_bytes, capture_output=True)


def _git_output(process: subprocess.CompletedProcess) -> bytes:
    if process.returncode:
        detail = process.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"Git could not inspect candidate input: {detail}; resolve the Git error and retry")
    return process.stdout


def git(root: Path, *arguments: str, isolated: bool = False) -> bytes:
    """Read Git command output, with candidate Git settings removed when requested."""
    environment = snapshot_environment_from(os.environ) if isolated else None
    return _git_output(_git_process(root, *arguments, environment=environment))


def snapshot_environment_from(environment: dict) -> dict:
    """Copy an environment without Git settings that could redirect snapshot operations."""
    return {name: value for name, value in environment.items()
            if name not in GIT_LOCATION_VARIABLES and not name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))}


@contextmanager
def snapshot_git_environment():
    """Keep runtime Git calls inside a snapshot, then restore the caller's environment."""
    original = dict(os.environ)
    os.environ.clear()
    os.environ.update(snapshot_environment_from(original))
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(original)


def _relevant(path: str) -> bool:
    return Path(path).parts[0] in {"docs", ".agents"} or Path(path).suffix.lower() in DOCUMENT_SUFFIXES


def _entries(root: Path, *arguments: str, environment: dict | None = None) -> list[dict]:
    records = _git_output(_git_process(root, *arguments, environment=environment)).split(b"\0")
    parser = _index_entry if arguments[0] == "ls-files" else _tree_entry
    return [parser(record) for record in records if record]


def index_entries(root: Path) -> list[dict]:
    """Read paths, object identifiers, modes and merge stages from the selected index."""
    return _entries(root, "ls-files", "--stage", "-z")


def _index_entry(record: bytes) -> dict:
    metadata, raw_path = record.split(b"\t", 1)
    mode, oid, stage = metadata.decode("ascii").split()
    return {"path": os.fsdecode(raw_path), "mode": mode, "oid": oid, "stage": int(stage)}


def _tree_entry(record: bytes) -> dict:
    metadata, raw_path = record.split(b"\t", 1)
    mode, _, oid = metadata.decode("ascii").split()
    return {"path": os.fsdecode(raw_path), "mode": mode, "oid": oid, "stage": 0}


def index_identity(entries: list[dict]) -> str:
    """Identify the exact ordered path, mode, stage and object selection."""
    content = json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def _names(data: bytes) -> list[str]:
    paths = [os.fsdecode(path) for path in data.split(b"\0") if path]
    return sorted({path for path in paths if _relevant(path)})


def _diff(root: Path, comparison: list[str], *options: str, environment: dict | None = None) -> bytes:
    return _git_output(_git_process(root, "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                                    *options, *comparison, "--", environment=environment))


def validate_entries(entries: list[dict]) -> None:
    """Reject unresolved and nonregular indexed documentation before materialization."""
    for entry in entries:
        _validate_entry(entry)


def _validate_entry(entry: dict) -> None:
    if not _relevant(entry["path"]):
        return
    if entry["stage"] != 0:
        raise ValueError(f"{entry['path']}: unmerged staged guidance; resolve the conflict and stage the resolution")
    if entry["mode"] not in REGULAR_MODES:
        raise ValueError(f"{entry['path']}: unsupported nonregular staged documentation; stage a regular file")


def materialize(root: Path, snapshot: Path, entries: list[dict]) -> None:
    """Write regular Git objects into an independent review tree."""
    for entry in entries:
        _materialize_entry(root, snapshot, entry)
    git(snapshot, "-c", "init.templateDir=", "init", "-q", isolated=True)


def _materialize_entry(root: Path, snapshot: Path, entry: dict) -> None:
    if entry["stage"] != 0 or entry["mode"] not in REGULAR_MODES:
        return
    relative = Path(entry["path"])
    if relative.is_absolute() or ".." in relative.parts or any(part.lower() == ".git" for part in relative.parts):
        raise ValueError(f"{entry['path']}: unsafe staged path; remove it from the index before checking")
    destination = snapshot / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(git(root, "cat-file", "blob", entry["oid"]))
    destination.chmod(0o755 if entry["mode"] == "100755" else 0o644)


def _commit(root: Path, reference: str) -> str:
    try:
        resolved = git(root, "rev-parse", "--verify", "--end-of-options", reference + "^{commit}")
    except ValueError as error:
        raise ValueError(f"Cannot resolve Git commit {reference!r}; fetch or select an available commit") from error
    return resolved.decode("ascii").strip()


def _head_commit(root: Path) -> str:
    process = _git_process(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    if process.returncode == 1:
        return ""
    return _git_output(process).decode("ascii").strip()


def _empty_tree(root: Path) -> str:
    return _git_output(_git_process(root, "hash-object", "-t", "tree", "--stdin",
                                    input_bytes=b"")).decode("ascii").strip()


def _git_path(root: Path, *arguments: str) -> Path:
    return Path(os.fsdecode(git(root, "rev-parse", "--path-format=absolute", *arguments)).removesuffix("\n"))


@contextmanager
def _captured_index(root: Path):
    source = _git_path(root, "--git-path", "index")
    with tempfile.TemporaryDirectory(prefix="agile-doc-check-index-") as temporary:
        target = Path(temporary) / "index"
        try:
            shutil.copyfile(source, target)
        except FileNotFoundError:
            pass
        yield dict(os.environ, GIT_INDEX_FILE=str(target))


def _capture_index(root: Path, base_sha: str | None, need_delta: Callable[[list[str]], bool]) -> Candidate:
    staged_head = _head_commit(root)
    base = base_sha or staged_head
    comparison = [base or _empty_tree(root)]
    with _captured_index(root) as environment:
        entries = _entries(root, "ls-files", "--stage", "-z", environment=environment)
        paths = _names(_diff(root, comparison, "--cached", "--name-only", "-z", environment=environment))
        delta = (_diff(root, comparison, "--cached", "--binary", environment=environment)
                 if need_delta(paths) else b"")
    return Candidate(entries, paths, delta, staged_head, base)


def _capture_tree(root: Path, base_sha: str | None, head_sha: str, need_delta: Callable[[list[str]], bool]) -> Candidate:
    entries = _entries(root, "ls-tree", "-r", "-z", head_sha)
    paths = (_names(_diff(root, [base_sha, head_sha], "--name-only", "-z")) if base_sha
             else sorted(entry["path"] for entry in entries if _relevant(entry["path"])))
    delta = _diff(root, [base_sha or _empty_tree(root), head_sha], "--binary") if need_delta(paths) else b""
    return Candidate(entries, paths, delta, base=base_sha)


def _capture_candidate(root: Path, base_sha: str | None, head_sha: str | None,
                       need_delta: Callable[[list[str]], bool]) -> Candidate:
    base = _commit(root, base_sha) if base_sha is not None else None
    if head_sha is not None:
        return _capture_tree(root, base, _commit(root, head_sha), need_delta)
    return _capture_index(root, base, need_delta)


def capture_candidate(root: Path, base_sha: str | None = None, head_sha: str | None = None,
                      include_delta: bool = False) -> Candidate:
    """Read one staged index or exact commit, with the binary diff available on request."""
    return _capture_candidate(root, base_sha, head_sha, lambda paths: include_delta)


def _verify_index(root: Path, candidate: Candidate, identity: str, *, check_head: bool = True) -> None:
    if index_identity(index_entries(root)) != identity:
        raise ValueError("Git index changed during review; retry against the current candidate")
    if check_head and candidate.staged_head is not None and _head_commit(root) != candidate.staged_head:
        raise ValueError("Git HEAD changed during review; retry against the current candidate")


def _without_comments(line: str, in_comment: bool) -> tuple[str, bool]:
    visible = []
    while line:
        if in_comment:
            _, close, line = line.partition("-->")
            in_comment = not close
            continue
        masked = CODE_SPAN.sub(lambda match: " " * len(match[0]), line)
        start = masked.find("<!--")
        if start == -1:
            visible.append(line)
            break
        visible.append(line[:start])
        line = line[start + len("<!--"):]
        in_comment = True
    return "".join(visible), in_comment


def _expand_indent(line: str, column: int = 0) -> str:
    content = line.lstrip(" \t")
    indent = line[:len(line) - len(content)]
    offset = column % 4
    return (" " * offset + indent).expandtabs(4)[offset:] + content


def _after_quote(line: str, column: int) -> tuple[str, int] | None:
    match = BLOCK_QUOTE.match(line)
    if match is None:
        return None
    width = match.end()
    content = _expand_indent(line[width:], column + width)
    padding = int(content.startswith(" "))
    return content[padding:], width + padding


def _after_list_marker(line: str, column: int, in_paragraph: bool) -> tuple[str, int] | None:
    match = LIST_MARKER.match(line)
    if match is None or THEMATIC_BREAK.fullmatch(line):
        return None
    width = match.end()
    content = _expand_indent(line[width:], column + width)
    has_content = bool(content.strip())
    ordered_start = match[1]
    if in_paragraph and (not has_content or (ordered_start is not None and int(ordered_start) != 1)):
        return None
    padding = len(content) - len(content.lstrip(" "))
    if not has_content or not 1 <= padding <= 4:
        padding = 1
    return content[padding:], width + padding


def _continue_container(line: str, column: int, indent: int | None) -> tuple[str, int] | None:
    if indent is None:
        return _after_quote(line, column)
    if line.strip() and not line.startswith(" " * indent):
        return None
    return line[indent:], indent


def _continue_containers(line: str, containers: list[int | None]) -> tuple[str, int, int]:
    column = 0
    for depth, indent in enumerate(containers):
        continuation = _continue_container(line, column, indent)
        if continuation is None:
            return line, column, depth
        line, width = continuation
        column += width
    return line, column, len(containers)


def _open_containers(line: str, column: int, containers: list[int | None], in_paragraph: bool) -> str:
    while True:
        quote = _after_quote(line, column)
        if quote is not None:
            line, width = quote
            containers.append(None)
            column += width
            in_paragraph = False
            continue
        item = _after_list_marker(line, column, in_paragraph)
        if item is None:
            return line
        line, width = item
        containers.append(width)
        column += width
        in_paragraph = False


def _is_paragraph_text(line: str, in_paragraph: bool) -> bool:
    if not line.strip() or (in_paragraph and SETEXT.fullmatch(line)):
        return False
    return not any(pattern.match(line) for pattern in (HEADING, THEMATIC_BREAK, REFERENCE_LINK))


def _markdown_lines(content: str):
    # Quote prefixes and list content indentation establish the scope of code blocks.
    containers: list[int | None] = []  # A quote has an explicit marker instead of an indentation width.
    marker = None
    in_comment = False
    in_paragraph = False
    for number, raw_line in enumerate(content.splitlines(), 1):
        previous_depth = len(containers)
        line, column, retained = _continue_containers(_expand_indent(raw_line), containers)
        if retained < previous_depth:
            del containers[retained:]
            marker = None
            in_comment = False
            in_paragraph = False
        if not marker and not in_comment:
            line = _open_containers(line, column, containers, in_paragraph)
        if previous_depth != retained or retained != len(containers):
            # A setext underline cannot reach text outside its container.
            in_paragraph = False
            yield number, ""

        match = FENCE.match(line)
        if marker:
            marker = None if match and match[1].startswith(marker) and not match[2].strip() else marker
            continue
        if match and not in_comment:
            marker = match[1]
            in_paragraph = False
            continue
        if not in_comment and line.startswith("    "):
            continue
        visible, in_comment = _without_comments(line, in_comment)
        in_paragraph = _is_paragraph_text(visible, in_paragraph)
        yield number, visible


def _destinations(content: str):
    for number, line in _markdown_lines(content):
        text = CODE_SPAN.sub("", line)
        for match in INLINE_LINK.finditer(text):
            yield number, match["angle"] or match["bare"] or ""
        match = REFERENCE_LINK.match(text)
        if match:
            yield number, match["angle"] or match["bare"] or ""


def _save_heading_literal(match: re.Match[str], literals: list[str]) -> str:
    if match[1] is None:
        literal = match[0][1:]
    else:
        width = len(match[1])
        literal = match[0][width:-width]
        if literal.startswith(" ") and literal.endswith(" ") and literal.strip(" "):
            literal = literal[1:-1]
    marker = f"\0{len(literals)}\0"
    literals.append(literal)
    return marker


def _heading_slug(text: str) -> str:
    literals: list[str] = []
    # Protect code spans and escaped punctuation before removing inline markup.
    rendered = INLINE_LITERAL.sub(lambda match: _save_heading_literal(match, literals), text.replace("\0", "\ufffd"))
    rendered = INLINE_LINK.sub(lambda match: match["label"], rendered)
    rendered = UNDERSCORE_EMPHASIS.sub(r"\2", HTML_TAG.sub("", rendered))
    rendered = re.sub(r"\0(\d+)\0", lambda match: literals[int(match[1])], rendered)
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", rendered.strip().lower()))


def _headings(content: str):
    previous = ""
    for _, line in _markdown_lines(content):
        match = HEADING.match(line)
        if match:
            yield match[1]
            previous = ""
            continue
        if previous and SETEXT.match(line):
            yield previous
            previous = ""
            continue
        previous = line if line.strip() and not line.startswith((" ", "\t", "#")) else ""


def _anchors(content: str) -> set[str]:
    parser = _AnchorParser()
    parser.feed("\n".join(CODE_SPAN.sub("", line) for _, line in _markdown_lines(content)))
    parser.close()
    heading_slugs: set[str] = set()
    next_suffix: dict[str, int] = {}
    for heading in _headings(content):
        base = _heading_slug(heading)
        slug = base
        suffix = next_suffix.get(base, 1)
        while slug in heading_slugs:
            slug = f"{base}-{suffix}"
            suffix += 1
        next_suffix[base] = suffix
        heading_slugs.add(slug)
    return parser.anchors | heading_slugs


def _local_destination(raw: str, source: str):
    if not raw or raw.startswith("/"):
        return None
    try:
        target = urlsplit(re.sub(r"\\([\\()])", r"\1", raw))
    except ValueError:
        return None
    if target.scheme or target.netloc:
        return None
    decoded = unquote(target.path)
    if decoded.startswith("/") or "\0" in decoded:
        return None
    path = posixpath.normpath(posixpath.join(posixpath.dirname(source), decoded)) if decoded else source
    if path == ".." or path.startswith("../"):
        return None
    return path, unquote(target.fragment)


def _blob_text(root: Path, entry: dict) -> str:
    return git(root, "cat-file", "blob", entry["oid"]).decode("utf-8", errors="replace")


def _link_anchors(root: Path, path: str, index: LinkIndex) -> set[str]:
    if path not in index.anchors:
        index.anchors[path] = _anchors(_blob_text(root, index.entries[path]))
    return index.anchors[path]


def _link_problem(root: Path, raw: str, target: tuple[str, str] | None, index: LinkIndex) -> str | None:
    if target is None:
        return None
    path, fragment = target
    if path in index.opaque or any(parent.as_posix() in index.opaque for parent in PurePosixPath(path).parents):
        return None
    entry = index.entries.get(path)
    if entry is None:
        return None if path in index.directories else f"missing local link target {raw!r}"
    if not fragment or PurePosixPath(path).suffix.lower() not in MARKDOWN_SUFFIXES:
        return None
    if fragment not in _link_anchors(root, path, index):
        return f"missing Markdown anchor in {raw!r}"
    return None


def _markdown_problems(root: Path, source: str, index: LinkIndex):
    for number, raw in _destinations(_blob_text(root, index.entries[source])):
        target = _local_destination(raw, source)
        problem = _link_problem(root, raw, target, index)
        if problem:
            yield target, f"{source}:{number}: {problem}"


def _markdown_findings(root: Path, source: str, index: LinkIndex, previous: LinkIndex | None):
    existing = None
    for target, finding in _markdown_problems(root, source, index):
        # Only parse the old source when the candidate actually has a broken link.
        if existing is None:
            existing = set()
            if previous and source in previous.entries and source not in previous.opaque:
                existing = {key for key, _ in _markdown_problems(root, source, previous)}
        if target not in existing:
            yield finding


def _checkable_paths(paths: list[str], entries: dict[str, dict]) -> list[str]:
    return [path for path in paths if path in entries and entries[path]["mode"] in REGULAR_MODES
            and PurePosixPath(path).suffix.lower() in MARKDOWN_SUFFIXES]


def _link_index(snapshot: list[dict]) -> LinkIndex:
    entries = {entry["path"]: entry for entry in snapshot if entry["stage"] == 0}
    opaque = {path for path, entry in entries.items() if entry["mode"] not in REGULAR_MODES}
    directories = {parent.as_posix() for path in entries for parent in PurePosixPath(path).parents}
    return LinkIndex(entries, directories, opaque, {})


def _changed_link_targets(root: Path, paths: list[str], previous: LinkIndex, index: LinkIndex) -> set[str]:
    targets = previous.directories - index.directories
    for path in _checkable_paths(paths, previous.entries):
        if path not in index.entries or (
            path not in index.opaque and _link_anchors(root, path, previous) - _link_anchors(root, path, index)
        ):
            targets.add(path)
    return targets


def _incoming_findings(root: Path, source: str, targets: set[str], previous: LinkIndex, index: LinkIndex,
                       exposed: set[str]):
    for number, raw in _destinations(_blob_text(root, index.entries[source])):
        target = _local_destination(raw, source)
        if target is None:
            continue
        if target[0] not in targets and not (
            exposed and any(parent.as_posix() in exposed for parent in PurePosixPath(target[0]).parents)
        ):
            continue
        problem = _link_problem(root, raw, target, index)
        if problem and _link_problem(root, raw, target, previous) is None:
            yield f"{source}:{number}: {problem}"


def check_links(root: Path, candidate: Candidate, *, new_only: bool = True) -> dict:
    """Check relative Markdown links in already captured Git objects.

    By default, ignore broken destinations already broken in the same source
    at the base. With new_only=False use the standalone check's strict scope.
    No snapshot, callback or recheck of the live index is performed here.
    """
    if not new_only and not candidate.paths:
        return {"status": "skipped", "diagnostics": ["No documentation or agent guidance changes."],
                "review": None}
    index = _link_index(candidate.entries)
    markdown = _checkable_paths(candidate.paths, index.entries)
    previous = _link_index(_entries(root, "ls-tree", "-r", "-z", candidate.base)) if candidate.base else None
    targets = _changed_link_targets(root, candidate.paths, previous, index) if previous is not None else set()
    exposed = set()
    if new_only and previous is not None:
        # Links can point outside the paths selected for documentation review.
        targets.update(previous.entries.keys() - index.entries.keys())
        # A former symlink or submodule can now be checked without following it.
        exposed = previous.opaque - index.opaque
        targets.update(exposed)
    if not markdown and not targets:
        return {"status": "skipped", "diagnostics": ["No remaining changed Markdown files to check."],
                "review": None}
    findings = [finding for source in markdown
                for finding in _markdown_findings(root, source, index, previous if new_only else None)]
    if targets and previous is not None:
        other_paths = sorted(index.entries.keys() - set(markdown))
        unchanged = [path for path in _checkable_paths(other_paths, index.entries)
                     if path in previous.entries and index.entries[path]["oid"] == previous.entries[path]["oid"]]
        for source in unchanged:
            findings.extend(_incoming_findings(root, source, targets, previous, index, exposed))
    return {"status": "fail" if findings else "pass", "diagnostics": findings, "review": None}


def _evaluate(root: Path, candidate: Candidate, identity: str, evaluate, evaluate_candidate) -> dict:
    if evaluate is None and evaluate_candidate is None:
        return check_links(root, candidate, new_only=False)
    with tempfile.TemporaryDirectory(prefix="agile-doc-check-") as temporary:
        snapshot = Path(temporary)
        materialize(root, snapshot, candidate.entries)
        if evaluate_candidate is not None:
            return evaluate_candidate(snapshot, candidate, identity)
        return evaluate(snapshot, candidate.entries, candidate.paths, identity,
                        candidate.delta.decode("utf-8", errors="replace"))


def _scope(base_sha: str | None, head_sha: str | None) -> str:
    return "outgoing" if base_sha is not None or head_sha is not None else "staged"


def _check_candidate(root: Path, result: dict, base_sha: str | None, head_sha: str | None,
                     evaluate, evaluate_candidate) -> None:
    if evaluate is not None and evaluate_candidate is not None:
        raise ValueError("Choose either evaluate or evaluate_candidate")
    composed = evaluate_candidate is not None
    if evaluate is not None:
        # The legacy callback only runs if documentation paths were selected.
        candidate = _capture_candidate(root, base_sha, head_sha, need_delta=bool)
    else:
        candidate = capture_candidate(root, base_sha, head_sha, include_delta=composed)
    identity = index_identity(candidate.entries)
    result.update(index_identity=identity, changed_paths=candidate.paths)
    if candidate.paths or composed:
        if head_sha is None and candidate.paths:
            validate_entries(candidate.entries)
        review = _evaluate(root, candidate, identity, evaluate, evaluate_candidate)
    else:
        scope = _scope(base_sha, head_sha)
        review = {"status": "skipped", "diagnostics": [f"No {scope} documentation or agent guidance changes."],
                  "review": None}
    if head_sha is None:
        _verify_index(root, candidate, identity, check_head=composed or base_sha is None)
    status = review["status"]
    if status not in {"pass", "fail", "skipped"}:
        raise ValueError(f"Unexpected documentation verdict: {status!r}")
    result.update(status=status, diagnostics=review["diagnostics"], review=review.get("review"))


def check(root: Path, *, base_sha: str | None = None, head_sha: str | None = None,
          evaluate=None, evaluate_candidate=None) -> dict:
    """Review the index or exact commit against a comparison, returning findings and input identity.

    evaluate receives the snapshot path, entries, changed paths, identity and decoded diff.
    Alternatively, evaluate_candidate receives the snapshot path, Candidate and identity,
    even when candidate.paths is empty. Either callback replaces the default link check
    and supplies status, diagnostics and optional review fields.
    This command never writes to the original working tree or index.
    """
    result = {"status": "fail", "diagnostics": [], "changed_paths": [], "index_identity": None, "review": None}
    try:
        _check_candidate(root.resolve(), result, base_sha, head_sha, evaluate, evaluate_candidate)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        scope = _scope(base_sha, head_sha)
        retry = "retry the push" if scope == "outgoing" else "rerun the staged check"
        result["diagnostics"].append(f"{scope.capitalize()} documentation review failed: {error}. "
                                     f"Correct the issue and {retry}.")
    return result


def _symlink_ancestor(path: Path) -> bool:
    return any(part.is_symlink() for part in (path, *path.parents))


def _hook_text(git_dir: Path) -> bytes:
    python = shlex.quote(sys.executable)
    checker = shlex.quote(str(Path(__file__).resolve()))
    opted_in = shlex.quote(str(git_dir))
    return (
        f'#!/bin/sh\n{HOOK_MARKER}\n'
        'current_git_dir=$(git rev-parse --absolute-git-dir) || exit 1\n'
        f'[ "$current_git_dir" = {opted_in} ] || exit 0\n'
        f'exec {python} {checker} pre-push -- "$@"\n'
    ).encode("utf-8")


def _hook_status(hook: Path, git_dir: Path) -> str:
    if _symlink_ancestor(hook):
        return "existing"
    if not hook.exists():
        return "absent"
    if not hook.is_file() or not os.access(hook, os.X_OK):
        return "existing"
    return "managed" if hook.read_bytes() == _hook_text(git_dir) else "existing"


def _configured_hook_path(root: Path) -> bool:
    result = _git_process(root, "config", "--get", "core.hooksPath")
    if result.returncode == 1:
        return False
    _git_output(result)
    return True


def _worktree_count(root: Path) -> int:
    return sum(field.startswith(b"worktree ") for field in git(root, "worktree", "list", "--porcelain", "-z").split(b"\0"))


def _installable_path(root: Path, git_dir: Path) -> Path:
    hook = _git_path(root, "--git-path", "hooks/pre-push")
    if _configured_hook_path(root):
        raise ValueError("A custom core.hooksPath is configured; preserve it and add the checker to its existing hook")
    if (_symlink_ancestor(hook) or _symlink_ancestor(root / ".git")
            or hook != git_dir / "hooks/pre-push" or _worktree_count(root) != 1):
        raise ValueError("The effective pre-push hook directory is shared or symlinked; integrate the checker manually")
    return hook


def _install_hook_file(hook: Path, git_dir: Path) -> None:
    hook.parent.mkdir(exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".agile-doc-check-", dir=hook.parent)
    path = Path(temporary)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(_hook_text(git_dir))
        path.chmod(0o755)
        try:
            os.link(path, hook)
        except FileExistsError:
            if _hook_status(hook, git_dir) != "managed":
                raise ValueError("An existing pre-push hook is present; preserve it and integrate the checker manually")
    finally:
        path.unlink()


def _install(root: Path) -> dict:
    git_dir = _git_path(root, "--absolute-git-dir")
    hook = _installable_path(root, git_dir)
    existing = _hook_status(hook, git_dir)
    if existing == "existing":
        raise ValueError("An existing pre-push hook is present; preserve it and integrate the checker manually")
    if existing == "absent":
        _install_hook_file(hook, git_dir)
    return {"status": "pass", "hook": "managed", "path": str(hook), "diagnostics": []}


def _marker(root: Path) -> Path:
    return _git_path(root, "--absolute-git-dir") / OFFER_MARKER


def _mark_offered(root: Path) -> dict:
    marker = _marker(root)
    if _symlink_ancestor(marker):
        raise ValueError("The documentation offer marker must use regular Git worktree metadata")
    try:
        with marker.open("x", encoding="utf-8"):
            pass
    except FileExistsError:
        if marker.is_symlink() or not marker.is_file():
            raise ValueError("The documentation offer marker must use a regular file") from None
    return {"status": "pass", "offered": True, "diagnostics": []}


def _can_install(root: Path, git_dir: Path, hook_status: str) -> bool:
    if hook_status != "absent":
        return False
    try:
        _installable_path(root, git_dir)
    except ValueError:
        return False
    return True


def _status(root: Path, base_sha: str | None, head_sha: str | None) -> dict:
    candidate = capture_candidate(root, base_sha, head_sha)
    hook = _git_path(root, "--git-path", "hooks/pre-push")
    marker = _marker(root)
    hook_status = _hook_status(hook, marker.parent)
    entries = {entry["path"]: entry for entry in candidate.entries if entry["stage"] == 0}
    return {"status": "pass", "hook": hook_status, "can_install": _can_install(root, marker.parent, hook_status),
            "offered": marker.is_file() and not marker.is_symlink(), "changed_paths": candidate.paths,
            "checkable_paths": _checkable_paths(candidate.paths, entries), "diagnostics": []}


def _updated_revisions(line: str) -> tuple[str | None, str | None]:
    fields = line.split()
    if len(fields) != 4 or not all(OBJECT_NAME.fullmatch(value) for value in (fields[1], fields[3])):
        raise ValueError("Invalid Git pre-push ref update; expected two full object identifiers")
    _, head, _, base = fields
    return base if base.strip("0") else None, head if head.strip("0") and head != base else None


def _pre_push(root: Path, updates) -> int:
    for line in updates:
        base, head = _updated_revisions(line)
        if head is None:
            continue
        result = check(root, base_sha=base, head_sha=head)
        if result["status"] == "fail":
            for diagnostic in result["diagnostics"]:
                print(diagnostic, file=sys.stderr)
            return 1
    return 0


def _arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check local Markdown links in a Git candidate.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "status"):
        operation = commands.add_parser(name)
        operation.add_argument("--base", help="Compare with this commit. Without a base, an explicit head is checked in full.")
        operation.add_argument("--head", help="Inspect this commit instead of the staged index.")
    commands.add_parser("mark-offered", help="Record that this worktree received the checker offer.")
    commands.add_parser("install", help="Enable the checker in an available private Git pre-push hook.")
    hook = commands.add_parser("pre-push", help="Check the outgoing refs advertised by Git on standard input.")
    hook.add_argument("remote")
    hook.add_argument("remote_url")
    return parser.parse_args(argv)


def _run_cli(root: Path, arguments: argparse.Namespace) -> dict:
    if arguments.command == "check":
        return check(root, base_sha=arguments.base, head_sha=arguments.head)
    if arguments.command == "status":
        return _status(root, arguments.base, arguments.head)
    if arguments.command == "mark-offered":
        return _mark_offered(root)
    return _install(root)


def main(argv: list[str] | None = None) -> int:
    arguments = _arguments(argv)
    try:
        root = Path(os.fsdecode(git(Path.cwd(), "rev-parse", "--show-toplevel")).removesuffix("\n")).resolve()
        if arguments.command == "pre-push":
            return _pre_push(root, sys.stdin)
        result = _run_cli(root, arguments)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        if arguments.command == "pre-push":
            print(error, file=sys.stderr)
            return 1
        result = {"status": "fail", "diagnostics": [str(error)]}
    print(json.dumps(result, indent=2))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
