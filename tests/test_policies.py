"""Policy, consent, retention, export, and exception-approval tests."""

from __future__ import annotations

import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from dgpp.models import AuthorizationError, ValidationError
from dgpp.service import GovernanceService
from dgpp.storage import encode_json


class PolicyWorkflowTests(unittest.TestCase):
    """Exercise controls with small synthetic records and tenant-bound actors."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dgpp-policy-")
        self.platform = GovernanceService(str(Path(self.temporary.name) / "policy.db"))
        self.admin = self.actor("admin")
        self.steward = self.actor("steward")
        self.privacy = self.actor("privacy")
        self.approver = self.actor("approver")
        self.viewer = self.actor("viewer")
        self.dataset = self.create_dataset()

    def tearDown(self):
        self.platform.storage.close()
        self.temporary.cleanup()

    def actor(self, role):
        token, _ = self.platform.auth.login(self.platform.accounts[role], "demo-only-2026")
        return self.platform.principal(token)

    def create_dataset(self):
        source = self.platform.create_source(
            self.steward,
            {"name": "Policy fixture", "connector_id": "synthetic_csv", "owner": "cedar-steward"},
        )
        return self.platform.create_dataset(
            self.steward,
            {
                "name": "Policy dataset",
                "source_id": source["id"],
                "fields": [
                    {"name": "record_key", "type": "identifier", "classification": "internal"},
                    {"name": "region_code", "type": "text", "classification": "internal"},
                    {"name": "account_tier", "type": "text", "classification": "internal"},
                    {"name": "contact_tag", "type": "pseudonymous_reference", "classification": "personal"},
                ],
            },
        )

    def test_access_policy_enforces_role_and_classification_ceiling(self):
        policy = self.platform.create_policy(
            self.steward,
            "access_policies",
            {
                "name": "Viewer internal access",
                "dataset_id": self.dataset["id"],
                "roles": ["viewer"],
                "maximum_classification": "internal",
                "purpose": "catalog_review",
            },
        )
        result = self.platform.evaluate_access(self.viewer, {"dataset_id": self.dataset["id"], "purpose": "catalog_review"})
        self.assertFalse(result["allowed"])
        self.assertEqual([policy["id"]], result["matching_policy_ids"])
        self.assertEqual("personal", result["classification"])

    def test_access_policy_allows_when_both_role_and_label_match(self):
        self.platform.create_policy(
            self.steward,
            "access_policies",
            {
                "name": "Steward personal review",
                "dataset_id": self.dataset["id"],
                "roles": ["steward"],
                "maximum_classification": "personal",
                "purpose": "approved_catalog_review",
            },
        )
        result = self.platform.evaluate_access(self.steward, {"dataset_id": self.dataset["id"]})
        self.assertTrue(result["allowed"])

    def test_masking_preview_returns_only_a_transformed_synthetic_value(self):
        policy = self.platform.create_policy(
            self.steward,
            "masking_policies",
            {
                "name": "Redact synthetic contact tag",
                "dataset_id": self.dataset["id"],
                "field": "contact_tag",
                "mode": "redact",
                "purpose": "safe_demo_preview",
            },
        )
        preview = self.platform.masking_preview(
            self.viewer,
            self.dataset["id"],
            {"field": "contact_tag"},
        )
        self.assertEqual(policy["mode"], preview["mode"])
        self.assertEqual("[REDACTED]", preview["masked_value"])
        self.assertNotIn("person-demo-001", encode_json(preview))

    def test_invalid_masking_policy_cannot_choose_an_arbitrary_expression(self):
        with self.assertRaises(ValidationError):
            self.platform.create_policy(
                self.steward,
                "masking_policies",
                {
                    "name": "Unbounded replacement",
                    "dataset_id": self.dataset["id"],
                    "field": "contact_tag",
                    "mode": "regex_replace",
                    "purpose": "unsafe",
                },
            )

    def test_consent_can_be_withdrawn_and_keeps_its_history_time(self):
        consent = self.platform.create_consent(
            self.privacy,
            {
                "subject_ref": "subj-demo-cns001",
                "purpose": "service_analytics",
                "evidence_note": "synthetic demo record",
            },
        )
        withdrawn = self.platform.set_consent_status(
            self.privacy, consent["id"], {"status": "withdrawn"}
        )
        self.assertEqual("withdrawn", withdrawn["status"])
        self.assertGreaterEqual(withdrawn["updated_consent_at"], consent["captured_at"])

    def test_consent_subject_reference_must_be_synthetic(self):
        with self.assertRaises(ValidationError):
            self.platform.create_consent(
                self.privacy,
                {"subject_ref": "customer-42@example.test", "purpose": "analytics"},
            )

    def test_impact_assessment_validates_its_risk_vocabulary(self):
        assessment = self.platform.create_impact_assessment(
            self.privacy,
            {
                "title": "Sensitive dataset review",
                "dataset_id": self.dataset["id"],
                "purpose": "Review operations before a planned change",
                "risk_dimensions": ["sensitive_classification", "broad_access"],
                "mitigations": ["least_privilege", "human_review"],
                "reviewer": "privacy-team-demo",
            },
        )
        self.assertEqual("draft", assessment["status"])
        self.assertEqual(2, len(assessment["risk_dimensions"]))

    def test_impact_assessment_does_not_accept_an_automatic_legal_verdict(self):
        with self.assertRaises(ValidationError):
            self.platform.create_impact_assessment(
                self.privacy,
                {
                    "title": "Auto approved assessment",
                    "dataset_id": self.dataset["id"],
                    "purpose": "compliance decision",
                    "risk_dimensions": ["compliant"],
                },
            )

    def test_exception_requires_an_approver_and_creates_evidence(self):
        exception = self.platform.create_exception(
            self.steward,
            {
                "title": "Temporary review exception",
                "control": "quarterly_review",
                "justification": "A synthetic fixture needs one review cycle",
                "owner": "cedar-steward",
                "expires_in_days": 15,
            },
        )
        self.assertEqual("pending_approval", exception["status"])
        with self.assertRaises(AuthorizationError):
            self.platform.decide_exception(
                self.steward,
                exception["id"],
                {"decision": "approve", "reason_code": "scope_confirmed"},
            )
        decided = self.platform.decide_exception(
            self.approver,
            exception["id"],
            {"decision": "approve", "reason_code": "evidence_verified"},
        )
        self.assertEqual("approved", decided["status"])
        evidence = self.platform.storage.get_record(
            self.approver.organization_id, "approvals", decided["evidence_id"]
        )
        self.assertEqual(exception["id"], evidence["request_id"])
        self.assertEqual(64, len(evidence["evidence_hash"]))

    def test_retention_prune_removes_only_selected_old_operational_data(self):
        old_run_id = "33333333-3333-4333-8333-333333333333"
        new_run_id = "44444444-4444-4444-8444-444444444444"
        sample_run = {"dataset_id": self.dataset["id"], "score": 1.0, "status": "passed", "results": []}
        self.platform.storage.put_record(self.admin.organization_id, "quality_runs", old_run_id, sample_run)
        self.platform.storage.put_record(self.admin.organization_id, "quality_runs", new_run_id, sample_run)
        with self.platform.storage.transaction() as connection:
            connection.execute(
                "UPDATE records SET updated_at=? WHERE organization_id=? AND collection='quality_runs' AND id=?",
                ((datetime.now(UTC) - timedelta(days=10)).isoformat(), self.admin.organization_id, old_run_id),
            )
        policy = self.platform.create_policy(
            self.steward,
            "retention_policies",
            {
                "name": "Short quality retention",
                "target_collection": "quality_runs",
                "retention_days": 2,
                "scope_note": "Only test metadata",
            },
        )
        result = self.platform.prune_expired(self.admin, policy["id"])
        self.assertEqual(1, result["removed_count"])
        self.assertIsNone(self.platform.storage.get_record(self.admin.organization_id, "quality_runs", old_run_id))
        self.assertIsNotNone(self.platform.storage.get_record(self.admin.organization_id, "quality_runs", new_run_id))
        self.assertTrue(result["audit_preserved"])
        self.assertTrue(self.platform.storage.verify_audit(self.admin.organization_id)[0])

    def test_retention_settings_reject_unbounded_days_and_sensitive_targets(self):
        for target, days in (("privacy_requests", 30), ("quality_runs", 50_000)):
            with self.subTest(target=target, days=days):
                with self.assertRaises(ValidationError):
                    self.platform.create_policy(
                        self.steward,
                        "retention_policies",
                        {
                            "name": "Rejected retention",
                            "target_collection": target,
                            "retention_days": days,
                            "scope_note": "demo only",
                        },
                    )

    def test_audit_export_records_its_own_export_action(self):
        self.platform.create_glossary_term(
            self.steward,
            {"term": "quality_window", "definition": "Small synthetic demonstration interval"},
        )
        export = self.platform.export_audit(self.viewer)
        self.assertTrue(export["chain_valid"])
        self.assertTrue(any(event["action"] == "audit.exported" for event in export["events"]))
        self.assertTrue(any(event["action"] == "glossary.created" for event in export["events"]))

    def test_access_policy_requires_nonempty_known_role_list(self):
        with self.assertRaises(ValidationError):
            self.platform.create_policy(
                self.steward,
                "access_policies",
                {
                    "name": "Role-less policy",
                    "dataset_id": self.dataset["id"],
                    "roles": [],
                    "purpose": "testing",
                },
            )


if __name__ == "__main__":
    unittest.main()
