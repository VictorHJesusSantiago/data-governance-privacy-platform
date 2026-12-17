"""Substantive organization-scoped workflow tests using temporary SQLite files."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from govprivacy.auth import authenticate
from govprivacy.connectors import run_fixture
from govprivacy.db import Database
from govprivacy.errors import AuthorizationError, ConflictError, NotFoundError, ValidationError
from govprivacy.service import DEMO_TOKENS, GovernanceService


class GovernanceWorkflowTests(unittest.TestCase):
    """Exercise persistence, tenant isolation, review, and export evidence."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        database_path = Path(self.temporary.name) / "workspace.sqlite3"
        self.database = Database(database_path)
        self.service = GovernanceService(self.database, retention_days=90, subject_secret=b"S" * 32)
        self.atlas_admin = self.identity("atlas_admin")
        self.atlas_steward = self.identity("atlas_steward")
        self.atlas_privacy = self.identity("atlas_privacy")
        self.atlas_analyst = self.identity("atlas_analyst")
        self.mar_admin = self.identity("mar_admin")
        self.dataset_id = int(self.service.list_datasets(self.atlas_steward)[0]["id"])

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def identity(self, token_name: str):
        return authenticate(self.database, f"Bearer {DEMO_TOKENS[token_name]}")

    def test_seed_is_idempotent_and_connectors_are_marked_simulated(self) -> None:
        before = self.service.report_summary(self.atlas_admin)["counts"]
        self.service.seed_demo_data()
        after = self.service.report_summary(self.atlas_admin)["counts"]
        self.assertEqual(before["sources"], after["sources"])
        self.assertEqual(before["datasets"], after["datasets"])
        connectors = self.service.list_connectors()
        self.assertEqual({"sample_orders", "sample_support"}, {item["key"] for item in connectors})
        self.assertTrue(all(item["simulated"] for item in connectors))
        self.assertTrue(all(item["storage"] == "in-memory fixture" for item in connectors))

    def test_source_dataset_schema_and_field_classification_complete(self) -> None:
        source = self.service.create_source(self.atlas_steward, {
            "name": "Support fixture for review",
            "connector": "sample_support",
            "owner": "Support Operations",
            "description": "Synthetic support metadata only.",
        })
        self.assertTrue(source["simulated"])
        dataset = self.service.create_dataset(self.atlas_steward, {
            "source_id": source["id"],
            "name": "Synthetic support tickets",
            "owner": "Support Data Team",
            "classification": "confidential",
        })
        self.assertEqual(5, len(dataset["fields"]))
        email_field = next(item for item in dataset["fields"] if item["name"] == "email_example")
        changed = self.service.classify_fields(self.atlas_steward, int(dataset["id"]), {
            "fields": [{"id": email_field["id"], "classification": "restricted", "contains_personal": True, "masking_rule": "redact"}],
        })
        self.assertEqual("restricted", changed[0]["classification"])
        self.assertEqual("redact", changed[0]["masking_rule"])
        self.assertTrue(changed[0]["contains_personal"])
        with self.assertRaises(ValidationError):
            self.service.classify_fields(self.atlas_steward, int(dataset["id"]), {
                "fields": [{"id": email_field["id"], "classification": "internal", "contains_personal": True, "masking_rule": "none"}],
            })

    def test_quality_rules_run_on_synthetic_rows_and_persist_aggregates(self) -> None:
        run = self.service.run_quality(self.atlas_analyst, self.dataset_id)
        self.assertEqual(5, run["row_count"])
        self.assertEqual(4, len(run["results"]))
        self.assertEqual(4, run["failed"])
        self.assertTrue(all("SYN-" not in result["message"] for result in run["results"]))
        history = self.service.list_quality_runs(self.atlas_analyst, self.dataset_id)
        self.assertEqual(run["id"], history[0]["id"])
        self.assertEqual(5, history[0]["row_count"])
        payload_text = json.dumps(history)
        self.assertNotIn("customer_ref\": \"SYN", payload_text)

    def test_custom_quality_rule_is_validated_and_executed(self) -> None:
        created = self.service.create_quality_rule(self.atlas_steward, self.dataset_id, {
            "name": "Order statuses use the local contract",
            "kind": "allowed_values",
            "config": {"field": "status", "values": ["paid", "pending", "cancelled"]},
        })
        self.assertEqual("allowed_values", created["kind"])
        self.assertEqual(["paid", "pending", "cancelled"], created["config"]["values"])
        with self.assertRaises(ValidationError):
            self.service.create_quality_rule(self.atlas_steward, self.dataset_id, {
                "name": "Unknown field rule", "kind": "not_null", "config": {"field": "not_in_schema"},
            })

    def test_request_subject_reference_is_hashed_and_separate_reviewer_is_required(self) -> None:
        subject = "SYNTHETIC-DSAR-42"
        request = self.service.create_privacy_request(self.atlas_steward, {
            "subject_ref": subject,
            "request_type": "access",
            "notes": "Demo contact is person@example.invalid; review the sample record.",
        })
        self.assertEqual("pending_review", request["status"])
        stored = self.database.one("SELECT * FROM privacy_requests WHERE id = ?", (request["id"],))
        self.assertNotIn(subject, json.dumps(dict(stored)))
        self.assertNotIn("person@example.invalid", str(stored["notes"]))
        self.assertIn("[redacted-email]", str(stored["notes"]))
        self.assertTrue(request["subject_ref"].startswith("hmac-sha256:"))
        with self.assertRaises(ConflictError):
            self.service.review_object(self.atlas_steward, "privacy_request", int(request["id"]), "approve")
        decision = self.service.review_object(self.atlas_privacy, "privacy_request", int(request["id"]), "approve", "Reviewed synthetic record.")
        self.assertEqual("approved", decision["status"])
        self.assertEqual(64, len(decision["evidence_hash"]))
        completion = self.service.fulfill_request(self.atlas_privacy, int(request["id"]), {"method": "access_package"})
        self.assertEqual("fulfilled", completion["status"])
        self.assertFalse(completion["source_mutated"])
        self.assertTrue(self.service.verify_audit(self.atlas_privacy)["valid"])

    def test_deletion_request_requires_approval_before_simulated_fulfillment(self) -> None:
        request = self.service.create_privacy_request(self.atlas_steward, {
            "subject_ref": "SYNTHETIC-DELETE-771", "request_type": "deletion", "notes": "Synthetic deletion exercise.",
        })
        with self.assertRaises(ConflictError):
            self.service.fulfill_request(self.atlas_privacy, int(request["id"]), {"method": "deletion_recorded"})
        rejected = self.service.review_object(self.atlas_privacy, "privacy_request", int(request["id"]), "reject", "Needs scope clarification.")
        self.assertEqual("rejected", rejected["status"])
        with self.assertRaises(ConflictError):
            self.service.fulfill_request(self.atlas_privacy, int(request["id"]), {"method": "deletion_recorded"})

    def test_organization_boundary_hides_sources_datasets_and_exports(self) -> None:
        atlas_sources = self.service.list_sources(self.atlas_admin)
        mar_sources = self.service.list_sources(self.mar_admin)
        self.assertTrue(all(item["name"] != "Mar sample support source" for item in atlas_sources))
        self.assertTrue(all(item["name"] != "Sample commerce source" for item in mar_sources))
        with self.assertRaises(NotFoundError):
            self.service.get_dataset(self.mar_admin, self.dataset_id)
        export = self.service.create_export(self.atlas_admin, {"scope": "catalog", "format": "json"})
        with self.assertRaises(NotFoundError):
            self.service.get_export(self.mar_admin, int(export["id"]))

    def test_role_access_policy_applies_to_dataset_reads_and_quality_runs(self) -> None:
        self.assertIn(self.dataset_id, [int(item["id"]) for item in self.service.list_datasets(self.atlas_analyst)])
        self.service.set_access_policy(self.atlas_admin, self.dataset_id, {"role": "analyst", "action": "read", "decision": "deny"})
        self.assertNotIn(self.dataset_id, [int(item["id"]) for item in self.service.list_datasets(self.atlas_analyst)])
        with self.assertRaises(AuthorizationError):
            self.service.get_dataset(self.atlas_analyst, self.dataset_id)
        self.service.set_access_policy(self.atlas_admin, self.dataset_id, {"role": "analyst", "action": "read", "decision": "allow"})
        self.service.set_access_policy(self.atlas_admin, self.dataset_id, {"role": "analyst", "action": "quality.run", "decision": "deny"})
        with self.assertRaises(AuthorizationError):
            self.service.run_quality(self.atlas_analyst, self.dataset_id)

    def test_contract_versions_are_immutable_and_monotonic(self) -> None:
        first = self.service.create_contract(self.atlas_steward, self.dataset_id, {
            "status": "draft", "contract": {"fields": ["order_id", "amount"], "change": "initial"},
        })
        second = self.service.create_contract(self.atlas_steward, self.dataset_id, {
            "status": "active", "contract": {"fields": ["order_id", "amount", "status"], "change": "add status"},
        })
        self.assertEqual(2, first["version"])
        self.assertEqual(3, second["version"])
        versions = self.service.list_contracts(self.atlas_admin, self.dataset_id)
        self.assertEqual([1, 2, 3], [item["version"] for item in versions])

    def test_glossary_lineage_and_cycle_validation(self) -> None:
        term = self.service.create_glossary_term(self.atlas_steward, {
            "name": "Settlement marker", "definition": "A synthetic status used to explain sample processing.",
        })
        linked = self.service.link_glossary_term(self.atlas_steward, self.dataset_id, {"term_id": term["id"]})
        self.assertTrue(linked["linked"])
        source = self.service.create_source(self.atlas_steward, {
            "name": "Second simulated orders source", "connector": "sample_orders", "owner": "Data Operations",
        })
        downstream = self.service.create_dataset(self.atlas_steward, {
            "source_id": source["id"], "name": "Synthetic derived orders", "owner": "Commerce Data Team",
        })
        edge = self.service.create_lineage(self.atlas_steward, {
            "upstream_id": self.dataset_id, "downstream_id": downstream["id"], "transformation": "Filter cancelled orders.",
        })
        self.assertEqual(self.dataset_id, edge["upstream_id"])
        with self.assertRaises(ConflictError):
            self.service.create_lineage(self.atlas_steward, {
                "upstream_id": downstream["id"], "downstream_id": self.dataset_id, "transformation": "Cycle test.",
            })

    def test_consent_and_privacy_exports_are_minimized_and_audited(self) -> None:
        subject = "SYNTHETIC-CONSENT-EXAMPLE-4"
        consent = self.service.create_consent(self.atlas_steward, {
            "subject_ref": subject, "purpose": "Support quality review", "status": "granted", "duration_days": 30,
        })
        self.assertNotIn(subject, json.dumps(self.service.list_consent(self.atlas_steward)))
        request = self.service.create_privacy_request(self.atlas_steward, {
            "subject_ref": subject, "request_type": "access", "notes": "Synthetic access exercise.",
        })
        export = self.service.create_export(self.atlas_steward, {"scope": "privacy", "format": "json"})
        downloaded = self.service.get_export(self.atlas_steward, int(export["id"]))
        self.assertNotIn(subject, downloaded["payload"])
        self.assertIn(f"hmac-sha256:{request['subject_ref'].split(':')[-1]}", downloaded["payload"])
        self.assertEqual(64, len(downloaded["sha256"]))
        self.assertTrue(self.service.verify_audit(self.atlas_steward)["valid"])
        self.assertIsNotNone(consent["expires_at"])

    def test_analyst_cannot_export_privacy_scope_or_see_request_details(self) -> None:
        self.service.create_privacy_request(self.atlas_steward, {
            "subject_ref": "SYNTHETIC-ROLE-CHECK-6", "request_type": "access",
        })
        self.assertEqual([], self.service.dashboard(self.atlas_analyst)["requests"])
        self.assertEqual([], self.service.list_governance(self.atlas_analyst).get("approvals", []))
        with self.assertRaises(AuthorizationError):
            self.service.create_export(self.atlas_analyst, {"scope": "privacy", "format": "json"})

    def test_assessment_and_exception_decisions_are_evidenced(self) -> None:
        assessment = self.service.create_impact_assessment(self.atlas_steward, {
            "dataset_id": self.dataset_id, "title": "Synthetic privacy impact review", "risk_level": "medium",
            "controls": "Local fixture only; keyed references and role approval.",
        })
        exception = self.service.create_exception(self.atlas_steward, {
            "dataset_id": self.dataset_id, "category": "Temporary test exception",
            "justification": "Synthetic training workflow.",
            "expires_at": (datetime.now(UTC) + timedelta(days=7)).isoformat(),
        })
        review_assessment = self.service.review_object(self.atlas_privacy, "impact_assessment", int(assessment["id"]), "approve")
        review_exception = self.service.review_object(self.atlas_privacy, "exception", int(exception["id"]), "reject")
        self.assertEqual("approved", review_assessment["status"])
        self.assertEqual("rejected", review_exception["status"])
        approvals = self.service.list_approvals(self.atlas_admin)
        self.assertGreaterEqual(len(approvals), 2)
        self.assertTrue(all(len(item["evidence_hash"]) == 64 for item in approvals))

    def test_retention_purge_reanchors_audit_chain(self) -> None:
        old_time = (datetime.now(UTC) - timedelta(days=5)).isoformat(timespec="seconds")
        with patch("govprivacy.db.utc_now", return_value=old_time):
            self.database.record_audit(
                org_id=self.atlas_admin.org_id,
                actor_id=self.atlas_admin.id,
                action="synthetic.old_event",
                entity_type="fixture",
                entity_id="old",
                summary={"message": "synthetic history"},
            )
        self.assertTrue(self.service.verify_audit(self.atlas_admin)["valid"])
        self.service.set_retention(self.atlas_admin, {"retention_days": 1})
        result = self.service.purge_expired(self.atlas_admin)
        self.assertGreaterEqual(result["removed_counts"]["audit_events"], 1)
        self.assertTrue(self.service.verify_audit(self.atlas_admin)["valid"])
        checkpoint = self.database.one("SELECT anchor_hash FROM audit_checkpoints WHERE org_id = ?", (self.atlas_admin.org_id,))
        self.assertEqual(64, len(checkpoint["anchor_hash"]))

    def test_tampered_audit_summary_is_detected(self) -> None:
        self.service.create_glossary_term(self.atlas_steward, {
            "name": "Quality signal", "definition": "Synthetic evidence for a local test.",
        })
        event = self.database.one("SELECT id FROM audit_events WHERE org_id = ? ORDER BY id DESC LIMIT 1", (self.atlas_admin.org_id,))
        self.database.execute("UPDATE audit_events SET summary_json = '{}' WHERE id = ?", (event["id"],))
        verification = self.service.verify_audit(self.atlas_admin)
        self.assertFalse(verification["valid"])
        self.assertEqual(event["id"], verification["broken_event_id"])

    def test_fixture_rows_are_copies_and_contain_reserved_synthetic_addresses(self) -> None:
        rows = run_fixture("sample_support")
        rows[0]["priority"] = "changed"
        again = run_fixture("sample_support")
        self.assertEqual("normal", again[0]["priority"])
        self.assertTrue(all(str(row["email_example"]).endswith("@example.invalid") for row in again))
        self.assertTrue(all("@" not in str(row["contact_ref"]) for row in again))


if __name__ == "__main__":
    unittest.main()
