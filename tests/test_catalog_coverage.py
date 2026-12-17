"""Coverage diagnostics use scoped metadata and report incomplete scans."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from dgpp.coverage import CHECKS, assess_coverage
from dgpp.models import AuthenticationError
from dgpp.service import GovernanceService


def dataset(identifier="dataset-a", classification="personal"):
    return {
        "id": identifier,
        "owner": "Demo steward",
        "fields": [{"name": "tag", "classification": classification}],
    }


class CoverageCalculationTests(unittest.TestCase):
    def test_empty_catalog_has_no_fabricated_success(self):
        result = assess_coverage({}, {})
        self.assertEqual(0, result["dataset_count"])
        self.assertEqual(0, result["datasets_with_gaps"])
        self.assertEqual({name: 0 for name in CHECKS}, result["missing_counts"])
        self.assertEqual([], result["datasets"])

    def test_missing_controls_are_counted_individually(self):
        result = assess_coverage({"datasets": [dataset()]}, {"datasets": 1})
        self.assertEqual(1, result["dataset_count"])
        self.assertEqual(1, result["datasets_with_gaps"])
        checks = result["datasets"][0]["checks"]
        self.assertTrue(checks["owner_present"])
        self.assertTrue(checks["fields_classified"])
        self.assertFalse(checks["contract_present"])
        self.assertFalse(checks["quality_rule_present"])
        self.assertFalse(checks["quality_run_present"])
        self.assertFalse(checks["access_policy_present"])
        self.assertFalse(checks["sensitive_fields_masked"])
        self.assertEqual(1, result["missing_counts"]["quality_rule_present"])

    def test_controls_must_reference_the_correct_dataset(self):
        records = {
            "datasets": [dataset("first"), dataset("second")],
            "contracts": [{"dataset_id": "first", "status": "active"}],
            "quality_rules": [{"dataset_id": "first", "field": "tag", "enabled": True}],
            "quality_runs": [{"dataset_id": "first", "rule_count": 1}],
            "access_policies": [{"dataset_id": "first"}],
            "masking_policies": [{"dataset_id": "first", "field": "tag", "mode": "redact"}],
        }
        result = assess_coverage(records, {})
        indexed = {item["dataset_id"]: item for item in result["datasets"]}
        self.assertEqual([], indexed["first"]["missing"])
        self.assertIn("contract_present", indexed["second"]["missing"])
        self.assertIn("sensitive_fields_masked", indexed["second"]["missing"])
        self.assertEqual(1, result["datasets_with_gaps"])

    def test_disabled_or_unknown_field_rules_do_not_satisfy_coverage(self):
        records = {
            "datasets": [dataset()],
            "quality_rules": [
                {"dataset_id": "dataset-a", "field": "tag", "enabled": False},
                {"dataset_id": "dataset-a", "field": "missing", "enabled": True},
            ],
            "quality_runs": [{"dataset_id": "dataset-a", "rule_count": 0}],
        }
        checks = assess_coverage(records, {})["datasets"][0]["checks"]
        self.assertFalse(checks["quality_rule_present"])
        self.assertFalse(checks["quality_run_present"])

    def test_masking_is_required_only_for_sensitive_fields(self):
        public = dataset("public", "public")
        private = dataset("private", "personal")
        records = {"datasets": [public, private]}
        checks = {item["dataset_id"]: item["checks"] for item in assess_coverage(records, {})["datasets"]}
        self.assertTrue(checks["public"]["sensitive_fields_masked"])
        self.assertFalse(checks["private"]["sensitive_fields_masked"])
        records["masking_policies"] = [{"dataset_id": "private", "field": "tag", "mode": "redact"}]
        updated = assess_coverage(records, {})["datasets"][1]["checks"]
        self.assertTrue(updated["sensitive_fields_masked"])

    def test_missing_fields_and_unknown_classification_are_not_complete(self):
        first = {"id": "empty", "owner": "", "fields": []}
        second = dataset("unknown", "unsupported")
        result = assess_coverage({"datasets": [first, second]}, {})
        self.assertEqual(2, result["missing_counts"]["fields_classified"])
        self.assertEqual(1, result["missing_counts"]["owner_present"])

    def test_scan_limit_is_explicit_for_each_truncated_collection(self):
        records = {"datasets": [dataset()], "contracts": []}
        totals = {"datasets": 501, "contracts": 500, "quality_rules": 0}
        result = assess_coverage(records, totals)
        self.assertEqual({"total": 501, "examined": 1}, result["truncated_collections"]["datasets"])
        self.assertEqual({"total": 500, "examined": 0}, result["truncated_collections"]["contracts"])
        self.assertNotIn("quality_rules", result["truncated_collections"])

    def test_report_does_not_copy_names_or_source_values(self):
        item = dataset()
        item["name"] = "Example private metadata"
        item["fields"][0]["example"] = "synthetic-value-123"
        serialized = json.dumps(assess_coverage({"datasets": [item]}, {}))
        self.assertNotIn("Example private metadata", serialized)
        self.assertNotIn("synthetic-value-123", serialized)
        self.assertNotIn('"tag"', serialized)


class CoverageServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.service = GovernanceService(str(Path(self.temporary.name) / "coverage.db"))
        token, _ = self.service.auth.login(self.service.accounts["steward"], "demo-only-2026")
        self.steward = self.service.principal(token)
        token, _ = self.service.auth.login(self.service.accounts["viewer-other"], "demo-only-2026")
        self.other = self.service.principal(token)

    def tearDown(self):
        self.service.storage.close()
        self.temporary.cleanup()

    def test_service_uses_authenticated_organization(self):
        source = self.service.create_source(self.steward, {
            "name": "Coverage fixture", "connector_id": "synthetic_csv", "owner": "Demo steward",
        })
        created = self.service.create_dataset(self.steward, {
            "name": "Coverage dataset", "source_id": source["id"],
            "fields": [{"name": "record_key", "type": "identifier", "classification": "internal"}],
        })
        own = self.service.catalog_coverage(self.steward)
        foreign = self.service.catalog_coverage(self.other)
        self.assertIn(created["id"], [item["dataset_id"] for item in own["datasets"]])
        self.assertNotIn(created["id"], [item["dataset_id"] for item in foreign["datasets"]])
        self.assertEqual(0, foreign["dataset_count"])

    def test_anonymous_session_cannot_invoke_service(self):
        with self.assertRaises(AuthenticationError):
            self.service.principal(None)


if __name__ == "__main__":
    unittest.main()
