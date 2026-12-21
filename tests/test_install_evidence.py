"""Check the local evidence installer without contacting a repository host."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


INSTALLER = (
    Path(__file__).resolve().parents[1] / "skills/agile-workflow/scripts/install_evidence.py"
)
VALIDATOR_BYTES = b'raise SystemExit("The installer must check the digest without running this file.")\n'
MANIFEST = "engineering/evidence-integration.json"
APPROVED_CAPABILITY_SOURCE = "synthetic-authority/SYNTHETIC_PRIVATE_CAPABILITY_SOURCE"


class InstallEvidenceTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="install-evidence-test-")
        self.addCleanup(workspace.cleanup)
        self.workspace = Path(workspace.name)
        self.project = self.workspace / "project"
        self.project.mkdir()
        scripts = self.workspace / "plugin" / "scripts"
        scripts.mkdir(parents=True)
        self.installer = scripts / INSTALLER.name
        if INSTALLER.is_file():
            shutil.copyfile(INSTALLER, self.installer)
        self.validator = scripts / "evidence_policy.py"
        self.validator.write_bytes(VALIDATOR_BYTES)
        self.configuration = self.workspace / "configuration.json"
        self.manifest = self.project / MANIFEST

    def config(self, host="github", **operations):
        return {
            "v": 1,
            "project": "lighthouse",
            "checkout": str(self.project.resolve()),
            "host": host,
            "validator_sha256": hashlib.sha256(VALIDATOR_BYTES).hexdigest(),
            "operations": {
                operation: {
                    "mechanism": mechanism,
                    "capability": {"source": APPROVED_CAPABILITY_SOURCE, "verified": True},
                }
                for operation, mechanism in operations.items()
            },
        }

    def expected_manifest(self, configuration):
        return {
            "v": configuration["v"],
            "project": configuration["project"],
            "host": configuration["host"],
            "validator_sha256": configuration["validator_sha256"],
            "operations": {
                action: {"mechanism": operation["mechanism"], "capability": {"verified": True}}
                for action, operation in configuration["operations"].items()
            },
        }

    def run_installer(self, command, configuration, status, exit_code, *, private_markers=()):
        config_bytes = json.dumps(configuration, separators=(",", ":")).encode("utf-8")
        self.configuration.write_bytes(config_bytes)
        result = subprocess.run(
            [
                sys.executable, "-B", str(self.installer), command,
                "--project-root", str(self.project), "--configuration", str(self.configuration),
            ],
            cwd=self.workspace,
            capture_output=True,
            text=True,
            timeout=10,
        )
        for marker in (APPROVED_CAPABILITY_SOURCE, *private_markers):
            self.assertNotIn(marker, result.stdout + result.stderr)
        self.assertEqual(config_bytes, self.configuration.read_bytes())
        self.assertEqual(exit_code, result.returncode, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(status, report["status"])
        self.assertIsInstance(report["changes"], list)
        self.assertIsInstance(report["issues"], list)
        return report

    def assert_issue(self, report):
        self.assertTrue(report["issues"], report)
        self.assertIn("code", report["issues"][0])
        self.assertNotEqual("", report["issues"][0]["code"])

    def write_project_file(self, relative, contents):
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)
        return path

    def project_files(self):
        return {
            path.relative_to(self.project).as_posix(): (path.read_bytes(), path.stat().st_mode)
            for path in self.project.rglob("*")
            if path.is_file()
        }

    def test_plan_apply_and_verify_install_only_the_local_manifest(self):
        configuration = self.config(merge="repository")

        planned = self.run_installer("plan", configuration, "ready", 0)
        self.assertEqual([MANIFEST], planned["changes"])
        self.assertEqual([], planned["issues"])
        self.assertEqual([], list(self.project.iterdir()))

        missing = self.run_installer("verify", configuration, "blocked", 1)
        self.assert_issue(missing)
        self.assertEqual([], list(self.project.iterdir()))

        applied = self.run_installer("apply", configuration, "applied", 0)
        self.assertEqual([MANIFEST], applied["changes"])
        self.assertEqual([], applied["issues"])
        self.assertEqual(self.expected_manifest(configuration), json.loads(self.manifest.read_bytes()))
        installed_files = self.project_files()
        self.assertEqual({MANIFEST}, set(installed_files))
        os.utime(self.manifest, ns=(1_000_000_000, 1_000_000_000))
        installed_mtime = self.manifest.stat().st_mtime_ns

        planned = self.run_installer("plan", configuration, "ready", 0)
        reapplied = self.run_installer("apply", configuration, "applied", 0)
        verified = self.run_installer("verify", configuration, "verified", 0)
        for report in (planned, reapplied, verified):
            self.assertEqual([], report["changes"])
            self.assertEqual([], report["issues"])
        self.assertEqual(installed_files, self.project_files())
        self.assertEqual(installed_mtime, self.manifest.stat().st_mtime_ns)
        self.assertEqual(VALIDATOR_BYTES, self.validator.read_bytes())

    def test_existing_gitlab_project_keeps_stronger_controls_and_active_policy(self):
        configuration = self.config("gitlab", merge="repository", publish="release_job")
        self.write_project_file(".gitlab-ci.yml", b"release:\n  when: manual\n")
        self.write_project_file(".git/hooks/pre-push", b"#!/bin/sh\nexit 1\n").chmod(0o700)
        self.write_project_file("engineering/evidence-policy.json", b'{"activation":"existing"}\n')
        existing_files = self.project_files()

        self.run_installer("apply", configuration, "applied", 0)
        self.run_installer("verify", configuration, "verified", 0)

        installed_files = self.project_files()
        self.assertEqual(self.expected_manifest(configuration), json.loads(installed_files.pop(MANIFEST)[0]))
        self.assertEqual(existing_files, installed_files)

    def test_self_hosted_setup_can_select_deployment_and_cooperating_workflow(self):
        configuration = self.config("self-hosted", deploy="deployment", merge="workflow")

        self.run_installer("apply", configuration, "applied", 0)
        self.run_installer("verify", configuration, "verified", 0)

        self.assertEqual(self.expected_manifest(configuration), json.loads(self.manifest.read_bytes()))
        self.assertEqual({MANIFEST}, set(self.project_files()))

    def test_unverified_or_missing_selected_capability_prevents_installation(self):
        for remove_capability in (False, True):
            with self.subTest(remove_capability=remove_capability):
                configuration = self.config(merge="repository", publish="release_job")
                capability = configuration["operations"]["publish"]
                if remove_capability:
                    del capability["capability"]
                else:
                    capability["capability"]["verified"] = False

                for command in ("plan", "apply", "verify"):
                    with self.subTest(command=command):
                        blocked = self.run_installer(command, configuration, "blocked", 1)
                        self.assert_issue(blocked)
                        self.assertEqual([], blocked["changes"])
                self.assertEqual([], list(self.project.iterdir()))

    def test_endpoint_cannot_use_a_different_endpoints_mechanism(self):
        configuration = self.config(merge="release_job")

        blocked = self.run_installer("apply", configuration, "blocked", 1)

        self.assert_issue(blocked)
        self.assertEqual([], list(self.project.iterdir()))

    def test_apply_checks_the_exact_sibling_validator_bytes_before_writing(self):
        configuration = self.config(merge="repository")
        self.validator.write_bytes(VALIDATOR_BYTES + b"\n")

        blocked = self.run_installer("apply", configuration, "blocked", 1)

        self.assert_issue(blocked)
        self.assertEqual([], list(self.project.iterdir()))
        self.assertEqual(VALIDATOR_BYTES + b"\n", self.validator.read_bytes())

    def test_different_existing_manifest_is_preserved(self):
        configuration = self.config(merge="repository")
        previous = self.config(publish="release_job")
        self.write_project_file(MANIFEST, json.dumps(self.expected_manifest(previous)).encode("utf-8"))
        existing_files = self.project_files()

        for command in ("plan", "apply", "verify"):
            with self.subTest(command=command):
                blocked = self.run_installer(command, configuration, "blocked", 1)
                self.assert_issue(blocked)
                self.assertEqual([], blocked["changes"])
                self.assertEqual(existing_files, self.project_files())

    def test_symlinked_parent_cannot_install_outside_project(self):
        outside = self.workspace / "outside"
        outside.mkdir()
        parent = self.manifest.parent
        parent.symlink_to(outside, target_is_directory=True)

        blocked = self.run_installer("apply", self.config(merge="repository"), "blocked", 1)

        self.assert_issue(blocked)
        self.assertTrue(parent.is_symlink())
        self.assertEqual([], list(outside.iterdir()))

    def test_symlinked_manifest_cannot_satisfy_verify_or_apply(self):
        configuration = self.config(merge="repository")
        outside = self.workspace / "outside.json"
        previous = json.dumps(self.expected_manifest(configuration)).encode("utf-8")
        outside.write_bytes(previous)
        self.manifest.parent.mkdir()
        self.manifest.symlink_to(outside)

        for command in ("apply", "verify"):
            with self.subTest(command=command):
                blocked = self.run_installer(command, configuration, "blocked", 1)
                self.assert_issue(blocked)
                self.assertTrue(self.manifest.is_symlink())
                self.assertEqual(previous, outside.read_bytes())

    def test_unsupported_host_is_invalid_without_echoing_unapproved_values(self):
        configuration = self.config("SYNTHETIC_PRIVATE_INVALID_HOST", merge="repository")

        result = self.run_installer(
            "apply", configuration, "invalid", 2, private_markers=[configuration["host"]]
        )

        self.assert_issue(result)
        self.assertEqual([], list(self.project.iterdir()))

    def test_review_regression_missing_checkout_binding_cannot_install(self):
        configuration = self.config(merge="repository")
        del configuration["checkout"]

        result = self.run_installer("apply", configuration, "invalid", 2)

        self.assert_issue(result)
        self.assertEqual([], list(self.project.iterdir()))

    def test_review_regression_trusted_checkout_binding_refuses_another_root(self):
        allowed = self.project
        configuration = self.config(merge="repository")
        wrong_root = self.workspace / "another-project"
        wrong_root.mkdir()
        self.project = wrong_root

        for command in ("plan", "apply", "verify"):
            with self.subTest(command=command):
                result = self.run_installer(command, configuration, "blocked", 1)
                self.assert_issue(result)
                self.assertEqual([], result["changes"])
                self.assertEqual([], list(wrong_root.iterdir()))
                self.assertEqual([], list(allowed.iterdir()))

    def test_review_regression_manifest_excludes_checkout_and_raw_capability_source(self):
        configuration = self.config(merge="repository")
        self.run_installer("apply", configuration, "applied", 0)

        manifest_bytes = self.manifest.read_bytes()
        self.assertEqual(self.expected_manifest(configuration), json.loads(manifest_bytes))
        self.assertNotIn(APPROVED_CAPABILITY_SOURCE.encode(), manifest_bytes)
        self.assertNotIn(configuration["checkout"].encode(), manifest_bytes)

        replacement = "another-authority/SYNTHETIC_PRIVATE_CAPABILITY_REFRESH"
        configuration["operations"]["merge"]["capability"]["source"] = replacement
        result = self.run_installer("verify", configuration, "verified", 0, private_markers=[replacement])

        self.assertEqual([], result["changes"])
        self.assertEqual(manifest_bytes, self.manifest.read_bytes())


if __name__ == "__main__":
    unittest.main()
