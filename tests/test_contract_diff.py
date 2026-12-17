"""Contract comparison tests covering schema changes and tenant boundaries."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from dgpp.contract_diff import compare_contracts
from dgpp.models import NotFoundError, ValidationError
from dgpp.service import GovernanceService


def field(name: str, kind: str = "text", label: str = "internal") -> dict[str, str]:
    return {"name": name, "type": kind, "classification": label}


def contract(version: int, schema: list[dict[str, str]], dataset: str = "dataset") -> dict:
    return {"id": f"contract-{version}", "dataset_id": dataset, "version": version, "schema": schema}


class ContractComparisonTests(unittest.TestCase):
    def test_same_schema_ignores_field_order(self):
        first = contract(1, [field("alpha"), field("beta")])
        second = contract(2, [field("beta"), field("alpha")])
        result = compare_contracts(first, second)
        self.assertEqual([], result["changes"])
        self.assertEqual("no_breaking_change_detected", result["summary"]["compatibility"])
        self.assertFalse(result["summary"]["classification_review"])

    def test_added_field_is_visible_without_automatic_breaking_verdict(self):
        result = compare_contracts(
            contract(1, [field("alpha")]),
            contract(2, [field("alpha"), field("beta", "number")]),
        )
        self.assertEqual(1, result["summary"]["added"])
        self.assertEqual("beta", result["changes"][0]["field"])
        self.assertEqual("number", result["changes"][0]["after"]["type"])
        self.assertEqual("no_breaking_change_detected", result["summary"]["compatibility"])

    def test_removed_field_requires_engineering_review(self):
        result = compare_contracts(
            contract(1, [field("alpha"), field("beta")]),
            contract(2, [field("beta")]),
        )
        self.assertEqual("removed", result["changes"][0]["kind"])
        self.assertIsNone(result["changes"][0]["after"])
        self.assertEqual("review_required", result["summary"]["compatibility"])

    def test_type_and_classification_are_reported_independently(self):
        result = compare_contracts(
            contract(1, [field("alpha", "text", "internal")]),
            contract(2, [field("alpha", "number", "personal")]),
        )
        self.assertEqual(["type_changed", "classification_increased"], [x["kind"] for x in result["changes"]])
        self.assertEqual(2, result["summary"]["total"])
        self.assertTrue(result["summary"]["classification_review"])
        self.assertEqual("review_required", result["summary"]["compatibility"])

    def test_reduced_classification_requires_human_review(self):
        result = compare_contracts(
            contract(1, [field("alpha", label="personal")]),
            contract(2, [field("alpha", label="public")]),
        )
        self.assertEqual(1, result["summary"]["classification_decreased"])
        self.assertTrue(result["summary"]["classification_review"])
        self.assertNotIn("compliant", str(result))

    def test_comparison_rejects_unrelated_or_reverse_versions(self):
        first = contract(1, [field("alpha")])
        second = contract(2, [field("alpha")], "another-dataset")
        with self.assertRaises(ValidationError):
            compare_contracts(first, second)
        with self.assertRaises(ValidationError):
            compare_contracts(first, first)
        with self.assertRaises(ValidationError):
            compare_contracts(contract(3, [field("alpha")]), first)

    def test_invalid_schemas_and_versions_are_rejected(self):
        first = contract(1, [field("alpha")])
        for invalid in ([], [field("alpha"), field("alpha")], [field("alpha", label="secret")]):
            with self.subTest(schema=invalid), self.assertRaises(ValidationError):
                compare_contracts(first, contract(2, invalid))
        for invalid_version in (True, 0, "2"):
            with self.subTest(version=invalid_version), self.assertRaises(ValidationError):
                compare_contracts(first, contract(invalid_version, [field("alpha")]))

    def test_changes_are_deterministically_sorted(self):
        result = compare_contracts(
            contract(1, [field("zeta"), field("alpha"), field("common")]),
            contract(2, [field("omega"), field("beta"), field("common", "number")]),
        )
        self.assertEqual(["alpha", "zeta", "beta", "omega", "common"], [x["field"] for x in result["changes"]])


class ContractComparisonServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dgpp-contracts-")
        self.service = GovernanceService(str(Path(self.temporary.name) / "demo.db"))
        self.addCleanup(self.temporary.cleanup)
        self.addCleanup(self.service.storage.close)
        admin_token, _ = self.service.auth.login(self.service.accounts["admin"], "demo-only-2026")
        other_token, _ = self.service.auth.login(self.service.accounts["viewer-other"], "demo-only-2026")
        self.admin = self.service.principal(admin_token)
        self.other = self.service.principal(other_token)
        source = self.service.create_source(self.admin, {"name": "Synthetic source", "connector_id": "synthetic_csv"})
        self.dataset = self.service.create_dataset(self.admin, {
            "name": "Synthetic dataset", "source_id": source["id"],
            "fields": [field("record_key"), field("region_code")],
        })
        self.first = self.service.create_contract(self.admin, {
            "dataset_id": self.dataset["id"], "change_note": "First version",
        })
        self.service.classify_dataset(self.admin, self.dataset["id"], {
            "classifications": {"region_code": "confidential"},
        })
        self.second = self.service.create_contract(self.admin, {
            "dataset_id": self.dataset["id"], "change_note": "Classification review",
        })

    def test_comparison_reads_immutable_versions_and_audits_action(self):
        result = self.service.compare_contract_versions(self.admin, {
            "before_id": self.first["id"], "after_id": self.second["id"],
        })
        self.assertEqual(1, result["summary"]["classification_increased"])
        self.assertEqual(self.dataset["id"], result["dataset_id"])
        events = self.service.storage.audit_events(self.admin.organization_id)
        self.assertEqual("contract.compared", events[-1]["action"])
        self.assertTrue(self.service.storage.verify_audit(self.admin.organization_id)[0])

    def test_other_organization_cannot_compare_contracts(self):
        with self.assertRaises(NotFoundError):
            self.service.compare_contract_versions(self.other, {
                "before_id": self.first["id"], "after_id": self.second["id"],
            })

    def test_wrong_dataset_contract_is_rejected(self):
        source_id = self.dataset["source_id"]
        another = self.service.create_dataset(self.admin, {
            "name": "Another synthetic dataset", "source_id": source_id,
            "fields": [field("record_key")],
        })
        version = self.service.create_contract(self.admin, {
            "dataset_id": another["id"], "change_note": "Independent schema",
        })
        with self.assertRaises(ValidationError):
            self.service.compare_contract_versions(self.admin, {
                "before_id": self.first["id"], "after_id": version["id"],
            })


if __name__ == "__main__":
    unittest.main()
