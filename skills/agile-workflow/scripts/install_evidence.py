"""Plan, install, and verify advisory local evidence integration settings."""

import argparse
from contextlib import ExitStack, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat


ENGINEERING = "engineering"
MANIFEST_NAME = "evidence-integration.json"
MANIFEST_PATH = f"{ENGINEERING}/{MANIFEST_NAME}"
MAX_DOCUMENT_BYTES = 1024 * 1024
HOSTS = {"github", "gitlab", "self-hosted"}
MECHANISMS = {
    "merge": ("workflow", "repository"),
    "publish": ("workflow", "release_job"),
    "deploy": ("workflow", "deployment"),
}


class SetupIssue(Exception):
    def __init__(self, status, code, remedy, *, operation=None):
        super().__init__(code)
        self.status = status
        self.detail = {"code": code, "owner": "project maintainer", "remedy": remedy}
        if operation is not None:
            self.detail["operation"] = operation


class InstallerParser(argparse.ArgumentParser):
    def error(self, message):
        raise SetupIssue("invalid", "invalid_arguments", "See --help for the supported commands and options.")


def report(status, *, changes=(), issues=()):
    print(json.dumps({
        "status": status,
        "advisory": True,
        "changes": list(changes),
        "issues": list(issues),
    }, sort_keys=True))
    return {"blocked": 1, "invalid": 2}.get(status, 0)


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def read_document(stream):
    data = stream.read(MAX_DOCUMENT_BYTES + 1)
    if len(data) > MAX_DOCUMENT_BYTES:
        raise ValueError("JSON document exceeds the size limit")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields)


def is_identifier(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def validate_operation(operation, selection):
    if not isinstance(selection, dict) or selection.keys() - {"mechanism", "capability"}:
        raise SetupIssue("invalid", "invalid_operation", "Supply the mechanism and capability readback.",
                         operation=operation)
    if selection.get("mechanism") not in MECHANISMS[operation]:
        raise SetupIssue("blocked", "unsupported_mechanism", "Select a mechanism for this operation.",
                         operation=operation)

    capability = selection.get("capability")
    if (not isinstance(capability, dict) or capability.keys() != {"source", "verified"}
            or capability["verified"] is not True or not is_identifier(capability["source"])):
        raise SetupIssue("blocked", "unverified_capability", "Obtain verified readback from the trusted source.",
                         operation=operation)


def validate_configuration(configuration):
    fields = {"v", "project", "checkout", "host", "validator_sha256", "operations"}
    if not isinstance(configuration, dict) or configuration.keys() != fields:
        raise SetupIssue("invalid", "invalid_configuration", "Supply a version 1 readback document.")
    if type(configuration["v"]) is not int or configuration["v"] != 1:
        raise SetupIssue("invalid", "unsupported_version", "Supply version 1 of the readback format.")
    host = configuration["host"]
    if not isinstance(host, str) or host not in HOSTS:
        raise SetupIssue("invalid", "unsupported_host", "Select github, gitlab, or self-hosted.")
    if not is_identifier(configuration["project"]):
        raise SetupIssue("invalid", "invalid_project", "Supply a project label approved for the manifest audience.")
    digest = configuration["validator_sha256"]
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise SetupIssue("invalid", "invalid_validator_digest", "Supply the approved SHA-256 in lowercase hex.")

    operations = configuration["operations"]
    if not isinstance(operations, dict) or not operations or operations.keys() - MECHANISMS.keys():
        raise SetupIssue("invalid", "invalid_operations", "Select one or more of merge, publish, and deploy.")
    for operation in sorted(operations):
        validate_operation(operation, operations[operation])


def check_checkout(checkout, project):
    remedy = "Supply the canonical absolute checkout path in the trusted readback."
    if not is_identifier(checkout) or not os.path.isabs(checkout):
        raise SetupIssue("invalid", "invalid_checkout", remedy)
    try:
        if str(Path(checkout).resolve(strict=True)) != checkout:
            raise SetupIssue("invalid", "invalid_checkout", remedy)
        expected = os.stat(checkout, follow_symlinks=False)
    except (OSError, RuntimeError):
        raise SetupIssue("blocked", "unavailable_checkout", "Restore access to the approved checkout.") from None
    if not os.path.samestat(expected, os.fstat(project)):
        raise SetupIssue("blocked", "checkout_mismatch", "Select the checkout authorized by the administrator.")


def local_manifest(configuration):
    # Keep the checkout and capability sources in the external readback.
    return {
        "v": configuration["v"],
        "project": configuration["project"],
        "host": configuration["host"],
        "validator_sha256": configuration["validator_sha256"],
        "operations": {
            action: {"mechanism": selection["mechanism"], "capability": {"verified": True}}
            for action, selection in configuration["operations"].items()
        },
    }


@contextmanager
def open_directory(path, *, dir_fd=None):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dir_fd)
    try:
        yield descriptor
    finally:
        os.close(descriptor)


@contextmanager
def open_regular_file(name, directory, *, single_link=False):
    before = os.stat(name, dir_fd=directory, follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("expected a regular file")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=directory), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
            raise ValueError("file changed during open")
        if single_link and opened.st_nlink != 1:
            raise ValueError("expected an input with a single link")
        yield stream


def within_project(directory, project):
    project_stat = os.fstat(project)
    current = os.dup(directory)
    try:
        while True:
            current_stat = os.fstat(current)
            if os.path.samestat(project_stat, current_stat):
                return True
            with open_directory("..", dir_fd=current) as parent:
                if os.path.samestat(current_stat, os.fstat(parent)):
                    return False
                next_directory = os.dup(parent)
            os.close(current)
            current = next_directory
    finally:
        os.close(current)


def read_configuration(path, project):
    try:
        # Resolve the caller-selected parent and check its opened directory identity.
        with open_directory(path.parent.resolve(strict=True)) as directory:
            if within_project(directory, project):
                raise SetupIssue("blocked", "project_local_readback",
                                 "Supply a trusted capability readback file outside the project.")
            with open_regular_file(path.name, directory, single_link=True) as stream:
                configuration = read_document(stream)
    except (ValueError, RecursionError):
        raise SetupIssue("invalid", "invalid_readback", "Supply a regular UTF-8 JSON readback file.") from None
    except (OSError, RuntimeError):
        raise SetupIssue("blocked", "unavailable_readback", "Provide access to the external readback file.") from None

    validate_configuration(configuration)
    check_checkout(configuration["checkout"], project)
    return configuration


def check_validator(expected_digest):
    digest = hashlib.sha256()
    try:
        with open_directory(Path(__file__).resolve().parent) as directory:
            with open_regular_file("evidence_policy.py", directory) as stream:
                for chunk in iter(lambda: stream.read(65536), b""):
                    digest.update(chunk)
    except (OSError, ValueError, RuntimeError):
        raise SetupIssue("blocked", "unavailable_validator", "Restore the approved sibling validator.") from None
    if digest.hexdigest() != expected_digest:
        raise SetupIssue("blocked", "validator_digest_mismatch", "Restore the exact approved validator bytes.")


def manifest_matches(directory, manifest):
    try:
        with open_regular_file(MANIFEST_NAME, directory) as stream:
            installed = read_document(stream)
        # Compare JSON types strictly. Python treats true, 1 and 1.0 as equal.
        matches = json.dumps(installed, sort_keys=True) == json.dumps(manifest, sort_keys=True)
    except FileNotFoundError:
        return False
    except (OSError, ValueError, RecursionError):
        raise SetupIssue("blocked", "unsafe_manifest",
                         "Inspect the existing manifest at the fixed project location.") from None
    if not matches:
        raise SetupIssue("blocked", "manifest_conflict", "Reconcile the existing manifest with the trusted readback.")
    return True


def check_project_directory(project, directory):
    current = os.stat(ENGINEERING, dir_fd=project, follow_symlinks=False)
    if not os.path.samestat(current, os.fstat(directory)):
        raise SetupIssue("blocked", "project_directory_changed", "Stabilize the engineering directory and retry.")


def publish_manifest(project, directory, data):
    temporary_name = f".{MANIFEST_NAME}.{secrets.token_hex(16)}"
    check_project_directory(project, directory)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    descriptor = os.open(temporary_name, flags, 0o600, dir_fd=directory)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        check_project_directory(project, directory)
        # Publish the completed file with an atomic no-overwrite operation.
        os.link(temporary_name, MANIFEST_NAME, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
    except FileExistsError:
        return False
    finally:
        os.unlink(temporary_name, dir_fd=directory)
    return True


def inspect_manifest(command, project, manifest):
    with ExitStack() as stack:
        try:
            directory = stack.enter_context(open_directory(ENGINEERING, dir_fd=project))
        except FileNotFoundError:
            directory = None
        if directory is not None and manifest_matches(directory, manifest):
            check_project_directory(project, directory)
            return ()
        if command == "verify":
            raise SetupIssue("blocked", "manifest_missing", "Apply the reviewed local integration settings.")

        data = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        if len(data) > MAX_DOCUMENT_BYTES:
            raise SetupIssue("invalid", "manifest_too_large", "Use shorter project or readback identifiers.")
        if command == "plan":
            return (MANIFEST_PATH,)

        if directory is None:
            try:
                os.mkdir(ENGINEERING, dir_fd=project)
            except FileExistsError:
                pass
            directory = stack.enter_context(open_directory(ENGINEERING, dir_fd=project))
        created = publish_manifest(project, directory, data)
        if not manifest_matches(directory, manifest):
            raise SetupIssue("blocked", "manifest_missing", "Inspect the local installation and retry.")
        check_project_directory(project, directory)
        return (MANIFEST_PATH,) if created else ()


def main():
    parser = InstallerParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=("plan", "apply", "verify"))
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--configuration", required=True, type=Path,
                        help="External readback file supplied by the project's trusted administrator.")
    try:
        args = parser.parse_args()
        required_dir_fd = {os.open, os.stat, os.mkdir, os.link, os.unlink}
        if (not required_dir_fd <= os.supports_dir_fd
                or not {os.stat, os.link} <= os.supports_follow_symlinks
                or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY")):
            raise SetupIssue("blocked", "unsupported_filesystem_operations",
                             "Use a platform with directory-relative file operations and symlink protection.")
        with open_directory(args.project_root) as project:
            configuration = read_configuration(args.configuration, project)
            check_validator(configuration["validator_sha256"])
            changes = inspect_manifest(args.command, project, local_manifest(configuration))
    except SetupIssue as issue:
        return report(issue.status, issues=(issue.detail,))
    except (OSError, ValueError, NotImplementedError):
        issue = SetupIssue("blocked", "project_access", "Check local paths, permissions, and filesystem support.")
        return report(issue.status, issues=(issue.detail,))

    return report({"plan": "ready", "apply": "applied", "verify": "verified"}[args.command], changes=changes)


if __name__ == "__main__":
    raise SystemExit(main())
