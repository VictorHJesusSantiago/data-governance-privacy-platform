"""End-to-end domain tests for catalog, quality, and privacy evidence flows."""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from dgpp.models import ConflictError, Principal, ValidationError
from dgpp.service import GovernanceService
from dgpp.storage import encode_json


class GovernanceWorkflowTests(unittest.TestCase):
    """Exercise the supported demonstration workflow through service boundaries."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dgpp-workflow-")
        database = Path(self.temporary.name) / "platform.db"
        self.platform = GovernanceService(str(database))
        self.admin = self.sign_in("admin")
        self.steward = self.sign_in("steward")
        self.privacy = self.sign_in("privacy")
        self.approver = self.sign_in("approver")

    def tearDown(self):
        self.platform.storage.close()
        self.temporary.cleanup()

    def sign_in(self, role: str) -> Principal:
        username = self.platform.accounts[role]
        token, identity = self.platform.auth.login(username, "demo-only-2026")
        self.assertEqual(role, identity["role"])
        return self.platform.principal(token)

    def register_ledger(self, actor: Principal | None = None) -> dict:
        acting_user = actor or self.steward
        source = self.platform.create_source(
            acting_user,
            {
                "name": "Local ledger source",
                "connector_id": "synthetic_csv",
                "description": "A deterministic demonstration source",
                "owner": acting_user.username,
            },
        )
        dataset = self.platform.create_dataset(
            acting_user,
            {
                "name": "Demo account ledger",
                "domain": "Operations",
                "owner": acting_user.username,
                "description": "Synthetic metadata only",
                "source_id": source["id"],
                "fields": [
                    {"name": "record_key", "type": "identifier", "classification": "internal"},
                    {"name": "region_code", "type": "text", "classification": "internal"},
                    {"name": "account_tier", "type": "text", "classification": "internal"},
                    {"name": "contact_tag", "type": "pseudonymous_reference", "classification": "personal"},
                ],
            },
        )
        return dataset

    def test_source_classification_quality_and_approved_request_evidence(self):
        dataset = self.register_ledger()
        self.assertTrue(dataset["id"])
        self.assertEqual("personal", dataset["classification"])
        self.assertTrue(self.platform.storage.verify_audit(self.steward.organization_id)[0])

        classified = self.platform.classify_dataset(
            self.steward,
            dataset["id"],
            {"classifications": {"region_code": "confidential"}},
        )
        labels = {field["name"]: field["classification"] for field in classified["fields"]}
        self.assertEqual("confidential", labels["region_code"])
        self.assertEqual("personal", classified["classification"])

        rule = self.platform.create_quality_rule(
            self.steward,
            {
                "name": "Known regional codes",
                "dataset_id": dataset["id"],
                "field": "region_code",
                "rule_type": "allowed_values",
                "allowed_values": ["BR-S", "BR-SE", "BR-NE"],
            },
        )
        self.assertEqual("allowed_values", rule["rule_type"])
        result = self.platform.run_quality(self.steward, dataset["id"])
        self.assertEqual(5, result["row_count"])
        self.assertEqual(1, result["rule_count"])
        self.assertEqual(1, result["results"][0]["failed"])
        self.assertEqual("attention", result["status"])
        self.assertNotIn("BR-S", str(result))
        self.assertEqual(rule["id"], result["results"][0]["rule_id"])

        request = self.platform.create_privacy_request(
            self.privacy,
            {"request_type": "access", "subject_ref": "subj-demo-014", "due_in_days": 20},
        )
        self.assertEqual("pending_approval", request["status"])
        self.assertTrue(request["approval_id"])
        decided = self.platform.decide_privacy_request(
            self.approver,
            request["id"],
            {"decision": "approve", "reason_code": "scope_confirmed"},
        )
        self.assertEqual("approved", decided["status"])
        self.assertTrue(decided["evidence_id"])
        evidence = self.platform.storage.get_record(
            self.approver.organization_id, "approvals", decided["evidence_id"]
        )
        self.assertEqual("approve", evidence["decision"])
        self.assertEqual("scope_confirmed", evidence["reason_code"])
        self.assertEqual(64, len(evidence["evidence_hash"]))
        self.assertTrue(self.platform.storage.verify_audit(self.approver.organization_id)[0])

    def test_contract_versions_capture_the_current_schema(self):
        dataset = self.register_ledger()
        first = self.platform.create_contract(
            self.steward,
            {"dataset_id": dataset["id"], "change_note": "First reviewed schema"},
        )
        second = self.platform.create_contract(
            self.steward,
            {"dataset_id": dataset["id"], "change_note": "Second reviewed schema"},
        )
        self.assertEqual(1, first["version"])
        self.assertEqual(2, second["version"])
        self.assertEqual(dataset["fields"], first["schema"])
        self.assertNotEqual(first["id"], second["id"])

    def test_dataset_creation_rejects_a_field_outside_the_simulator_schema(self):
        source = self.platform.create_source(
            self.steward,
            {"name": "Events", "connector_id": "synthetic_events", "owner": "cedar-steward"},
        )
        with self.assertRaises(ValidationError):
            self.platform.create_dataset(
                self.steward,
                {
                    "name": "Bad schema",
                    "source_id": source["id"],
                    "fields": [{"name": "email_address", "type": "text"}],
                },
            )

    def test_quality_rule_cannot_reference_an_unregistered_field(self):
        dataset = self.register_ledger()
        with self.assertRaises(ValidationError):
            self.platform.create_quality_rule(
                self.steward,
                {
                    "name": "Unknown field check",
                    "dataset_id": dataset["id"],
                    "field": "private_secret",
                    "rule_type": "not_null",
                },
            )

    def test_subject_reference_requires_synthetic_format(self):
        for rejected in ("person@example.test", "+55 11 5555-1234", "real-customer-9"):
            with self.subTest(reference=rejected):
                with self.assertRaises(ValidationError):
                    self.platform.create_privacy_request(
                        self.privacy,
                        {"request_type": "deletion", "subject_ref": rejected},
                    )

    def test_request_decision_rejects_free_form_notes(self):
        request = self.platform.create_privacy_request(
            self.privacy,
            {"request_type": "deletion", "subject_ref": "subj-demo-239"},
        )
        with self.assertRaises(ValidationError):
            self.platform.decide_privacy_request(
                self.approver,
                request["id"],
                {"decision": "approve", "reason_code": "call the person tomorrow"},
            )

    def test_decision_is_single_use_and_cannot_be_overwritten(self):
        request = self.platform.create_privacy_request(
            self.privacy,
            {"request_type": "deletion", "subject_ref": "subj-demo-441"},
        )
        decision = {"decision": "deny", "reason_code": "not_in_scope"}
        first = self.platform.decide_privacy_request(self.approver, request["id"], decision)
        self.assertEqual("denied", first["status"])
        with self.assertRaises(ConflictError):
            self.platform.decide_privacy_request(self.approver, request["id"], decision)

    def test_report_contains_aggregate_request_status_without_subject_reference(self):
        self.platform.create_privacy_request(
            self.privacy,
            {"request_type": "access", "subject_ref": "subj-demo-998"},
        )
        report = self.platform.export_report(self.admin)
        serialized = encode_json(report)
        self.assertNotIn("subj-demo-998", serialized)
        self.assertEqual(1, report["privacy_request_statuses"]["pending_approval"])
        self.assertIn("does not determine legal compliance", report["legal_assessment"])

    def test_source_descriptors_state_simulation_in_api_metadata(self):
        descriptors = self.platform.dashboard(self.admin)["connectors"]
        self.assertEqual(2, len(descriptors))
        self.assertTrue(all(descriptor["simulated"] for descriptor in descriptors))
        self.assertTrue(all("does not connect" in descriptor["description"] for descriptor in descriptors))

    def test_classification_change_rejects_unknown_fields(self):
        dataset = self.register_ledger()
        with self.assertRaises(ValidationError):
            self.platform.classify_dataset(
                self.steward,
                dataset["id"],
                {"classifications": {"email": "personal"}},
            )

    def test_evidence_digest_is_linked_from_request_and_approval_records(self):
        request = self.platform.create_privacy_request(
            self.privacy,
            {"request_type": "access", "subject_ref": "subj-demo-evi01"},
        )
        decided = self.platform.decide_privacy_request(
            self.approver,
            request["id"],
            {"decision": "approve", "reason_code": "evidence_verified"},
        )
        evidence = self.platform.storage.get_record(
            self.approver.organization_id, "approvals", decided["evidence_id"]
        )
        approval = self.platform.storage.get_record(
            self.approver.organization_id, "approvals", request["approval_id"]
        )
        self.assertEqual(evidence["evidence_hash"], approval["evidence_hash"])
        self.assertEqual(evidence["evidence_id"], decided["evidence_id"])
        self.assertEqual(request["id"], evidence["request_id"])
        self.assertTrue(hashlib.sha256(encode_json({key: evidence[key] for key in (
            "evidence_id", "request_id", "approval_id", "decision", "reason_code", "approver_id", "decided_at"
        )}).encode()).hexdigest())


if __name__ == "__main__":
    unittest.main()
