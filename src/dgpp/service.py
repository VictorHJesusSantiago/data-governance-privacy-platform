"""Application workflows for inventory, quality, policies, and privacy evidence."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from .connectors import mask_value, public_connectors, read_synthetic_rows
from .coverage import COLLECTIONS as COVERAGE_COLLECTIONS, assess_coverage
from .control_catalog import evaluate_catalog
from .contract_diff import compare_contracts
from .lineage_impact import analyze_lineage
from .lineage_graph import LineageGraph, MAX_LINEAGE_RECORDS
from .models import (
    CLASSIFICATIONS,
    COLLECTIONS,
    DECISIONS,
    DECISION_REASONS,
    QUALITY_TYPES,
    REQUEST_TYPES,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    Principal,
    ValidationError,
    clean_text,
    new_id,
    optional_text,
    require_enum,
    require_object,
    utc_now,
    validate_classifications,
    validate_days,
    validate_fields,
    validate_name,
    validate_string_list,
    validate_subject_reference,
)
from .security import Authenticator, seed_demo_users
from .storage import Storage, encode_json


CLASSIFICATION_RANK = {"public": 0, "internal": 1, "confidential": 2, "personal": 3}
POLICY_MODES = {"redact", "partial", "tokenize"}


class GovernanceService:
    """Tenant-aware domain service; the principal is the sole tenant authority."""

    def __init__(self, database: str | None = None):
        self.storage = Storage(database)
        self.accounts = seed_demo_users(self.storage)
        self.auth = Authenticator(self.storage)
        self._mask_secret = secrets.token_bytes(32)

    def principal(self, bearer: str | None) -> Principal:
        """Resolve a current session; submitted organization ids are never accepted."""

        return self.auth.authenticate(bearer)

    def _require(self, principal: Principal, capability: str) -> None:
        self.auth.require(principal, capability)

    def _get(self, principal: Principal, collection: str, record_id: str) -> dict[str, Any]:
        item = self.storage.get_record(principal.organization_id, collection, record_id)
        if item is None:
            raise NotFoundError("record not found")
        return item

    def _audit(
        self,
        principal: Principal,
        action: str,
        resource: str,
        record_id: str,
        extra: dict[str, Any] | None = None,
        connection=None,
    ) -> dict[str, Any]:
        """Keep audit metadata low-risk: identifiers, state labels, and counts only."""

        metadata = {"record_id": record_id}
        if extra:
            metadata.update(extra)
        return self.storage.append_audit(
            principal.organization_id,
            principal.user_id,
            action,
            resource,
            metadata,
            connection,
        )

    def collections(self, principal: Principal) -> dict[str, list[dict[str, Any]]]:
        """Return the complete governance workspace with tenant filtering in storage."""

        self._require(principal, "read")
        sensitive = {"consents", "privacy_requests", "approvals", "impact_assessments"}
        return {
            collection: self.storage.list_records(principal.organization_id, collection)
            for collection in sorted(COLLECTIONS)
            if collection not in sensitive or principal.role in {"admin", "privacy", "approver"}
        }

    def dashboard(self, principal: Principal) -> dict[str, Any]:
        """Provide count-only operational signals without exposing subject references."""

        self._require(principal, "read")
        counts = self.storage.organization_summary(principal.organization_id)
        pending = sum(
            item.get("status") == "pending_approval"
            for item in self.storage.list_records(principal.organization_id, "privacy_requests")
        )
        latest_runs = self.storage.list_records(principal.organization_id, "quality_runs", 12)
        audit_ok, verified_events = self.storage.verify_audit(principal.organization_id)
        return {
            "organization": self._organization_name(principal.organization_id),
            "role": principal.role,
            "counts": counts,
            "pending_approvals": pending,
            "latest_quality_runs": latest_runs,
            "audit_chain": {"valid": audit_ok, "verified_events": verified_events},
            "connectors": public_connectors(),
        }

    def catalog_coverage(self, principal: Principal) -> dict[str, Any]:
        """Assess bounded catalog metadata within the authenticated organization."""

        self._require(principal, "read")
        totals = self.storage.organization_summary(principal.organization_id)
        records = {
            name: self.storage.list_records(principal.organization_id, name, 500)
            for name in COVERAGE_COLLECTIONS
        }
        return assess_coverage(records, totals)

    @staticmethod
    def _minimize_control_metadata(key: str, value: Any) -> Any:
        """Replace free text with a shape or keyed-independent digest before analysis."""

        if key in {"name", "term"} and isinstance(value, str):
            return hashlib.sha256(value.strip().casefold().encode("utf-8")).hexdigest()
        if key == "owner":
            return "assigned" if isinstance(value, str) and value.strip() else ""
        if key in {"definition", "change_note", "purpose", "scope_note", "field"}:
            if isinstance(value, str):
                return "x" * min(len(value.strip()), 500)
            return value
        if key in {"allowed_values", "related_terms"} and isinstance(value, list):
            return [
                hashlib.sha256(str(item).casefold().encode("utf-8")).hexdigest()
                for item in value[:64]
            ]
        return value

    def control_assurance(self, principal: Principal) -> dict[str, Any]:
        """Run the local versioned controls on projected tenant metadata only."""

        self._require(principal, "report.export")
        controls = {
            "sources": ("name", "owner", "connector_id", "simulated", "status"),
            "datasets": ("name", "owner", "source_id", "connector_id", "classification", "fields", "domain"),
            "glossary": ("term", "definition", "owner", "classification", "related_terms"),
            "lineage": ("source_id", "dataset_id", "operation"),
            "contracts": ("dataset_id", "version", "status", "schema", "created_by", "change_note"),
            "quality_rules": ("dataset_id", "field", "rule_type", "enabled", "minimum", "allowed_values", "name"),
            "quality_runs": ("dataset_id", "row_count", "rule_count", "score", "status"),
            "access_policies": ("name", "dataset_id", "roles", "maximum_classification", "purpose", "status"),
            "retention_policies": ("name", "target_collection", "retention_days", "status", "scope_note"),
            "masking_policies": ("name", "dataset_id", "field", "mode", "purpose", "status"),
            "consents": ("status", "captured_at"),
            "privacy_requests": ("request_type", "status", "received_at", "due_in_days", "approval_id", "evidence_id"),
            "impact_assessments": ("dataset_id", "status"),
            "exceptions": ("status", "approval_id"),
            "approvals": ("request_id", "status", "decision", "reason_code"),
        }
        totals = self.storage.organization_summary(principal.organization_id)
        projected: dict[str, list[dict[str, Any]]] = {}
        coverage: dict[str, dict[str, Any]] = {}
        for collection, allowed_fields in controls.items():
            records = self.storage.list_records(principal.organization_id, collection, 500)
            rows: list[dict[str, Any]] = []
            for record in records:
                row = {
                    key: self._minimize_control_metadata(key, record[key])
                    for key in allowed_fields
                    if key in record
                }
                row["id"] = record.get("id")
                row["collection"] = record.get("collection")
                row["created_at"] = record.get("created_at")
                row["updated_at"] = record.get("updated_at")
                for nested_name in ("fields", "schema"):
                    nested = row.get(nested_name)
                    if isinstance(nested, list):
                        row[nested_name] = [
                            {
                                "name": f"field_{index + 1:02d}",
                                **{
                                    key: field[key]
                                    for key in ("type", "classification")
                                    if key in field
                                },
                            }
                            for index, field in enumerate(nested[:64])
                            if isinstance(field, dict)
                        ]
                rows.append(row)
            organization_count = int(totals.get(collection, 0))
            projected[collection] = rows
            coverage[collection] = {
                "sampled_count": len(rows),
                "record_count": organization_count,
                "partial": organization_count > len(rows),
            }
        snapshot = {"organization_id": principal.organization_id, "collections": projected}
        report = evaluate_catalog(snapshot, principal.organization_id, coverage, utc_now())
        report["organization"] = self._organization_name(principal.organization_id)
        return self._create_record(principal, "control_runs", report, "control.assurance.completed")

    def _organization_name(self, organization_id: str) -> str:
        with self.storage.transaction() as connection:
            row = connection.execute(
                "SELECT name FROM organizations WHERE id=?", (organization_id,)
            ).fetchone()
        return row["name"] if row else "Unknown organization"

    def create_source(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Register a named local connector while making its simulation status explicit."""

        self._require(principal, "inventory.write")
        body = require_object(payload)
        connector_id = clean_text(body.get("connector_id"), "connector_id", 60)
        descriptor = next(
            (item for item in public_connectors() if item["id"] == connector_id), None
        )
        if descriptor is None:
            raise ValidationError("connector_id must identify a local simulated connector")
        item = {
            "name": validate_name(body.get("name"), "source name"),
            "connector_id": connector_id,
            "simulated": True,
            "description": optional_text(body.get("description"), "description", 300),
            "status": "available",
            "owner": validate_name(body.get("owner", principal.username), "owner"),
        }
        record_id = new_id()
        self.storage.put_record(principal.organization_id, "sources", record_id, item)
        created = self._get(principal, "sources", record_id)
        self._audit(principal, "source.created", "source", record_id, {"simulated": True})
        return created

    def create_dataset(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Register schema metadata linked to a same-organization source."""

        self._require(principal, "inventory.write")
        body = require_object(payload)
        source_id = clean_text(body.get("source_id"), "source_id", 64)
        source = self._get(principal, "sources", source_id)
        if source.get("simulated") is not True:
            raise ValidationError("this demonstration accepts simulated sources only")
        fields = validate_fields(body.get("fields"))
        read_synthetic_rows(source["connector_id"], fields)
        item = {
            "name": validate_name(body.get("name"), "dataset name"),
            "domain": validate_name(body.get("domain", "Operations"), "domain"),
            "owner": validate_name(body.get("owner", principal.username), "owner"),
            "description": optional_text(body.get("description"), "description", 400),
            "source_id": source_id,
            "connector_id": source["connector_id"],
            "classification": self._max_classification(fields),
            "fields": fields,
            "tags": self._clean_tags(body.get("tags", [])),
        }
        record_id = new_id()
        with self.storage.transaction(immediate=True) as connection:
            self.storage.put_record(
                principal.organization_id, "datasets", record_id, item, connection
            )
            lineage_id = new_id()
            lineage = {
                "source_id": source_id,
                "dataset_id": record_id,
                "operation": "registered_from_simulated_source",
            }
            self.storage.put_record(
                principal.organization_id, "lineage", lineage_id, lineage, connection
            )
            self._audit(principal, "dataset.created", "dataset", record_id, {"field_count": len(fields)}, connection)
        return self._get(principal, "datasets", record_id)

    @staticmethod
    def _max_classification(fields: list[dict[str, str]]) -> str:
        """Derive an aggregate dataset label from field-level classification."""

        return max(
            (field["classification"] for field in fields),
            key=lambda classification: CLASSIFICATION_RANK[classification],
        )

    @staticmethod
    def _clean_tags(value: Any) -> list[str]:
        """Normalize optional metadata tags with a compact upper bound."""

        if value is None:
            return []
        if not isinstance(value, list) or len(value) > 20:
            raise ValidationError("tags must be a list with at most 20 entries")
        tags = [clean_text(tag, "tag", 40).lower() for tag in value]
        if len(set(tags)) != len(tags):
            raise ValidationError("tags must not contain duplicates")
        return tags

    def classify_dataset(self, principal: Principal, dataset_id: str, payload: Any) -> dict[str, Any]:
        """Update known fields only and recompute the dataset's aggregate label."""

        self._require(principal, "inventory.write")
        dataset = self._get(principal, "datasets", dataset_id)
        body = require_object(payload)
        known = {field["name"] for field in dataset["fields"]}
        changes = validate_classifications(body.get("classifications"), known)
        updated_fields = [
            {**field, "classification": changes.get(field["name"], field["classification"])}
            for field in dataset["fields"]
        ]
        dataset["fields"] = updated_fields
        dataset["classification"] = self._max_classification(updated_fields)
        self.storage.put_record(
            principal.organization_id,
            "datasets",
            dataset_id,
            {key: value for key, value in dataset.items() if key not in {"id", "collection", "created_at", "updated_at"}},
        )
        self._audit(principal, "dataset.classified", "dataset", dataset_id, {"changed_fields": len(changes)})
        return self._get(principal, "datasets", dataset_id)

    def create_glossary_term(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Create an owned definition with a bounded list of related terms."""

        self._require(principal, "inventory.write")
        body = require_object(payload)
        item = {
            "term": validate_name(body.get("term"), "term"),
            "definition": clean_text(body.get("definition"), "definition", 500),
            "owner": validate_name(body.get("owner", principal.username), "owner"),
            "classification": require_enum(body.get("classification", "internal"), "classification", CLASSIFICATIONS),
            "related_terms": self._clean_tags(body.get("related_terms", [])),
        }
        return self._create_record(principal, "glossary", item, "glossary.created")

    def create_contract(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Create the next immutable schema-contract version for a dataset."""

        self._require(principal, "inventory.write")
        body = require_object(payload)
        dataset = self._get(principal, "datasets", clean_text(body.get("dataset_id"), "dataset_id", 64))
        versions = [
            record["version"]
            for record in self.storage.list_records(principal.organization_id, "contracts")
            if record.get("dataset_id") == dataset["id"]
        ]
        item = {
            "dataset_id": dataset["id"],
            "version": max(versions, default=0) + 1,
            "schema": dataset["fields"],
            "change_note": clean_text(body.get("change_note"), "change_note", 240),
            "status": "active",
            "created_by": principal.user_id,
        }
        return self._create_record(principal, "contracts", item, "contract.versioned")

    def compare_contract_versions(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Compare two tenant-scoped contract snapshots and audit the review."""

        self._require(principal, "read")
        body = require_object(payload)
        before_id = clean_text(body.get("before_id"), "before_id", 64)
        after_id = clean_text(body.get("after_id"), "after_id", 64)
        before = self._get(principal, "contracts", before_id)
        after = self._get(principal, "contracts", after_id)
        result = compare_contracts(before, after)
        self._audit(principal, "contract.compared", "contract", after_id, {
            "before_id": before_id,
            "change_count": result["summary"]["total"],
        })
        return result

    def create_quality_rule(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Create an allowlisted rule definition tied to an existing dataset field."""

        self._require(principal, "quality.write")
        body = require_object(payload)
        dataset = self._get(principal, "datasets", clean_text(body.get("dataset_id"), "dataset_id", 64))
        field_name = clean_text(body.get("field"), "field", 64)
        if field_name not in {field["name"] for field in dataset["fields"]}:
            raise ValidationError("field must exist in the dataset schema")
        rule_type = require_enum(body.get("rule_type"), "rule_type", QUALITY_TYPES)
        item: dict[str, Any] = {
            "name": validate_name(body.get("name"), "rule name"),
            "dataset_id": dataset["id"],
            "field": field_name,
            "rule_type": rule_type,
            "enabled": True,
        }
        if rule_type == "minimum_length":
            minimum = body.get("minimum")
            if isinstance(minimum, bool) or not isinstance(minimum, int) or not 1 <= minimum <= 100:
                raise ValidationError("minimum must be an integer between 1 and 100")
            item["minimum"] = minimum
        if rule_type == "allowed_values":
            item["allowed_values"] = validate_string_list(body.get("allowed_values"), "allowed_values")
        return self._create_record(principal, "quality_rules", item, "quality.rule.created")

    def run_quality(self, principal: Principal, dataset_id: str) -> dict[str, Any]:
        """Evaluate selected deterministic rows and persist counts, never field values."""

        self._require(principal, "quality.write")
        dataset = self._get(principal, "datasets", dataset_id)
        rows = read_synthetic_rows(dataset["connector_id"], dataset["fields"])
        rules = [
            rule
            for rule in self.storage.list_records(principal.organization_id, "quality_rules")
            if rule.get("dataset_id") == dataset_id and rule.get("enabled") is True
        ]
        results = [self._evaluate_rule(rule, rows) for rule in rules]
        total_checks = sum(result["tested"] for result in results)
        passed_checks = sum(result["passed"] for result in results)
        score = round(passed_checks / total_checks, 4) if total_checks else 1.0
        run = {
            "dataset_id": dataset_id,
            "row_count": len(rows),
            "rule_count": len(rules),
            "score": score,
            "status": "passed" if all(result["status"] == "passed" for result in results) else "attention",
            "results": results,
            "executed_by": principal.user_id,
        }
        return self._create_record(principal, "quality_runs", run, "quality.run.completed")

    @staticmethod
    def _evaluate_rule(rule: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
        """Return one low-risk aggregate result without echoing checked values."""

        values = [row.get(rule["field"]) for row in rows]
        kind = rule["rule_type"]
        if kind == "not_null":
            outcomes = [value is not None and value != "" for value in values]
        elif kind == "unique":
            seen: set[str] = set()
            outcomes = []
            for value in values:
                key = json.dumps(value, sort_keys=True)
                outcomes.append(key not in seen)
                seen.add(key)
        elif kind == "minimum_length":
            outcomes = [isinstance(value, str) and len(value) >= rule["minimum"] for value in values]
        elif kind == "allowed_values":
            allowed = set(rule["allowed_values"])
            outcomes = [value in allowed for value in values]
        else:
            raise ValidationError("stored rule type is unsupported")
        passed = sum(outcomes)
        return {
            "rule_id": rule["id"],
            "name": rule["name"],
            "field": rule["field"],
            "rule_type": kind,
            "tested": len(outcomes),
            "passed": passed,
            "failed": len(outcomes) - passed,
            "status": "passed" if passed == len(outcomes) else "attention",
        }

    def create_lineage(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Add a reviewed lineage relationship between two catalog datasets."""

        self._require(principal, "inventory.write")
        body = require_object(payload)
        source_id = clean_text(body.get("source_dataset_id"), "source_dataset_id", 64)
        target_id = clean_text(body.get("target_dataset_id"), "target_dataset_id", 64)
        self._get(principal, "datasets", source_id)
        self._get(principal, "datasets", target_id)
        operation = validate_name(body.get("operation"), "operation")
        record_id = new_id()
        with self.storage.transaction(immediate=True) as connection:
            graph = self._lineage_graph(principal, connection)
            graph.validate_new_edge(source_id, target_id)
            total = connection.execute(
                "SELECT COUNT(*) FROM records WHERE organization_id=? AND collection=?",
                (principal.organization_id, "lineage"),
            ).fetchone()[0]
            if total >= MAX_LINEAGE_RECORDS:
                raise ValidationError("lineage graph has reached the supported record limit")
            record = {"source_dataset_id": source_id, "target_dataset_id": target_id, "operation": operation}
            self.storage.put_record(principal.organization_id, "lineage", record_id, record, connection)
            self._audit(principal, "lineage.created", "lineage", record_id, connection=connection)
        return self._get(principal, "lineage", record_id)

    def _lineage_graph(self, principal: Principal, connection) -> LineageGraph:
        """Load a bounded complete organization graph in the current transaction."""

        rows = connection.execute(
            "SELECT payload FROM records WHERE organization_id=? AND collection=? LIMIT ?",
            (principal.organization_id, "lineage", MAX_LINEAGE_RECORDS + 1),
        ).fetchall()
        return LineageGraph.from_records(json.loads(row["payload"]) for row in rows)

    def lineage_dependency_summary(self, principal: Principal, dataset_id: str) -> dict[str, Any]:
        """Analyze dependencies of a visible dataset without reading source data."""

        self._require(principal, "read")
        self._get(principal, "datasets", dataset_id)
        with self.storage.transaction() as connection:
            graph = self._lineage_graph(principal, connection)
            return graph.impact(dataset_id)

    def lineage_impact(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Analyze a scoped bounded snapshot and disclose incomplete results."""

        self._require(principal, "read")
        body = require_object(payload)
        dataset_id = clean_text(body.get("dataset_id"), "dataset_id", 64)
        dataset = self._get(principal, "datasets", dataset_id)
        datasets = self.storage.list_records(principal.organization_id, "datasets", 500)
        if not any(item["id"] == dataset_id for item in datasets):
            datasets.append(dataset)
        edges = self.storage.list_records(principal.organization_id, "lineage", 500)
        totals = self.storage.organization_summary(principal.organization_id)
        return analyze_lineage(dataset_id, datasets, edges, totals)

    def create_policy(self, principal: Principal, collection: str, payload: Any) -> dict[str, Any]:
        """Create one of the explicitly supported access, retention, or masking policies."""

        self._require(principal, "policy.write")
        body = require_object(payload)
        if collection == "access_policies":
            dataset_id = clean_text(body.get("dataset_id"), "dataset_id", 64)
            dataset = self._get(principal, "datasets", dataset_id)
            roles = validate_string_list(body.get("roles"), "roles", 5)
            allowed_roles = {"admin", "steward", "privacy", "approver", "viewer"}
            if not set(roles).issubset(allowed_roles):
                raise ValidationError("roles contains an unknown platform role")
            item = {
                "name": validate_name(body.get("name"), "policy name"),
                "dataset_id": dataset["id"],
                "roles": roles,
                "maximum_classification": require_enum(body.get("maximum_classification", "internal"), "maximum_classification", CLASSIFICATIONS),
                "purpose": clean_text(body.get("purpose"), "purpose", 160),
                "status": "active",
            }
        elif collection == "retention_policies":
            target = require_enum(body.get("target_collection"), "target_collection", {"quality_runs", "exceptions", "consents"})
            item = {
                "name": validate_name(body.get("name"), "policy name"),
                "target_collection": target,
                "retention_days": validate_days(body.get("retention_days")),
                "status": "active",
                "scope_note": clean_text(body.get("scope_note", "Metadata retention only"), "scope_note", 160),
            }
        elif collection == "masking_policies":
            dataset_id = clean_text(body.get("dataset_id"), "dataset_id", 64)
            dataset = self._get(principal, "datasets", dataset_id)
            field_name = clean_text(body.get("field"), "field", 64)
            if field_name not in {field["name"] for field in dataset["fields"]}:
                raise ValidationError("field must exist in the dataset schema")
            item = {
                "name": validate_name(body.get("name"), "policy name"),
                "dataset_id": dataset["id"],
                "field": field_name,
                "mode": require_enum(body.get("mode"), "mode", POLICY_MODES),
                "purpose": clean_text(body.get("purpose"), "purpose", 160),
                "status": "active",
            }
        else:
            raise ValidationError("unsupported policy collection")
        return self._create_record(principal, collection, item, "policy.created")

    def evaluate_access(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Evaluate active policy against one role and aggregate dataset label."""

        self._require(principal, "read")
        body = require_object(payload)
        dataset = self._get(principal, "datasets", clean_text(body.get("dataset_id"), "dataset_id", 64))
        policies = [
            policy
            for policy in self.storage.list_records(principal.organization_id, "access_policies")
            if policy.get("dataset_id") == dataset["id"] and policy.get("status") == "active"
        ]
        applicable = [policy for policy in policies if principal.role in policy["roles"]]
        allowed = any(
            CLASSIFICATION_RANK[dataset["classification"]]
            <= CLASSIFICATION_RANK[policy["maximum_classification"]]
            for policy in applicable
        )
        return {
            "allowed": allowed,
            "role": principal.role,
            "dataset_id": dataset["id"],
            "classification": dataset["classification"],
            "matching_policy_ids": [policy["id"] for policy in applicable],
            "purpose": optional_text(body.get("purpose"), "purpose", 160),
        }

    def masking_preview(self, principal: Principal, dataset_id: str, payload: Any) -> dict[str, Any]:
        """Apply a stored masking policy to one deterministic synthetic fixture value."""

        self._require(principal, "read")
        body = require_object(payload)
        dataset = self._get(principal, "datasets", dataset_id)
        field_name = clean_text(body.get("field"), "field", 64)
        policies = [
            policy
            for policy in self.storage.list_records(principal.organization_id, "masking_policies")
            if policy.get("dataset_id") == dataset_id
            and policy.get("field") == field_name
            and policy.get("status") == "active"
        ]
        if not policies:
            raise NotFoundError("active masking policy not found")
        rows = read_synthetic_rows(dataset["connector_id"], dataset["fields"])
        sample = next((row[field_name] for row in rows if field_name in row), None)
        if sample is None:
            raise ValidationError("the selected field has no synthetic preview value")
        policy = policies[0]
        return {
            "field": field_name,
            "mode": policy["mode"],
            "simulated_value": True,
            "masked_value": mask_value(sample, policy["mode"], self._mask_secret),
        }

    def create_consent(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Record a minimal synthetic consent reference and purpose state."""

        self._require(principal, "privacy.write")
        body = require_object(payload)
        item = {
            "subject_ref": validate_subject_reference(body.get("subject_ref")),
            "purpose": clean_text(body.get("purpose"), "purpose", 160),
            "status": require_enum(body.get("status", "granted"), "status", {"granted", "withdrawn"}),
            "captured_at": utc_now(),
            "evidence_note": clean_text(body.get("evidence_note", "synthetic demo record"), "evidence_note", 120),
        }
        return self._create_record(principal, "consents", item, "consent.recorded")

    def create_privacy_request(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Open a minimized request and a linked approval queue item atomically."""

        self._require(principal, "privacy.write")
        body = require_object(payload)
        request_id = new_id()
        approval_id = new_id()
        request_type = require_enum(body.get("request_type"), "request_type", REQUEST_TYPES)
        item = {
            "request_type": request_type,
            "subject_ref": validate_subject_reference(body.get("subject_ref")),
            "status": "pending_approval",
            "received_at": utc_now(),
            "due_in_days": validate_days(body.get("due_in_days", 30), "due_in_days", 1, 365),
            "approval_id": approval_id,
            "evidence_id": None,
        }
        approval = {
            "request_id": request_id,
            "approval_type": "privacy_request",
            "status": "pending",
            "submitted_by": principal.user_id,
            "decision": None,
            "reason_code": None,
            "evidence_hash": None,
        }
        with self.storage.transaction(immediate=True) as connection:
            self.storage.put_record(principal.organization_id, "privacy_requests", request_id, item, connection)
            self.storage.put_record(principal.organization_id, "approvals", approval_id, approval, connection)
            self._audit(principal, "privacy.request.created", "privacy_request", request_id, {"request_type": request_type, "status": "pending_approval"}, connection)
        return self._get(principal, "privacy_requests", request_id)

    def decide_privacy_request(self, principal: Principal, request_id: str, payload: Any) -> dict[str, Any]:
        """Record a reason-coded human decision and a reproducible evidence digest."""

        self._require(principal, "approval.decide")
        body = require_object(payload)
        decision = require_enum(body.get("decision"), "decision", DECISIONS)
        reason = require_enum(body.get("reason_code"), "reason_code", DECISION_REASONS)
        with self.storage.transaction(immediate=True) as connection:
            row = connection.execute(
                """SELECT payload FROM records WHERE organization_id=?
                   AND collection='privacy_requests' AND id=?""",
                (principal.organization_id, request_id),
            ).fetchone()
            if row is None:
                raise NotFoundError("record not found")
            request = json.loads(row["payload"])
            if request["status"] != "pending_approval":
                raise ConflictError("privacy request already has a decision")
            approval_id = request["approval_id"]
            approval_row = connection.execute(
                """SELECT payload FROM records WHERE organization_id=?
                   AND collection='approvals' AND id=?""",
                (principal.organization_id, approval_id),
            ).fetchone()
            if approval_row is None:
                raise ConflictError("approval record is missing")
            approval = json.loads(approval_row["payload"])
            decided_at = utc_now()
            evidence_id = new_id()
            status = "approved" if decision == "approve" else "denied"
            evidence_material = {
                "evidence_id": evidence_id,
                "request_id": request_id,
                "approval_id": approval_id,
                "decision": decision,
                "reason_code": reason,
                "approver_id": principal.user_id,
                "decided_at": decided_at,
            }
            evidence_hash = hashlib.sha256(encode_json(evidence_material).encode("utf-8")).hexdigest()
            request.update({"status": status, "decided_at": decided_at, "decided_by": principal.user_id, "evidence_id": evidence_id})
            approval.update({"status": status, "decision": decision, "reason_code": reason, "decided_by": principal.user_id, "decided_at": decided_at, "evidence_id": evidence_id, "evidence_hash": evidence_hash})
            clean_request = self._record_payload(request)
            clean_approval = self._record_payload(approval)
            evidence = {
                "request_id": request_id,
                "approval_id": approval_id,
                **evidence_material,
                "evidence_hash": evidence_hash,
            }
            self.storage.put_record(principal.organization_id, "privacy_requests", request_id, clean_request, connection)
            self.storage.put_record(principal.organization_id, "approvals", approval_id, clean_approval, connection)
            self.storage.put_record(principal.organization_id, "approvals", evidence_id, evidence, connection)
            self._audit(principal, "privacy.request.decided", "privacy_request", request_id, {"decision": decision, "reason_code": reason, "evidence_id": evidence_id, "evidence_hash": evidence_hash}, connection)
        return self._get(principal, "privacy_requests", request_id)

    @staticmethod
    def _record_payload(record: dict[str, Any]) -> dict[str, Any]:
        """Strip repository envelope keys before writing a record back."""

        return {
            key: value
            for key, value in record.items()
            if key not in {"id", "collection", "created_at", "updated_at"}
        }

    def create_impact_assessment(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Open a human-reviewed impact assessment with structured risk dimensions."""

        self._require(principal, "impact.write")
        body = require_object(payload)
        dataset_id = clean_text(body.get("dataset_id"), "dataset_id", 64)
        dataset = self._get(principal, "datasets", dataset_id)
        risks = body.get("risk_dimensions", [])
        allowed_risks = {"sensitive_classification", "broad_access", "long_retention", "external_transfer", "automated_decision"}
        if not isinstance(risks, list) or len(risks) > len(allowed_risks) or not set(risks).issubset(allowed_risks):
            raise ValidationError("risk_dimensions contains an unsupported value")
        item = {
            "title": validate_name(body.get("title"), "title"),
            "dataset_id": dataset["id"],
            "purpose": clean_text(body.get("purpose"), "purpose", 200),
            "risk_dimensions": sorted(set(risks)),
            "mitigations": self._clean_tags(body.get("mitigations", [])),
            "status": "draft",
            "reviewer": optional_text(body.get("reviewer"), "reviewer", 100),
        }
        return self._create_record(principal, "impact_assessments", item, "impact.assessment.created")

    def create_exception(self, principal: Principal, payload: Any) -> dict[str, Any]:
        """Register a time-bounded, reviewable exception with a mitigation owner."""

        self._require(principal, "exception.write")
        body = require_object(payload)
        item = {
            "title": validate_name(body.get("title"), "title"),
            "control": validate_name(body.get("control"), "control"),
            "justification": clean_text(body.get("justification"), "justification", 240),
            "owner": validate_name(body.get("owner", principal.username), "owner"),
            "expires_in_days": validate_days(body.get("expires_in_days", 30), "expires_in_days", 1, 365),
            "status": "pending_approval",
        }
        exception_id = new_id()
        approval_id = new_id()
        item["approval_id"] = approval_id
        approval = {
            "request_id": exception_id,
            "approval_type": "policy_exception",
            "status": "pending",
            "submitted_by": principal.user_id,
            "decision": None,
            "reason_code": None,
            "evidence_hash": None,
        }
        with self.storage.transaction(immediate=True) as connection:
            self.storage.put_record(principal.organization_id, "exceptions", exception_id, item, connection)
            self.storage.put_record(principal.organization_id, "approvals", approval_id, approval, connection)
            self._audit(principal, "exception.submitted", "exception", exception_id, {"status": "pending_approval"}, connection)
        return self._get(principal, "exceptions", exception_id)

    def decide_exception(self, principal: Principal, exception_id: str, payload: Any) -> dict[str, Any]:
        """Approve or deny a temporary control exception with linked evidence."""

        self._require(principal, "approval.decide")
        body = require_object(payload)
        decision = require_enum(body.get("decision"), "decision", DECISIONS)
        reason = require_enum(body.get("reason_code"), "reason_code", DECISION_REASONS)
        with self.storage.transaction(immediate=True) as connection:
            row = connection.execute(
                """SELECT payload FROM records WHERE organization_id=?
                   AND collection='exceptions' AND id=?""",
                (principal.organization_id, exception_id),
            ).fetchone()
            if row is None:
                raise NotFoundError("record not found")
            exception = json.loads(row["payload"])
            if exception.get("status") != "pending_approval":
                raise ConflictError("exception already has a decision")
            approval_id = exception["approval_id"]
            approval_row = connection.execute(
                """SELECT payload FROM records WHERE organization_id=?
                   AND collection='approvals' AND id=?""",
                (principal.organization_id, approval_id),
            ).fetchone()
            if approval_row is None:
                raise ConflictError("approval record is missing")
            approval = json.loads(approval_row["payload"])
            decided_at = utc_now()
            evidence_id = new_id()
            outcome = "approved" if decision == "approve" else "denied"
            evidence_material = {
                "evidence_id": evidence_id,
                "request_id": exception_id,
                "approval_id": approval_id,
                "decision": decision,
                "reason_code": reason,
                "approver_id": principal.user_id,
                "decided_at": decided_at,
            }
            evidence_hash = hashlib.sha256(encode_json(evidence_material).encode("utf-8")).hexdigest()
            exception.update({"status": outcome, "decided_at": decided_at, "decided_by": principal.user_id, "evidence_id": evidence_id})
            approval.update({"status": outcome, "decision": decision, "reason_code": reason, "decided_by": principal.user_id, "decided_at": decided_at, "evidence_id": evidence_id, "evidence_hash": evidence_hash})
            self.storage.put_record(principal.organization_id, "exceptions", exception_id, exception, connection)
            self.storage.put_record(principal.organization_id, "approvals", approval_id, approval, connection)
            self.storage.put_record(principal.organization_id, "approvals", evidence_id, {**evidence_material, "evidence_hash": evidence_hash}, connection)
            self._audit(principal, "exception.decided", "exception", exception_id, {"decision": decision, "reason_code": reason, "evidence_hash": evidence_hash}, connection)
        return self._get(principal, "exceptions", exception_id)

    def set_consent_status(self, principal: Principal, consent_id: str, payload: Any) -> dict[str, Any]:
        """Record a consent withdrawal as a state transition with a timestamp."""

        self._require(principal, "privacy.write")
        body = require_object(payload)
        desired = require_enum(body.get("status"), "status", {"granted", "withdrawn"})
        consent = self._get(principal, "consents", consent_id)
        consent.update({"status": desired, "updated_consent_at": utc_now()})
        self.storage.put_record(principal.organization_id, "consents", consent_id, self._record_payload(consent))
        self._audit(principal, "consent.status.changed", "consent", consent_id, {"status": desired})
        return self._get(principal, "consents", consent_id)

    def prune_expired(self, principal: Principal, policy_id: str) -> dict[str, Any]:
        """Apply one active retention policy to metadata records, preserving audit evidence."""

        self._require(principal, "retention.manage")
        policy = self._get(principal, "retention_policies", policy_id)
        if policy["status"] != "active":
            raise ConflictError("retention policy is not active")
        target = policy["target_collection"]
        cutoff = datetime.now(UTC) - timedelta(days=policy["retention_days"])
        candidates = self.storage.list_records(principal.organization_id, target, 500)
        expired: list[str] = []
        for record in candidates:
            timestamp = record.get("updated_at") or record.get("created_at")
            try:
                when = datetime.fromisoformat(timestamp)
            except (TypeError, ValueError):
                continue
            if when < cutoff:
                expired.append(record["id"])
        with self.storage.transaction(immediate=True) as connection:
            removed = sum(
                self.storage.delete_record(principal.organization_id, target, record_id, connection)
                for record_id in expired
            )
            self._audit(principal, "retention.pruned", target, policy_id, {"removed_count": removed, "retention_days": policy["retention_days"]}, connection)
        return {"policy_id": policy_id, "target_collection": target, "removed_count": removed, "audit_preserved": True}

    def export_report(self, principal: Principal) -> dict[str, Any]:
        """Export aggregate counts and latest quality summaries, then audit export use."""

        self._require(principal, "report.export")
        counts = self.storage.organization_summary(principal.organization_id)
        runs = self.storage.list_records(principal.organization_id, "quality_runs", 50)
        controls = self.storage.list_records(principal.organization_id, "control_runs", 10)
        report = {
            "generated_at": utc_now(),
            "organization": self._organization_name(principal.organization_id),
            "counts": counts,
            "quality": [
                {key: run[key] for key in ("id", "dataset_id", "row_count", "rule_count", "score", "status", "created_at") if key in run}
                for run in runs
            ],
            "privacy_request_statuses": self._status_counts(principal, "privacy_requests"),
            "latest_control_assurance": [
                {
                    key: run[key]
                    for key in (
                        "id", "catalog_version", "generated_at", "pack_count",
                        "check_count", "passed_count", "attention_count",
                        "not_applicable_count", "findings_truncated", "created_at",
                    )
                    if key in run
                }
                for run in controls
            ],
            "legal_assessment": "Operational support report; it does not determine legal compliance.",
        }
        self._audit(principal, "report.exported", "report", "aggregate", {"quality_run_count": len(runs)})
        return report

    def export_audit(self, principal: Principal) -> dict[str, Any]:
        """Audit the export first, then return the tenant's bounded complete event chain."""

        self._require(principal, "report.export")
        self._audit(principal, "audit.exported", "audit", "organization", {"format": "json"})
        events = self.storage.audit_events(principal.organization_id, 2000)
        valid, verified = self.storage.verify_audit(principal.organization_id)
        return {
            "generated_at": utc_now(),
            "chain_valid": valid,
            "verified_events": verified,
            "events": events,
        }

    def _status_counts(self, principal: Principal, collection: str) -> dict[str, int]:
        """Aggregate statuses without returning record bodies or subject references."""

        counts: dict[str, int] = {}
        for item in self.storage.list_records(principal.organization_id, collection, 500):
            status = str(item.get("status", "unknown"))
            counts[status] = counts.get(status, 0) + 1
        return counts

    def _create_record(
        self,
        principal: Principal,
        collection: str,
        item: dict[str, Any],
        action: str,
    ) -> dict[str, Any]:
        """Persist one scoped record and its low-risk audit metadata atomically."""

        if collection not in COLLECTIONS:
            raise ValidationError("unsupported collection")
        record_id = new_id()
        with self.storage.transaction(immediate=True) as connection:
            self.storage.put_record(principal.organization_id, collection, record_id, item, connection)
            audit_facts: dict[str, Any] = {}
            if "status" in item:
                audit_facts["status"] = item["status"]
            self._audit(principal, action, collection, record_id, audit_facts, connection)
        return self._get(principal, collection, record_id)
