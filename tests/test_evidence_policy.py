"""Check evidence policy decisions through the read-only CLI on synthetic snapshots."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = (
    Path(__file__).resolve().parents[1] / "skills/agile-workflow/scripts/evidence_policy.py"
)
SHARED_SNAPSHOT = Path(__file__).parent / "fixtures/evidence_policy/shared-only.json"


def read_snapshot():
    return json.loads(SHARED_SNAPSHOT.read_text(encoding="utf-8"))


def add_layer(snapshot, policy, action, obligation, **rule_fields):
    snapshot["policies"].append(
        {
            "id": policy,
            "revision": f"{policy}-1",
            "digest": "sha256:" + {"project": "2", "corporate": "3"}[policy] * 64,
            "settings": {},
            "rules": [{"require": {action: [obligation]}, **rule_fields}],
        }
    )


def observation(snapshot, policy, obligation, kind, event_id, **fields):
    return {
        "id": event_id,
        "source": f"synthetic-provider/{event_id}",
        "policy": policy,
        "revision": f"{policy}-1",
        "obligation": obligation,
        "part": "retry",
        "project": snapshot["project"],
        "work": snapshot["work"],
        "scope": snapshot["scope"],
        "candidate": snapshot["candidate"],
        "target": snapshot["target"],
        "kind": kind,
        "status": "satisfied",
        "at": "2030-05-07T11:15:00Z",
        **fields,
    }


def presentation(snapshot, policy, obligation, *proofs, id_="presented-results",
                 at="2030-05-07T11:10:00Z"):
    return observation(
        snapshot, policy, obligation, "presentation", id_, at=at, links=list(proofs),
    )


def exception_snapshot():
    snapshot = read_snapshot()
    obligations = snapshot["policies"][0]["rules"][0]["require"]["present"]
    obligations[0]["exception"] = {
        "role": "risk-owner",
        "actions": ["present"],
        "max_hours": 2,
        "compensation": "platform-smoke",
    }
    obligations.append(
        {"id": "verify-compensation", "activity": "platform-smoke", "kind": "evidence",
         "owner": "test-owner"}
    )
    events = snapshot["history"]["events"]
    events[0]["status"] = "open"
    events.extend(
        [
            observation(snapshot, "shared", "verify-compensation", "evidence", "smoke-test"),
            observation(
                snapshot, "shared", "verify-retry", "exception", "retry-exception",
                principal="risk-maintainer", actor_kind="human", role="risk-owner",
                actions=["present"], at="2030-05-07T11:30:00Z",
                expires_at="2030-05-07T12:00:01Z", risk="high",
                reason="SYNTHETIC_RESTRICTED_EXCEPTION_REASON",
                follow_up="SYNTHETIC_RESTRICTED_FOLLOW_UP",
                links=["smoke-test"],
            ),
        ]
    )
    return snapshot


class EvidencePolicyTests(unittest.TestCase):
    def run_check(self, snapshot, status, exit_code, *, private_markers=(), timeout=10):
        with tempfile.TemporaryDirectory(prefix="evidence-policy-test-") as temp_dir:
            root = Path(temp_dir)
            path = root / "snapshot.json"
            contents = snapshot if isinstance(snapshot, str) else json.dumps(snapshot)
            path.write_text(contents, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(CHECKER), "check", str(path)],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            for marker in private_markers:
                self.assertNotIn(marker, result.stdout + result.stderr)
            self.assertEqual(contents.encode("utf-8"), path.read_bytes())
            self.assertEqual([path], list(root.iterdir()))
            self.assertEqual(exit_code, result.returncode, result.stderr or result.stdout)
            report = json.loads(result.stdout)
            self.assertEqual(1, report["v"])
            self.assertEqual(status, report["status"])
            return report

    def assertRule(self, report, policy, obligation, status, *, evidence=None, code=None):
        matches = [
            rule
            for rule in report["rules"]
            if (rule["policy"], rule["obligation"], rule["part"]) == (policy, obligation, "retry")
        ]
        self.assertEqual(1, len(matches), report)
        rule = matches[0]
        self.assertEqual(f"{policy}-1", rule["revision"])
        self.assertEqual(status, rule["status"])
        if evidence is not None:
            self.assertCountEqual(evidence, rule["evidence"])
        if code is not None:
            self.assertEqual(code, rule["code"])
        return rule

    def test_shared_policy_can_supply_all_rules_without_a_local_layer(self):
        report = self.run_check(read_snapshot(), "eligible", 0)

        self.assertEqual([], report["errors"])
        self.assertEqual(1, len(report["rules"]))
        self.assertRule(report, "shared", "verify-retry", "satisfied", evidence=["retry-test"])

    def test_missing_selected_policy_blocks_an_enrolled_project(self):
        snapshot = read_snapshot()
        snapshot["policies"] = []

        report = self.run_check(snapshot, "blocked", 1)

        self.assertIn("missing_policy", [error["code"] for error in report["errors"]])

    def test_unavailable_selected_policy_blocks_even_with_usable_shared_policy(self):
        snapshot = read_snapshot()
        self.run_check(snapshot, "eligible", 0)
        snapshot["policies"].append(
            {"id": "corporate", "revision": "corporate-1",
             "digest": "sha256:" + "3" * 64, "rules": None}
        )

        report = self.run_check(snapshot, "blocked", 1)

        self.assertIn("missing_policy", [error["code"] for error in report["errors"]])
        self.assertRule(report, "shared", "verify-retry", "satisfied", evidence=["retry-test"])

    def test_known_unenrolled_and_unknown_enrollment_produce_different_outcomes(self):
        snapshot = read_snapshot()
        snapshot["policies"] = []
        snapshot["history"]["events"] = []
        snapshot["enrollment"] = "unenrolled"

        report = self.run_check(snapshot, "unenrolled", 0)

        self.assertEqual([], report["rules"])
        self.assertEqual([], report["errors"])

        snapshot["enrollment"] = "unknown"
        report = self.run_check(snapshot, "blocked", 1)

        self.assertIn("unknown_enrollment", [error["code"] for error in report["errors"]])

    def test_required_project_and_corporate_reviews_accumulate(self):
        snapshot = read_snapshot()
        for policy, obligation, role in (
            ("project", "code-review", "code-reviewer"),
            ("corporate", "security-review", "security-reviewer"),
        ):
            add_layer(
                snapshot, policy, "present",
                {"id": obligation, "activity": obligation, "kind": "review",
                 "owner": role, "role": role},
            )
            snapshot["history"]["events"].append(
                observation(
                    snapshot, policy, obligation, "review", f"{policy}-review",
                    principal=f"{policy}-reviewer", role=role, session=f"{policy}-session",
                )
            )

        report = self.run_check(snapshot, "eligible", 0)

        self.assertEqual(3, len(report["rules"]))
        self.assertRule(report, "shared", "verify-retry", "satisfied")
        self.assertRule(report, "project", "code-review", "satisfied", evidence=["project-review"])
        self.assertRule(report, "corporate", "security-review", "satisfied", evidence=["corporate-review"])

        history = snapshot["history"]
        full_history = history["events"]
        for policy, missing, retained_policy, retained in (
            ("project", "code-review", "corporate", "security-review"),
            ("corporate", "security-review", "project", "code-review"),
        ):
            with self.subTest(missing=missing):
                history["events"] = [event for event in full_history if event["policy"] != policy]
                report = self.run_check(snapshot, "blocked", 1)
                self.assertRule(report, policy, missing, "open", code="missing_evidence")
                self.assertRule(report, retained_policy, retained, "satisfied")

    def test_empty_higher_requirement_cannot_erase_a_lower_obligation(self):
        snapshot = read_snapshot()
        snapshot["history"]["events"] = []
        snapshot["policies"].append(
            {"id": "project", "revision": "project-1", "digest": "sha256:" + "2" * 64,
             "settings": {}, "rules": [{"require": {"present": []}}]}
        )

        report = self.run_check(snapshot, "blocked", 1)

        self.assertRule(report, "shared", "verify-retry", "open", code="missing_evidence")

    def test_stale_clean_review_does_not_cover_the_present_candidate(self):
        snapshot = read_snapshot()
        add_layer(
            snapshot, "project", "present",
            {"id": "code-review", "activity": "code-review", "kind": "review",
             "owner": "code-reviewer", "role": "code-reviewer"},
        )
        review = observation(
            snapshot, "project", "code-review", "review", "clean-review",
            principal="reviewer", role="code-reviewer", session="review-session",
        )
        snapshot["history"]["events"].append(review)

        self.run_check(snapshot, "eligible", 0)
        review["candidate"] = "code-39"
        report = self.run_check(snapshot, "blocked", 1)

        self.assertRule(report, "project", "code-review", "open")
        self.assertRule(report, "shared", "verify-retry", "satisfied")

    def test_only_the_scoped_authenticated_human_event_satisfies_acceptance(self):
        snapshot = read_snapshot()
        snapshot["action"] = "accept"
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept-delivery", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        approval = observation(
            snapshot, "project", "acceptance", "decision", "accepted-export",
            principal="review-owner", actor_kind="human", role="maintainer",
            decision_action="accept", decision_target="code-42", links=["presented-results"],
        )
        events = snapshot["history"]["events"]
        events.extend([presentation(snapshot, "project", "acceptance", "retry-test"), approval])

        report = self.run_check(snapshot, "eligible", 0)
        self.assertRule(report, "project", "acceptance", "satisfied", evidence=["accepted-export"])

        for mutation in (
            {"actor_kind": "agent"},
            {"role": "observer"},
            {"project": "different-project"},
            {"target": "different-destination"},
            {"decision_action": "present"},
            {"decision_target": "code-39"},
        ):
            with self.subTest(mutation=mutation):
                events[-1] = {**approval, **mutation}
                report = self.run_check(snapshot, "blocked", 1)
                self.assertRule(report, "project", "acceptance", "open")

    def test_accepted_delivery_leaves_a_separate_publication_obligation(self):
        snapshot = read_snapshot()
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept-delivery", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        add_layer(
            snapshot, "corporate", "publish",
            {"id": "publication", "activity": "publish-release", "kind": "decision",
             "owner": "release-owner", "role": "release-owner"},
        )
        snapshot["history"]["events"].extend([
            presentation(snapshot, "project", "acceptance", "retry-test"),
            observation(
                snapshot, "project", "acceptance", "decision", "accepted-export",
                principal="review-owner", actor_kind="human", role="maintainer",
                decision_action="accept", decision_target="code-42", links=["presented-results"],
            ),
        ])
        snapshot["action"] = "accept"
        self.run_check(snapshot, "eligible", 0)

        snapshot["action"] = "publish"
        report = self.run_check(snapshot, "blocked", 1)

        self.assertRule(report, "shared", "verify-retry", "satisfied")
        self.assertRule(report, "project", "acceptance", "satisfied")
        self.assertRule(report, "corporate", "publication", "open", code="missing_evidence")

        snapshot["history"]["events"].append(
            observation(
                snapshot, "corporate", "publication", "decision", "approved-release",
                principal="publication-owner", actor_kind="human", role="release-owner",
                decision_action="publish", decision_target="stable",
                at="2030-05-07T11:30:00Z",
            )
        )
        self.run_check(snapshot, "eligible", 0)

    def test_shared_activity_label_does_not_authorize_combining_two_decisions(self):
        snapshot = read_snapshot()
        snapshot["action"] = "publish"
        events = snapshot["history"]["events"]
        for policy, action, target, role in (
            ("project", "accept", "code-42", "maintainer"),
            ("corporate", "publish", "stable", "release-owner"),
        ):
            add_layer(
                snapshot, policy, action,
                {"id": action, "activity": "delivery", "kind": "decision",
                 "owner": role, "role": role},
            )
            links = {}
            if action == "accept":
                events.append(presentation(snapshot, policy, action, "retry-test"))
                links["links"] = ["presented-results"]
            events.append(
                observation(
                    snapshot, policy, action, "decision", f"verified-{action}",
                    principal="delivery-owner", actor_kind="human", role=role,
                    decision_action=action, decision_target=target, **links,
                )
            )

        report = self.run_check(snapshot, "eligible", 0)
        self.assertRule(report, "project", "accept", "satisfied", evidence=["verified-accept"])
        self.assertRule(report, "corporate", "publish", "satisfied", evidence=["verified-publish"])

        snapshot["history"]["id"] = "history-shared-confirmation"
        events[-1]["source"] = events[-2]["source"]

        self.run_check(snapshot, "blocked", 1)

    def test_deployment_checks_its_own_decision_and_protection(self):
        snapshot = read_snapshot()
        snapshot["action"] = "publish"
        snapshot["policies"][0]["rules"][0]["require"]["accept"] = [
            {"id": "acceptance", "activity": "accept", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"}
        ]
        add_layer(
            snapshot, "corporate", "publish",
            {"id": "publication", "activity": "publish-release", "kind": "decision",
             "owner": "release-owner", "role": "release-owner"},
        )
        events = snapshot["history"]["events"]
        events.extend([
            presentation(snapshot, "shared", "acceptance", "retry-test"),
            observation(snapshot, "shared", "acceptance", "decision", "accepted-export",
                        principal="owner", actor_kind="human", role="maintainer",
                        decision_action="accept", decision_target="code-42",
                        links=["presented-results"]),
        ])
        events.append(
            observation(
                snapshot, "corporate", "publication", "decision", "approved-release",
                principal="publication-owner", actor_kind="human", role="release-owner",
                decision_action="publish", decision_target="stable",
            )
        )
        self.run_check(snapshot, "eligible", 0)

        snapshot["action"] = "deploy"
        snapshot["history"]["id"] = "history-deploy"
        add_layer(
            snapshot, "project", "deploy",
            {"id": "deploy-grant", "activity": "deploy-release", "kind": "decision",
             "owner": "deployment-owner", "role": "deployment-owner"},
        )
        snapshot["policies"][-1]["rules"][0]["require"]["deploy"].append(
            {"id": "deploy-proof", "activity": "protected-deployment", "kind": "protection",
             "owner": "deployment-owner"}
        )

        report = self.run_check(snapshot, "blocked", 1)

        self.assertRule(report, "shared", "verify-retry", "satisfied")
        self.assertRule(report, "project", "deploy-grant", "open")
        self.assertRule(report, "project", "deploy-proof", "open")

        events[-1:] = [
            observation(
                snapshot, "project", "deploy-grant", "decision", "approved-deployment",
                principal="deployment-operator", actor_kind="human", role="deployment-owner",
                decision_action="deploy", decision_target="stable",
            ),
            observation(snapshot, "project", "deploy-proof", "protection", "deployment-guard"),
        ]
        report = self.run_check(snapshot, "eligible", 0)

        self.assertRule(report, "shared", "verify-retry", "satisfied")
        self.assertRule(report, "project", "deploy-grant", "satisfied")
        self.assertRule(report, "project", "deploy-proof", "satisfied")

    def test_incomplete_history_blocks_even_if_every_selected_rule_has_evidence(self):
        snapshot = read_snapshot()
        snapshot["history"]["complete"] = False

        report = self.run_check(snapshot, "blocked", 1)

        self.assertIn("incomplete_history", [error["code"] for error in report["errors"]])

    def test_late_finding_blocks_after_an_eligible_result_for_the_same_candidate(self):
        snapshot = read_snapshot()
        add_layer(
            snapshot, "project", "present",
            {"id": "code-review", "activity": "code-review", "kind": "review",
             "owner": "code-reviewer", "role": "code-reviewer"},
        )
        history = snapshot["history"]
        history["events"].append(
            observation(
                snapshot, "project", "code-review", "review", "clean-review",
                principal="first-reviewer", role="code-reviewer", session="first-session",
            )
        )
        earlier = self.run_check(snapshot, "eligible", 0)

        private_locator = "restricted-store/SYNTHETIC_RESTRICTED_FINDING_LOCATOR"
        history["id"] = "history-5"
        history["events"].append(
            observation(
                snapshot, "project", "code-review", "finding", "late-finding",
                finding_type="technical", status="failed", at="2030-05-07T11:30:00Z",
                source=private_locator,
            )
        )
        blocked = self.run_check(snapshot, "blocked", 1, private_markers=[private_locator])

        self.assertEqual(earlier["candidate"], blocked["candidate"])
        self.assertEqual(earlier["target"], blocked["target"])
        self.assertNotEqual(earlier["history"], blocked["history"])
        rule = self.assertRule(blocked, "project", "code-review", "failed", code="failed_evidence")
        self.assertIn("late-finding", rule["evidence"])
        self.assertEqual("code-reviewer", rule["owner"])

        history["events"].append(
            observation(
                snapshot, "project", "code-review", "review", "independent-recheck",
                principal="second-reviewer", role="code-reviewer", session="second-session",
                at="2030-05-07T11:45:00Z", links=["late-finding"],
            )
        )
        report = self.run_check(snapshot, "blocked", 1, private_markers=[private_locator])
        self.assertRule(report, "project", "code-review", "failed")

        history["events"].append(
            observation(
                snapshot, "project", "code-review", "disposition", "verified-disposition",
                at="2030-05-07T11:50:00Z", links=["late-finding", "independent-recheck"],
            )
        )
        report = self.run_check(snapshot, "eligible", 0, private_markers=[private_locator])
        self.assertRule(report, "project", "code-review", "satisfied")

    def test_omitting_a_finding_from_submitted_selection_cannot_hide_it(self):
        snapshot = read_snapshot()
        history = snapshot["history"]
        history["events"].append(
            observation(
                snapshot, "shared", "verify-retry", "finding", "blocking-dispute",
                finding_type="classification", status="failed",
            )
        )
        history["submitted"] = ["retry-test", "blocking-dispute"]
        report = self.run_check(snapshot, "blocked", 1)
        self.assertRule(report, "shared", "verify-retry", "failed")

        history["submitted"] = ["retry-test"]
        report = self.run_check(snapshot, "blocked", 1)
        self.assertIn("incomplete_history", [error["code"] for error in report["errors"]])

    def test_exception_covers_the_original_gap_only_until_its_expiry(self):
        snapshot = exception_snapshot()
        markers = ["SYNTHETIC_RESTRICTED_EXCEPTION_REASON", "SYNTHETIC_RESTRICTED_FOLLOW_UP"]

        report = self.run_check(snapshot, "eligible", 0, private_markers=markers)

        rule = self.assertRule(report, "shared", "verify-retry", "excepted", code="valid_exception")
        self.assertIn("retry-exception", rule["evidence"])
        self.assertRule(report, "shared", "verify-compensation", "satisfied")

        for time in ("2030-05-07T12:00:01Z", "2030-05-07T12:00:02Z"):
            with self.subTest(time=time):
                snapshot["checked_at"] = time
                report = self.run_check(snapshot, "blocked", 1, private_markers=markers)
                self.assertRule(report, "shared", "verify-retry", "open")

    def test_acceptance_cannot_rely_on_an_exception_granted_after_the_decision(self):
        snapshot = exception_snapshot()
        snapshot["action"] = "accept"
        snapshot["policies"][0]["rules"][0]["require"]["present"][0]["exception"]["actions"].append(
            "accept"
        )
        history = snapshot["history"]
        history["events"][-1]["actions"].append("accept")
        before_acceptance = history["events"].copy()
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept-delivery", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        approval = observation(
            snapshot, "project", "acceptance", "decision", "accepted-export",
            principal="review-owner", actor_kind="human", role="maintainer",
            decision_action="accept", decision_target="code-42", at="2030-05-07T11:40:00Z",
            links=["presented-results"],
        )
        history["events"].extend([
            presentation(snapshot, "project", "acceptance", "smoke-test", "retry-exception",
                         at="2030-05-07T11:35:00Z"),
            approval,
        ])

        report = self.run_check(snapshot, "eligible", 0)

        self.assertRule(report, "shared", "verify-retry", "excepted")
        self.assertRule(report, "project", "acceptance", "satisfied")

        history["id"] = "history-early-acceptance"
        history["events"] = before_acceptance
        history["events"][-1:-1] = [
            presentation(snapshot, "project", "acceptance", "smoke-test", at="2030-05-07T11:18:00Z"),
            {**approval, "at": "2030-05-07T11:20:00Z"},
        ]

        report = self.run_check(snapshot, "blocked", 1)

        self.assertRule(report, "project", "acceptance", "open")

    def test_exception_requires_exact_binding_authority_and_qualifying_compensation(self):
        for change in (
            {"candidate": "code-39"},
            {"role": "observer"},
            {"actions": ["publish"]},
            {"risk": "low"},
            {"links": ["retry-test"]},
        ):
            with self.subTest(change=change):
                snapshot = exception_snapshot()
                snapshot["history"]["events"][-1].update(change)
                report = self.run_check(snapshot, "blocked", 1)
                self.assertRule(report, "shared", "verify-retry", "open")

    def test_an_exception_cannot_satisfy_another_source_obligation_for_the_same_activity(self):
        snapshot = exception_snapshot()
        add_layer(
            snapshot, "corporate", "present",
            {"id": "corporate-test", "activity": "verify-retry", "kind": "evidence",
             "owner": "quality-owner"},
        )

        report = self.run_check(snapshot, "blocked", 1)

        self.assertRule(report, "shared", "verify-retry", "excepted")
        self.assertRule(report, "corporate", "corporate-test", "open", code="missing_evidence")

    def test_revocation_stops_reliance_on_an_otherwise_current_exception(self):
        snapshot = exception_snapshot()
        snapshot["history"]["events"].append(
            observation(
                snapshot, "shared", "verify-retry", "revocation", "revoked-exception",
                at="2030-05-07T11:45:00Z", links=["retry-exception"],
            )
        )

        report = self.run_check(snapshot, "blocked", 1)

        self.assertRule(report, "shared", "verify-retry", "open")

    def test_source_locator_stays_private_even_when_the_evidence_id_is_reported(self):
        snapshot = read_snapshot()
        private_locator = "restricted-store/synthetic-private-source"
        snapshot["history"]["events"][0]["source"] = private_locator

        report = self.run_check(snapshot, "eligible", 0, private_markers=[private_locator])

        self.assertRule(report, "shared", "verify-retry", "satisfied", evidence=["retry-test"])

    def test_cli_rejects_unknown_version(self):
        snapshot = read_snapshot()
        snapshot["v"] = 2

        report = self.run_check(snapshot, "blocked", 2)

        self.assertIn("unknown_version", [error["code"] for error in report["errors"]])

    def test_cli_rejects_duplicate_json_fields_without_echoing_the_input(self):
        snapshot = '{"v":1,"project":"SYNTHETIC_PRIVATE_VALUE","v":1}'

        report = self.run_check(snapshot, "blocked", 2, private_markers=["SYNTHETIC_PRIVATE_VALUE"])

        self.assertIn("invalid_snapshot", [error["code"] for error in report["errors"]])

    def test_review_regression_unrelated_review_does_not_close_a_technical_finding(self):
        snapshot = read_snapshot()
        add_layer(
            snapshot, "project", "present",
            {"id": "integrity-review", "activity": "retry-integrity", "kind": "review",
             "owner": "reviewer", "role": "reviewer"},
        )
        obligations = snapshot["policies"][-1]["rules"][0]["require"]["present"]
        obligations.append(
            {"id": "documentation-review", "activity": "documentation", "kind": "review",
             "owner": "reviewer", "role": "reviewer"}
        )
        events = snapshot["history"]["events"]
        events.extend(
            [
                observation(snapshot, "project", "integrity-review", "finding", "integrity-finding",
                            finding_type="technical", status="failed"),
                observation(snapshot, "project", "integrity-review", "review", "integrity-recheck",
                            principal="reviewer-1", role="reviewer", session="integrity-session",
                            at="2030-05-07T11:30:00Z", links=["integrity-finding"]),
                observation(snapshot, "project", "documentation-review", "review", "docs-recheck",
                            principal="reviewer-2", role="reviewer", session="docs-session",
                            at="2030-05-07T11:30:00Z", links=["integrity-finding"]),
                observation(snapshot, "project", "integrity-review", "disposition", "close-integrity",
                            at="2030-05-07T11:45:00Z", links=["integrity-finding", "integrity-recheck"]),
            ]
        )
        self.run_check(snapshot, "eligible", 0)

        with self.subTest("unrelated review"):
            events[-1]["links"] = ["integrity-finding", "docs-recheck"]
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "project", "integrity-review", "failed")
            self.assertRule(report, "project", "documentation-review", "satisfied")

        with self.subTest("explicitly designated correction review"):
            obligations[0]["correction_review"] = "documentation-review"
            self.run_check(snapshot, "eligible", 0)
            del obligations[0]["correction_review"]

        with self.subTest("review must cite its own finding"):
            events[-3].pop("links")
            events[-1]["links"] = ["integrity-finding", "integrity-recheck"]
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "project", "integrity-review", "failed")

    def test_review_regression_classification_disposition_requires_policy_authority(self):
        snapshot = read_snapshot()
        requirement = snapshot["policies"][0]["rules"][0]["require"]["present"][0]
        events = snapshot["history"]["events"]
        events.extend([
            observation(snapshot, "shared", "verify-retry", "finding", "classification-dispute",
                        finding_type="classification", status="failed"),
            observation(snapshot, "shared", "verify-retry", "disposition", "classification-closure",
                        actor_kind="human", principal="reviewer", role="documentation-owner",
                        links=["classification-dispute"]),
        ])
        with self.subTest("undeclared disposition authority"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "shared", "verify-retry", "failed")

        requirement["disposition_role"] = "classification-owner"
        with self.subTest("wrong human role"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "shared", "verify-retry", "failed")

        with self.subTest("authorized human role"):
            events[-1]["role"] = "classification-owner"
            report = self.run_check(snapshot, "eligible", 0)
            self.assertRule(report, "shared", "verify-retry", "satisfied")

    def test_corrective_review_must_be_independent_of_selected_evidence(self):
        snapshot = read_snapshot()
        add_layer(
            snapshot, "project", "present",
            {"id": "code-review", "activity": "code-review", "kind": "review",
             "owner": "reviewer", "role": "reviewer", "distinct_from": ["producer"]},
        )
        add_layer(
            snapshot, "corporate", "production",
            {"id": "production", "activity": "production", "kind": "decision",
             "owner": "producer", "role": "producer"},
        )
        events = snapshot["history"]["events"]
        events.extend([
            observation(snapshot, "corporate", "production", "decision", "production-decision",
                        role="producer", principal="developer", actor_kind="human",
                        decision_action="production", decision_target=snapshot["scope"]),
            observation(snapshot, "project", "code-review", "review", "initial-review",
                        role="reviewer", principal="initial-reviewer", session="initial-session"),
            observation(snapshot, "project", "code-review", "finding", "late-finding",
                        finding_type="technical", status="failed"),
            observation(snapshot, "project", "code-review", "review", "first-recheck",
                        role="reviewer", principal="developer", session="first-session",
                        links=["late-finding"]),
            observation(snapshot, "project", "code-review", "disposition", "first-disposition",
                        links=["late-finding", "first-recheck"]),
        ])
        report = self.run_check(snapshot, "blocked", 1)
        self.assertRule(report, "project", "code-review", "failed", evidence=["late-finding"])
        self.assertRule(report, "corporate", "production", "satisfied", evidence=["production-decision"])
        self.assertRule(report, "shared", "verify-retry", "satisfied")

        review_rule = snapshot["policies"][1]["rules"][0]["require"]["present"][0]
        production_rule = snapshot["policies"][2]["rules"][0]["require"]["production"][0]
        del review_rule["distinct_from"]
        production_rule["distinct_from"] = ["reviewer"]
        with self.subTest("the other role declares separation"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "project", "code-review", "failed", evidence=["late-finding"])

        events.extend([
            observation(snapshot, "project", "code-review", "review", "independent-recheck",
                        role="reviewer", principal="second-reviewer", session="second-session",
                        links=["late-finding"]),
            observation(snapshot, "project", "code-review", "disposition", "verified-disposition",
                        links=["late-finding", "independent-recheck"]),
        ])
        report = self.run_check(snapshot, "eligible", 0)
        review = self.assertRule(report, "project", "code-review", "satisfied")
        self.assertIn("independent-recheck", review["evidence"])
        self.assertIn("verified-disposition", review["evidence"])
        self.assertNotIn("first-recheck", review["evidence"])

        snapshot["action"] = "accept"
        snapshot["policies"][1]["rules"][0]["require"]["accept"] = [
            {"id": "acceptance", "activity": "acceptance", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        ]
        proofs = [proof for row in report["rules"] for proof in row["evidence"]]
        events.extend([
            presentation(snapshot, "project", "acceptance", *proofs, at="2030-05-07T11:30:00Z"),
            observation(snapshot, "project", "acceptance", "decision", "accepted-candidate",
                        role="maintainer", principal="owner", actor_kind="human",
                        decision_action="accept", decision_target=snapshot["candidate"],
                        at="2030-05-07T11:45:00Z", links=["presented-results"]),
        ])
        self.run_check(snapshot, "eligible", 0)

        with self.subTest("acceptance must cite the disposition"):
            events[-2]["links"].remove("verified-disposition")
            self.run_check(snapshot, "blocked", 1)

    def test_review_regression_evidence_finding_requires_designated_correction_review(self):
        snapshot = read_snapshot()
        obligations = snapshot["policies"][0]["rules"][0]["require"]["present"]
        obligations.append(
            {"id": "correction-check", "activity": "review-retry-fix", "kind": "review",
             "owner": "reviewer", "role": "reviewer"}
        )
        events = snapshot["history"]["events"]
        events.extend([
            observation(snapshot, "shared", "verify-retry", "finding", "retry-defect",
                        finding_type="technical", status="failed"),
            observation(snapshot, "shared", "correction-check", "review", "fix-recheck",
                        principal="qualified-reviewer", role="reviewer", session="recheck-session",
                        at="2030-05-07T11:25:00Z", links=["retry-defect"]),
            observation(snapshot, "shared", "verify-retry", "disposition", "closed-retry-defect",
                        at="2030-05-07T11:45:00Z", links=["retry-defect", "fix-recheck"]),
        ])
        with self.subTest("a passing review is not designated automatically"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "shared", "verify-retry", "failed")
            self.assertRule(report, "shared", "correction-check", "satisfied")

        with self.subTest("policy designates the correction check"):
            obligations[0]["correction_review"] = "correction-check"
            report = self.run_check(snapshot, "eligible", 0)
            self.assertRule(report, "shared", "verify-retry", "satisfied")

    def test_review_regression_acceptance_needs_a_preceding_presentation(self):
        snapshot = read_snapshot()
        snapshot["action"] = "accept"
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        events = snapshot["history"]["events"]
        events.append(
            observation(snapshot, "project", "acceptance", "decision", "accepted-export",
                        principal="owner", actor_kind="human", role="maintainer",
                        decision_action="accept", decision_target="code-42")
        )

        report = self.run_check(snapshot, "blocked", 1)

        self.assertRule(report, "shared", "verify-retry", "satisfied")
        self.assertRule(report, "project", "acceptance", "open")

    def test_review_regression_replacement_grant_requires_fresh_presentation_and_acceptance(self):
        snapshot = exception_snapshot()
        snapshot["action"] = "accept"
        requirement = snapshot["policies"][0]["rules"][0]["require"]["present"][0]
        requirement["exception"]["actions"] = ["present", "accept"]
        events = snapshot["history"]["events"]
        original = events[-1]
        original["actions"] = ["present", "accept"]
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        events.extend([
            presentation(snapshot, "project", "acceptance", "smoke-test", "retry-exception",
                         at="2030-05-07T11:35:00Z"),
            observation(snapshot, "project", "acceptance", "decision", "accepted-export",
                        principal="owner", actor_kind="human", role="maintainer",
                        decision_action="accept", decision_target="code-42",
                        at="2030-05-07T11:40:00Z", links=["presented-results"]),
        ])
        self.run_check(snapshot, "eligible", 0)

        replacement = {
            **original, "id": "replacement-exception", "source": "decisions/replacement",
            "at": "2030-05-07T12:01:00Z", "expires_at": "2030-05-07T13:00:00Z",
            "reason": "Different compensation terms",
        }
        events.append(replacement)
        snapshot["checked_at"] = "2030-05-07T12:05:00Z"
        report = self.run_check(snapshot, "blocked", 1)

        waiver = self.assertRule(report, "shared", "verify-retry", "excepted")
        self.assertIn("replacement-exception", waiver["evidence"])
        self.assertRule(report, "project", "acceptance", "open")

        events.extend([
            presentation(snapshot, "project", "acceptance", "smoke-test", "replacement-exception",
                         id_="presented-replacement", at="2030-05-07T12:02:00Z"),
            observation(snapshot, "project", "acceptance", "decision", "accepted-replacement",
                        principal="owner", actor_kind="human", role="maintainer",
                        decision_action="accept", decision_target="code-42",
                        at="2030-05-07T12:03:00Z", links=["presented-replacement"]),
        ])
        report = self.run_check(snapshot, "eligible", 0)
        self.assertRule(report, "project", "acceptance", "satisfied", evidence=["accepted-replacement"])

    def test_review_regression_combined_permission_cannot_be_reused_at_deployment(self):
        snapshot = read_snapshot()
        snapshot["action"] = "publish"
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        add_layer(
            snapshot, "corporate", "publish",
            {"id": "publication", "activity": "publish", "kind": "decision",
             "owner": "operator", "role": "operator"},
        )
        policy = snapshot["policies"][-1]
        policy["settings"]["allow_combined"] = [["accept", "publish"]]
        policy["rules"][0]["require"]["deploy"] = [
            {"id": "deployment", "activity": "publish", "kind": "decision",
             "owner": "operator", "role": "operator"}
        ]
        events = snapshot["history"]["events"]
        events.extend([
            presentation(snapshot, "project", "acceptance", "retry-test"),
            observation(snapshot, "project", "acceptance", "decision", "accepted-export",
                        source="combined-confirmation", principal="owner", actor_kind="human",
                        role="maintainer", decision_action="accept", decision_target="code-42",
                        links=["presented-results"]),
            observation(snapshot, "corporate", "publication", "decision", "approved-publication",
                        source="combined-confirmation", principal="owner", actor_kind="human",
                        role="operator", decision_action="publish", decision_target="stable"),
            observation(snapshot, "corporate", "deployment", "decision", "approved-deployment",
                        source="combined-confirmation", principal="owner", actor_kind="human",
                        role="operator", decision_action="deploy", decision_target="stable"),
        ])
        self.run_check(snapshot, "eligible", 0)

        snapshot["action"] = "deploy"
        self.run_check(snapshot, "blocked", 1)

        events[-1]["source"] = "independent-deployment-confirmation"
        self.run_check(snapshot, "eligible", 0)

        policy["settings"]["allow_combined"] = [["accept", "deploy"]]
        self.run_check(snapshot, "blocked", 2)

    def test_review_regression_too_few_reviewers_or_sources_returns_a_bounded_decision(self):
        snapshot = read_snapshot()
        add_layer(
            snapshot, "project", "present",
            {"id": "review", "activity": "review", "kind": "review", "count": 12,
             "owner": "reviewer", "role": "reviewer"},
        )
        events = snapshot["history"]["events"]
        qualified = [
            observation(snapshot, "project", "review", "review", f"review-{index}",
                        principal=f"person-{index}", role="reviewer", session=f"session-{index}")
            for index in range(32)
        ]
        events.extend(qualified[:12])
        self.run_check(snapshot, "eligible", 0)

        for field in ("principal", "source"):
            with self.subTest(insufficient=field):
                events[1:] = [{**review, field: "repeated"} for review in qualified]
                report = self.run_check(snapshot, "blocked", 1, timeout=4)
                self.assertRule(report, "project", "review", "open")

    def test_review_regression_exception_can_resolve_review_separation_conflict(self):
        snapshot = read_snapshot()
        add_layer(
            snapshot, "project", "present",
            {"id": "code-review", "activity": "code-review", "kind": "review",
             "owner": "code-reviewer", "role": "code-reviewer", "distinct_from": ["safety-reviewer"]},
        )
        add_layer(
            snapshot, "corporate", "present",
            {"id": "safety-review", "activity": "safety-review", "kind": "review",
             "owner": "safety-reviewer", "role": "safety-reviewer",
             "exception": {"role": "risk-owner", "actions": ["present"], "max_hours": 2,
                           "compensation": "independent-smoke"}},
        )
        snapshot["policies"][-1]["rules"][0]["require"]["present"].append(
            {"id": "smoke", "activity": "independent-smoke", "kind": "evidence", "owner": "tester"}
        )
        events = snapshot["history"]["events"]
        events.extend(
            [
                observation(snapshot, "project", "code-review", "review", "code-review",
                            principal="reviewer-1", role="code-reviewer", session="code-session"),
                observation(snapshot, "corporate", "safety-review", "review", "safety-review",
                            principal="reviewer-1", role="safety-reviewer", session="safety-session"),
                observation(snapshot, "corporate", "smoke", "evidence", "compensation"),
            ]
        )
        with self.subTest("keep unrelated passing results when the conflict is unresolved"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "shared", "verify-retry", "satisfied")
            self.assertRule(report, "corporate", "smoke", "satisfied")

        events.append(
            observation(snapshot, "corporate", "safety-review", "exception", "safety-waiver",
                        principal="risk-owner", actor_kind="human", role="risk-owner",
                        actions=["present"], expires_at="2030-05-07T12:30:00Z", risk="high",
                        reason="Scheduled follow-up", follow_up="owner", links=["compensation"])
        )
        with self.subTest("use the active exception as a selection alternative"):
            report = self.run_check(snapshot, "eligible", 0)
            self.assertRule(report, "shared", "verify-retry", "satisfied")
            self.assertRule(report, "project", "code-review", "satisfied", evidence=["code-review"])
            self.assertRule(report, "corporate", "safety-review", "excepted")
            self.assertRule(report, "corporate", "smoke", "satisfied")

    def test_review_regression_unknown_and_ambiguous_policy_references_block(self):
        for compensation in ("missing-smoke", "platform-smoke"):
            with self.subTest(compensation=compensation):
                snapshot = exception_snapshot()
                self.run_check(snapshot, "eligible", 0)
                # An already passing ordinary check should not mask broken policy.
                snapshot["history"]["events"] = [snapshot["history"]["events"][0]]
                snapshot["history"]["events"][0]["status"] = "satisfied"
                rules = snapshot["policies"][0]["rules"][0]["require"]
                rules["present"][0]["exception"]["compensation"] = compensation
                if compensation == "platform-smoke":
                    rules["open_draft"] = [
                        {"id": "second-compensation", "activity": compensation,
                         "kind": "evidence", "owner": "tester"}
                    ]
                snapshot["history"]["events"].append(
                    observation(snapshot, "shared", "verify-compensation", "evidence", "smoke-test")
                )
                self.run_check(snapshot, "blocked", 2)

        snapshot = read_snapshot()
        add_layer(
            snapshot, "project", "present",
            {"id": "review", "activity": "review", "kind": "review",
             "owner": "reviewer", "role": "reviewer"},
        )
        snapshot["history"]["events"].append(
            observation(snapshot, "project", "review", "review", "review",
                        principal="one", role="reviewer", session="review-session")
        )
        self.run_check(snapshot, "eligible", 0)

        snapshot["policies"][-1]["rules"][0]["require"]["present"][0]["distinct_from"] = ["typo"]
        self.run_check(snapshot, "blocked", 2)

    def test_round_two_new_failure_under_same_waiver_requires_fresh_acceptance(self):
        snapshot = exception_snapshot()
        snapshot["action"] = "accept"
        requirement = snapshot["policies"][0]["rules"][0]["require"]["present"][0]
        requirement["exception"]["actions"].append("accept")
        events = snapshot["history"]["events"]
        events[-1]["actions"].append("accept")
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        approval = observation(
            snapshot, "project", "acceptance", "decision", "accepted-gap",
            principal="owner", actor_kind="human", role="maintainer",
            decision_action="accept", decision_target="code-42",
            at="2030-05-07T11:40:00Z", links=["presented-results"],
        )
        events.extend([
            presentation(snapshot, "project", "acceptance", "smoke-test", "retry-exception",
                         at="2030-05-07T11:35:00Z"),
            approval,
        ])
        self.run_check(snapshot, "eligible", 0)

        snapshot["history"]["id"] = "history-adverse"
        events.append(
            observation(snapshot, "shared", "verify-retry", "evidence", "new-failure",
                        status="failed", at="2030-05-07T11:45:00Z")
        )
        with self.subTest("earlier approval did not cover the failed result"):
            report = self.run_check(snapshot, "blocked", 1)
            rule = self.assertRule(report, "shared", "verify-retry", "excepted")
            self.assertIn("new-failure", rule["evidence"])
            self.assertIn("retry-exception", rule["evidence"])
            self.assertRule(report, "project", "acceptance", "open")

        with self.subTest("fresh presentation and acceptance include the failed result"):
            snapshot["history"]["id"] = "history-adverse-accepted"
            events.extend([
                presentation(snapshot, "project", "acceptance", "smoke-test", "retry-exception",
                             "new-failure", id_="presented-adverse", at="2030-05-07T11:50:00Z"),
                {**approval, "id": "accepted-adverse", "source": "decisions/accepted-adverse",
                 "at": "2030-05-07T11:55:00Z", "links": ["presented-adverse"]},
            ])
            report = self.run_check(snapshot, "eligible", 0)
            self.assertRule(report, "project", "acceptance", "satisfied", evidence=["accepted-adverse"])

    def test_round_two_enrolled_delivery_requires_a_decision_rule_for_its_exact_stage(self):
        for action in ("merge", "publish", "deploy"):
            with self.subTest(action=action):
                snapshot = read_snapshot()
                snapshot["action"] = "accept"
                add_layer(
                    snapshot, "project", "accept",
                    {"id": "acceptance", "activity": "accept", "kind": "decision",
                     "owner": "maintainer", "role": "maintainer"},
                )
                events = snapshot["history"]["events"]
                events.extend([
                    presentation(snapshot, "project", "acceptance", "retry-test"),
                    observation(snapshot, "project", "acceptance", "decision", "accepted-export",
                                principal="owner", actor_kind="human", role="maintainer",
                                decision_action="accept", decision_target="code-42",
                                links=["presented-results"]),
                ])
                self.run_check(snapshot, "eligible", 0)
                snapshot["action"] = action

                with self.subTest("approval cannot stand in for a missing stage rule"):
                    report = self.run_check(snapshot, "blocked", 1)
                    self.assertIn("missing_action_authority", [error["code"] for error in report["errors"]])

                add_layer(
                    snapshot, "corporate", action,
                    {"id": "delivery-grant", "activity": action, "kind": "decision",
                     "owner": "operator", "role": "operator"},
                )
                report = self.run_check(snapshot, "blocked", 1)
                self.assertRule(report, "corporate", "delivery-grant", "open")

                events.append(
                    observation(snapshot, "corporate", "delivery-grant", "decision", "approved-operation",
                                principal="delivery-operator", actor_kind="human", role="operator",
                                decision_action=action, decision_target="stable")
                )
                self.run_check(snapshot, "eligible", 0)

    def test_round_two_waiver_reports_and_replays_its_exact_compensating_observation(self):
        snapshot = exception_snapshot()
        events = snapshot["history"]["events"]
        events.insert(
            -1,
            observation(snapshot, "shared", "verify-compensation", "evidence", "second-smoke-test",
                        at="2030-05-07T11:20:00Z"),
        )
        events[-1]["links"] = ["second-smoke-test"]
        report = self.run_check(snapshot, "eligible", 0)
        reported = sorted({event_id for rule in report["rules"] for event_id in rule["evidence"]})
        expected = ["retry-exception", "second-smoke-test", "smoke-test"]
        with self.subTest("report includes the dependency selected by the waiver"):
            self.assertRule(report, "shared", "verify-compensation", "satisfied", evidence=["smoke-test"])
            self.assertCountEqual(expected, reported)

        snapshot["action"] = "accept"
        snapshot["policies"][0]["rules"][0]["require"]["present"][0]["exception"]["actions"].append("accept")
        events[-1]["actions"].append("accept")
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        presented = presentation(snapshot, "project", "acceptance", *reported, at="2030-05-07T11:35:00Z")
        events.extend([
            presented,
            observation(snapshot, "project", "acceptance", "decision", "accepted-retry",
                        principal="owner", actor_kind="human", role="maintainer",
                        decision_action="accept", decision_target="code-42",
                        at="2030-05-07T11:40:00Z", links=["presented-results"]),
        ])
        with self.subTest("all reported evidence replays"):
            self.run_check(snapshot, "eligible", 0)

        with self.subTest("the exact complete proof set replays"):
            presented["links"] = expected
            self.run_check(snapshot, "eligible", 0)

        with self.subTest("a different valid compensation cannot replace the linked proof"):
            presented["links"] = ["retry-exception", "smoke-test"]
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "project", "acceptance", "open")

    def test_round_three_accept_request_cannot_succeed_without_an_acceptance_decision_rule(self):
        snapshot = read_snapshot()
        self.run_check(snapshot, "eligible", 0)
        snapshot["action"] = "accept"

        report = self.run_check(snapshot, "blocked", 1)

        self.assertIn("missing_acceptance_authority", [error["code"] for error in report["errors"]])

    def test_round_three_delivery_requires_acceptance_even_with_its_exact_release_grant(self):
        snapshot = read_snapshot()
        snapshot["action"] = "publish"
        add_layer(
            snapshot, "corporate", "publish",
            {"id": "publication", "activity": "publish", "kind": "decision",
             "owner": "release-owner", "role": "release-owner"},
        )
        events = snapshot["history"]["events"]
        events.append(
            observation(snapshot, "corporate", "publication", "decision", "approved-release",
                        principal="operator", actor_kind="human", role="release-owner",
                        decision_action="publish", decision_target="stable", at="2030-05-07T11:30:00Z")
        )
        with self.subTest("no acceptance policy requirement"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertIn("missing_acceptance_authority", [error["code"] for error in report["errors"]])

        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        with self.subTest("acceptance is required but no decision was recorded"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "project", "acceptance", "open")

        with self.subTest("a scoped presentation and human acceptance qualify"):
            events[-1:-1] = [
                presentation(snapshot, "project", "acceptance", "retry-test"),
                observation(snapshot, "project", "acceptance", "decision", "accepted-export",
                            principal="owner", actor_kind="human", role="maintainer",
                            decision_action="accept", decision_target="code-42",
                            links=["presented-results"]),
            ]
            report = self.run_check(snapshot, "eligible", 0)
            self.assertRule(report, "project", "acceptance", "satisfied", evidence=["accepted-export"])
            self.assertRule(report, "corporate", "publication", "satisfied", evidence=["approved-release"])

    def test_round_three_routine_docs_need_an_explicit_basis_to_skip_acceptance_for_delivery(self):
        snapshot = read_snapshot()
        snapshot["action"] = "publish"
        change = snapshot["changes"][0]
        change.update(kind="docs", risk="routine")
        add_layer(
            snapshot, "corporate", "publish",
            {"id": "publication", "activity": "publish", "kind": "decision",
             "owner": "release-owner", "role": "release-owner"},
        )
        snapshot["history"]["events"].append(
            observation(snapshot, "corporate", "publication", "decision", "approved-release",
                        principal="operator", actor_kind="human", role="release-owner",
                        decision_action="publish", decision_target="stable")
        )
        with self.subTest("routine classification alone does not establish nonapplicability"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertIn("missing_acceptance_authority", [error["code"] for error in report["errors"]])

        change["acceptance_not_applicable"] = "governance/releases@3#DOC-1"
        with self.subTest("an approved basis permits delivery without acceptance"):
            report = self.run_check(snapshot, "eligible", 0)
            self.assertRule(report, "corporate", "publication", "satisfied", evidence=["approved-release"])

        with self.subTest("all-exempt work still cannot report successful acceptance with zero decisions"):
            snapshot["action"] = "accept"
            report = self.run_check(snapshot, "blocked", 1)
            self.assertIn("missing_acceptance_authority", [error["code"] for error in report["errors"]])

        snapshot["action"] = "publish"
        with self.subTest("unknown classification is not cleared by an exempt basis"):
            change["risk"] = None
            report = self.run_check(snapshot, "blocked", 1)
            self.assertIn("unresolved_classification", [error["code"] for error in report["errors"]])

        change["risk"] = "routine"
        with self.subTest("an applicable inherited rule still needs its decision"):
            add_layer(
                snapshot, "project", "accept",
                {"id": "acceptance", "activity": "accept", "kind": "decision",
                 "owner": "maintainer", "role": "maintainer"},
            )
            report = self.run_check(snapshot, "blocked", 1)
            self.assertRule(report, "project", "acceptance", "open")

        with self.subTest("the verified applicability basis cannot be blank"):
            change["acceptance_not_applicable"] = " "
            report = self.run_check(snapshot, "blocked", 2)
            self.assertIn("invalid_snapshot", [error["code"] for error in report["errors"]])

    def test_round_three_partial_acceptance_cannot_cover_another_affected_part(self):
        snapshot = read_snapshot()
        snapshot["action"] = "merge"
        snapshot["changes"].append({"id": "manual", "kind": "docs", "risk": "routine"})
        add_layer(
            snapshot, "project", "accept",
            {"id": "acceptance", "activity": "accept", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
            kinds=["code"],
        )
        add_layer(
            snapshot, "corporate", "merge",
            {"id": "merge-authority", "activity": "merge", "kind": "decision",
             "owner": "release-owner", "role": "release-owner"},
        )
        snapshot["history"]["events"].extend([
            observation(snapshot, "shared", "verify-retry", "evidence", "manual-check",
                        part="manual", at="2030-05-07T11:05:00Z"),
            presentation(snapshot, "project", "acceptance", "retry-test", "manual-check"),
            observation(snapshot, "project", "acceptance", "decision", "accepted-retry",
                        principal="owner", actor_kind="human", role="maintainer",
                        decision_action="accept", decision_target="code-42", links=["presented-results"]),
            observation(snapshot, "corporate", "merge-authority", "decision", "authorized-code-merge",
                        principal="operator", actor_kind="human", role="release-owner",
                        decision_action="merge", decision_target="stable"),
            observation(snapshot, "corporate", "merge-authority", "decision", "authorized-manual-merge",
                        part="manual", principal="operator", actor_kind="human", role="release-owner",
                        decision_action="merge", decision_target="stable"),
        ])
        with self.subTest("only the code part has an acceptance rule"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertIn("missing_acceptance_authority", [error["code"] for error in report["errors"]])

        snapshot["changes"][-1]["acceptance_not_applicable"] = "governance/releases@3#DOC-1"
        with self.subTest("manual part has an approved exemption and code has actual acceptance"):
            for action in ("merge", "accept"):
                snapshot["action"] = action
                report = self.run_check(snapshot, "eligible", 0)
                self.assertRule(report, "project", "acceptance", "satisfied", evidence=["accepted-retry"])

        # A documentation exemption cannot cover another affected part.
        snapshot["action"] = "merge"
        del snapshot["policies"][1]
        snapshot["history"]["events"][2:4] = []
        with self.subTest("only the exempt manual part may skip acceptance"):
            report = self.run_check(snapshot, "blocked", 1)
            self.assertIn("missing_acceptance_authority", [error["code"] for error in report["errors"]])

    def test_round_three_draft_and_unenrolled_delivery_do_not_inherit_acceptance_requirements(self):
        snapshot = read_snapshot()
        snapshot["action"] = "open_draft"
        snapshot["target"] = "draft/export"
        add_layer(
            snapshot, "project", "open_draft",
            {"id": "draft-authority", "activity": "draft", "kind": "decision",
             "owner": "maintainer", "role": "maintainer"},
        )
        snapshot["history"]["events"].append(
            observation(snapshot, "project", "draft-authority", "decision", "approved-draft",
                        principal="owner", actor_kind="human", role="maintainer",
                        decision_action="open_draft", decision_target="draft/export")
        )
        self.run_check(snapshot, "eligible", 0)

        snapshot["enrollment"] = "unenrolled"
        snapshot["action"] = "publish"
        snapshot["policies"] = []
        snapshot["history"]["events"] = []
        self.run_check(snapshot, "unenrolled", 0)


if __name__ == "__main__":
    unittest.main()
