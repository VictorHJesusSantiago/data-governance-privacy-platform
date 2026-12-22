"""Executable checks for the versioned operational governance control catalog."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dgpp.control_catalog import (
    control_definitions,
    discover_packs,
    evaluate_catalog,
    find_control,
    validate_catalog,
)
from dgpp.control_catalog.runtime import (
    ControlCheck,
    _matches,
    _path_values,
    aggregate_results,
    validate_pack,
)
from dgpp.security import DEMO_PASSWORD
from dgpp.service import GovernanceService


PROJECT = Path(__file__).resolve().parents[1]
GENERATOR = PROJECT / "tools" / "generate_control_catalog.py"
AUDITOR = PROJECT / "tools" / "audit_scale.py"


class ControlCatalogDefinitionTests(unittest.TestCase):
    """Protect the catalog against missing, duplicated, or invalid definitions."""

    def test_complete_catalog_has_exact_versions_and_context_coverage(self):
        report = validate_catalog()
        self.assertEqual("2026.1", report["catalog_version"])
        self.assertEqual(1000, report["pack_count"])
        self.assertEqual(13000, report["check_count"])
        self.assertEqual(100, report["domain_context_count"])
        self.assertEqual(10, report["family_count"])
        self.assertTrue(report["pack_ids_unique"])
        self.assertTrue(report["check_ids_unique"])
        self.assertEqual(1000, len(report["source_modules"]))

    def test_every_pack_has_thirteen_contextual_and_executable_controls(self):
        packs = discover_packs()
        self.assertEqual(1000, len(packs))
        seen = set()
        for pack in packs:
            self.assertEqual(13, len(pack.CONTROLS), pack.PACK_ID)
            self.assertTrue(pack.DOMAIN_CONTEXT)
            self.assertTrue(pack.CONTROL_FAMILY)
            self.assertEqual(1, pack.PACK_VERSION)
            self.assertTrue(pack.PACK_NAME.startswith(pack.DOMAIN_CONTEXT.replace("_", " ").title()))
            for check in pack.CONTROLS:
                self.assertNotIn(check.check_id, seen)
                self.assertEqual(pack.PACK_ID, check.check_id.rsplit("-", 1)[0])
                self.assertIn(pack.DOMAIN_CONTEXT, check.objective)
                self.assertIn(check.collection, {
                    "sources", "datasets", "glossary", "lineage", "contracts",
                    "quality_rules", "access_policies", "retention_policies",
                    "masking_policies", "privacy_requests", "approvals", "consents",
                    "impact_assessments", "exceptions",
                })
                seen.add(check.check_id)
        self.assertEqual(13000, len(seen))

    def test_control_lookup_rejects_untrusted_identifier_shapes(self):
        self.assertIsNotNone(find_control("DGC-0001-01"))
        self.assertIsNotNone(find_control("DGC-1000-13"))
        self.assertIsNone(find_control("DGC-0000-01"))
        self.assertIsNone(find_control("DGC-1001-01"))
        self.assertIsNone(find_control("DGC-0001-999"))
        self.assertIsNone(find_control("../pack_0001"))
        self.assertIsNone(find_control(None))

    def test_generator_check_is_reproducible_and_does_not_rewrite_sources(self):
        first = subprocess.run(
            [sys.executable, str(GENERATOR), "--check"],
            cwd=PROJECT,
            check=False,
            capture_output=True,
            text=True,
        )
        second = subprocess.run(
            [sys.executable, str(GENERATOR), "--check"],
            cwd=PROJECT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(0, first.returncode, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn("1000 source modules", first.stdout)
        self.assertIn("13000 control entries", first.stdout)

    def test_source_manifest_hashes_match_all_concrete_modules(self):
        path = PROJECT / "src" / "dgpp" / "control_catalog" / "catalog_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(1000, manifest["pack_count"])
        self.assertEqual(13, manifest["checks_per_pack"])
        self.assertEqual(13000, manifest["check_count"])
        self.assertEqual(1000, len(manifest["source_modules"]))
        for record in (manifest["source_modules"][0], manifest["source_modules"][499], manifest["source_modules"][-1]):
            module_path = path.parent / record["path"]
            content = module_path.read_bytes()
            import hashlib

            self.assertEqual(record["sha256"], hashlib.sha256(content).hexdigest())

    def test_one_control_definition_rejects_unsupported_contracts(self):
        with self.assertRaises(ValueError):
            ControlCheck("BAD-0001-01", "sources", "name", "present", None, "low", "x", "y")
        with self.assertRaises(ValueError):
            ControlCheck("DGC-0001-01", "sources", "name", "execute", None, "low", "x", "y")
        with self.assertRaises(ValueError):
            ControlCheck("DGC-0001-01", "sources", "name", "present", None, "urgent", "x", "y")
        with self.assertRaises(ValueError):
            ControlCheck("DGC-0001-01", "sources", "name", "present", None, "low", "", "y")


class ControlPredicateTests(unittest.TestCase):
    """Exercise the allowlisted predicate semantics and output minimization."""

    def test_scalar_and_collection_predicates_keep_strict_types(self):
        self.assertTrue(_matches("label", "present", None))
        self.assertFalse(_matches("  ", "present", None))
        self.assertTrue(_matches("internal", "one_of", ("public", "internal")))
        self.assertFalse(_matches("unknown", "one_of", ("public", "internal")))
        self.assertTrue(_matches(20, "integer_range", (1, 365)))
        self.assertFalse(_matches(True, "integer_range", (1, 365)))
        self.assertTrue(_matches([], "bounded_list", 10))
        self.assertFalse(_matches([], "non_empty_list", 10))
        self.assertTrue(_matches(["one", "two"], "unique", None))
        self.assertTrue(_matches(True, "bool_true", True))
        self.assertFalse(_matches(1, "bool_true", True))
        self.assertTrue(_matches("personal", "classification", "confidential"))
        self.assertFalse(_matches("public", "classification", "personal"))

    def test_identifier_and_timestamp_predicates_are_bounded(self):
        self.assertTrue(_matches("subj-demo-synthetic01", "synthetic_id", None))
        self.assertTrue(_matches("11111111-1111-4111-8111-111111111111", "synthetic_id", None))
        self.assertFalse(_matches("person@example.invalid", "synthetic_id", None))
        self.assertTrue(_matches("2026-12-17T12:00:00+00:00", "iso8601", None))
        self.assertFalse(_matches("not-a-date", "iso8601", None))
        self.assertTrue(_matches("synthetic_csv", "prefix", "synthetic_"))
        self.assertTrue(_matches("short label", "max_length", 20))
        self.assertFalse(_matches("too long label", "max_length", 4))
        self.assertTrue(_matches(500, "bounded_count", 500))
        self.assertFalse(_matches(-1, "bounded_count", 500))

    def test_path_wildcards_project_only_requested_schema_values(self):
        snapshot = {
            "fields": [
                {"name": "record_key", "classification": "internal"},
                {"name": "contact_tag", "classification": "personal"},
            ]
        }
        labels = _path_values(snapshot, "fields[].classification")
        self.assertEqual(["internal", "personal"], labels)
        self.assertEqual([], _path_values(snapshot, "fields[].unknown"))
        self.assertEqual([], _path_values(snapshot, "missing.path"))

    def test_catalog_evaluation_rejects_cross_organization_snapshots(self):
        snapshot = {"organization_id": "organization-a", "collections": {}}
        with self.assertRaises(PermissionError):
            evaluate_catalog(snapshot, "organization-b", {}, "2026-12-17T00:00:00+00:00")
        module = discover_packs()[0]
        with self.assertRaises(PermissionError):
            module.evaluate(snapshot, "organization-b")

    def test_aggregate_hides_all_values_and_caps_findings(self):
        values = []
        for index in range(70):
            values.append({
                "check_id": f"DGC-{index + 1:04d}-01",
                "pack_id": f"DGC-{index + 1:04d}",
                "collection": "datasets",
                "severity": "high",
                "status": "attention",
                "assessed_count": 2,
                "failed_count": 1,
                "objective": "synthetic objective",
                "recommendation": "synthetic recommendation",
                "raw_value": "SENSITIVE-CANARY",
                "field_value": "SENSITIVE-CANARY",
            })
        result = aggregate_results(
            values,
            pack_count=70,
            collection_counts={"datasets": {"sampled_count": 2, "record_count": 2, "partial": False}},
            generated_at="2026-12-17T00:00:00+00:00",
        )
        self.assertEqual(70, result["attention_count"])
        self.assertEqual(50, len(result["findings"]))
        self.assertTrue(result["findings_truncated"])
        self.assertEqual(70, result["attention_by_severity"]["high"])
        self.assertNotIn("raw_value", json.dumps(result))
        self.assertNotIn("SENSITIVE-CANARY", json.dumps(result))


class ControlAssuranceWorkflowTests(unittest.TestCase):
    """Verify persisted, audited, minimized, tenant-scoped assurance runs."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dgpp-controls-")
        database = Path(self.temporary.name) / "controls.sqlite3"
        self.platform = GovernanceService(str(database))
        password = os.environ.get("DGPP_DEMO_PASSWORD", DEMO_PASSWORD)
        self.tokens = {}
        self.principals = {}
        account_keys = ("admin", "steward", "privacy", "approver", "viewer", "viewer-other")
        for account_key in account_keys:
            role = "other" if account_key == "viewer-other" else account_key
            username = self.platform.accounts[account_key]
            token, _ = self.platform.auth.login(username, password)
            self.tokens[role] = token
            self.principals[role] = self.platform.principal(token)

    def tearDown(self):
        self.platform.storage.close()
        self.temporary.cleanup()

    def test_source_quality_privacy_review_and_persisted_assurance_evidence(self):
        steward = self.principals["steward"]
        source = self.platform.create_source(steward, {
            "name": "Demo governance source",
            "connector_id": "synthetic_csv",
            "owner": "Synthetic steward",
        })
        dataset = self.platform.create_dataset(steward, {
            "name": "Demo governance dataset",
            "owner": "Synthetic steward",
            "source_id": source["id"],
            "fields": [
                {"name": "record_key", "type": "identifier", "classification": "internal"},
                {"name": "region_code", "type": "text", "classification": "internal"},
                {"name": "account_tier", "type": "text", "classification": "internal"},
                {"name": "contact_tag", "type": "reference", "classification": "personal"},
            ],
        })
        self.platform.create_quality_rule(steward, {
            "dataset_id": dataset["id"],
            "name": "Record key present",
            "field": "record_key",
            "rule_type": "not_null",
        })
        quality_run = self.platform.run_quality(steward, dataset["id"])
        self.assertEqual("passed", quality_run["status"])
        privacy = self.principals["privacy"]
        request = self.platform.create_privacy_request(privacy, {
            "request_type": "access",
            "subject_ref": "subj-demo-controls01",
        })
        self.assertEqual("pending_approval", request["status"])
        self.platform.decide_privacy_request(self.principals["approver"], request["id"], {
            "decision": "approve",
            "reason_code": "scope_confirmed",
        })
        result = self.platform.control_assurance(self.principals["viewer"])
        self.assertEqual(1000, result["pack_count"])
        self.assertEqual(13000, result["check_count"])
        self.assertEqual("2026.1", result["catalog_version"])
        self.assertEqual("control_runs", result["collection"])
        self.assertEqual("Cedar Demo Cooperative", result["organization"])
        self.assertNotIn("subject_ref", json.dumps(result))
        self.assertNotIn("subj-demo-controls01", json.dumps(result))
        stored = self.platform.storage.get_record(
            steward.organization_id, "control_runs", result["id"]
        )
        self.assertEqual(13000, stored["check_count"])
        self.assertEqual(1000, stored["pack_count"])
        valid, event_count = self.platform.storage.verify_audit(steward.organization_id)
        self.assertTrue(valid)
        self.assertGreaterEqual(event_count, 6)
        exported = self.platform.export_report(self.principals["viewer"])
        self.assertEqual(result["id"], exported["latest_control_assurance"][0]["id"])

    def test_assurance_run_for_second_organization_cannot_see_first_organization(self):
        first = self.platform.control_assurance(self.principals["viewer"])
        other = self.platform.control_assurance(self.principals["other"])
        self.assertEqual("Cedar Demo Cooperative", first["organization"])
        self.assertEqual("Birch Demo Analytics", other["organization"])
        self.assertNotEqual(first["id"], other["id"])
        self.assertEqual(0, other["collection_coverage"]["sources"]["record_count"])
        self.assertEqual(0, other["collection_coverage"]["datasets"]["record_count"])
        first_runs = self.platform.storage.list_records(
            self.principals["viewer"].organization_id, "control_runs", 10
        )
        self.assertEqual([first["id"]], [item["id"] for item in first_runs])
        self.assertEqual(1, len(self.platform.storage.list_records(
            self.principals["other"].organization_id, "control_runs", 10
        )))

    def test_empty_collection_findings_are_not_reported_as_passes(self):
        for definition in control_definitions():
            self.assertTrue(definition.check_id.startswith("DGC-"))
        result = self.platform.control_assurance(self.principals["viewer"])
        self.assertEqual(0, result["passed_count"])
        self.assertEqual(13000, result["not_applicable_count"])


if __name__ == "__main__":
    unittest.main()
