"""Application workflows joining governance, privacy, quality, and evidence."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
from datetime import UTC, datetime
from typing import Any

from govprivacy.auth import ROLE_CAPABILITIES, Principal, credential_digest, require
from govprivacy.connectors import FIXTURES, get_fixture, run_fixture
from govprivacy.db import Database
from govprivacy.errors import ConflictError, NotFoundError, ValidationError
from govprivacy.quality import evaluate_dataset
from govprivacy.security import canonical_json, digest_subject, redact_text, utc_now
from govprivacy.validation import (
    CLASSIFICATIONS,
    DATA_TYPES,
    MASKING_RULES,
    QUALITY_KINDS,
    REQUEST_TYPES,
    ROLES,
    boolean,
    bounded_json,
    choice,
    date_after_days,
    integer,
    name,
    object_id,
    parse_iso_date,
    require_object,
    slug,
    text,
    validate_quality_config,
)


DEMO_TOKENS = {
    "atlas_admin": "demo-atlas-admin-token-00000001",
    "atlas_steward": "demo-atlas-steward-token-000002",
    "atlas_privacy": "demo-atlas-privacy-token-000003",
    "atlas_analyst": "demo-atlas-analyst-token-000004",
    "mar_admin": "demo-mar-admin-token-00000000001",
    "mar_privacy": "demo-mar-privacy-token-000000003",
}


def _dict(row: sqlite3.Row) -> dict[str, Any]:
    """Copy an immutable SQLite row before adding presentation fields."""

    return {key: row[key] for key in row.keys()}


def _rows(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    """Convert repository rows to JSON-ready dictionaries."""

    return [_dict(row) for row in rows]


def _json_column(record: dict[str, Any], key: str, *, output_key: str | None = None) -> dict[str, Any]:
    """Decode one known JSON column without leaking parsing exceptions."""

    try:
        record[output_key or key.removesuffix("_json")] = json.loads(record.pop(key))
    except (json.JSONDecodeError, TypeError):
        record[output_key or key.removesuffix("_json")] = None
    return record


class GovernanceService:
    """Tenant-aware business service; every public method receives a principal."""

    def __init__(self, database: Database, *, retention_days: int, subject_secret: bytes) -> None:
        self.database = database
        self.default_retention_days = retention_days
        self.subject_secret = subject_secret
        self.seed_demo_data()

    def _audit(self, actor: Principal, action: str, entity: str, identifier: object, summary: object) -> dict[str, object]:
        """Write metadata-only evidence after a successful state transition."""

        return self.database.record_audit(
            org_id=actor.org_id,
            actor_id=actor.id,
            action=action,
            entity_type=entity,
            entity_id=str(identifier),
            summary=summary,
        )

    def _owned(self, table: str, org_id: int, identifier: int) -> sqlite3.Row:
        """Read an organization-owned record using an internal allowlisted table."""

        allowed = {"sources", "datasets", "fields", "privacy_requests", "exceptions", "impact_assessments"}
        if table not in allowed:
            raise RuntimeError("Internal table allowlist is incomplete.")
        row = self.database.one(f"SELECT * FROM {table} WHERE id = ? AND org_id = ?", (identifier, org_id))
        if row is None:
            raise NotFoundError("The requested object does not exist in your organization.")
        return row

    def _dataset_and_source(self, principal: Principal, identifier: int) -> tuple[sqlite3.Row, sqlite3.Row]:
        """Load a dataset and connector only through the caller's tenant boundary."""

        dataset = self._owned("datasets", principal.org_id, identifier)
        self._assert_dataset_policy(principal, identifier, "read")
        source = self._owned("sources", principal.org_id, int(dataset["source_id"]))
        return dataset, source

    def _assert_dataset_policy(self, principal: Principal, dataset_id: int, action: str) -> None:
        """Apply an explicit dataset deny while preserving role-level defaults."""

        row = self.database.one(
            "SELECT decision FROM access_policies WHERE org_id = ? AND dataset_id = ? AND role = ? AND action = ?",
            (principal.org_id, dataset_id, principal.role, action),
        )
        if row is not None and row["decision"] == "deny":
            from govprivacy.errors import AuthorizationError

            raise AuthorizationError("The dataset access policy denies this role for the requested action.")

    def _dedupe_integrity(self, operation: Any) -> Any:
        """Translate expected uniqueness failures to a stable conflict response."""

        try:
            return operation()
        except sqlite3.IntegrityError as error:
            raise ConflictError("The object conflicts with an existing record or relationship.") from error

    def seed_demo_data(self) -> None:
        """Create synthetic tenants and an end-to-end sample inventory once."""

        existing = self.database.one("SELECT id FROM organizations LIMIT 1")
        if existing is not None:
            return
        now = utc_now()
        org_specs = (("atlas-demo", "Atlas Demo Organization"), ("mar-demo", "Mar Demo Organization"))
        org_ids: dict[str, int] = {}
        for slug_value, display in org_specs:
            org_ids[slug_value] = self.database.execute(
                "INSERT INTO organizations(slug, name, retention_days, created_at) VALUES(?, ?, ?, ?)",
                (slug_value, display, self.default_retention_days, now),
            )
        principals = (
            ("atlas-demo", "Atlas Governance Admin", "admin", DEMO_TOKENS["atlas_admin"]),
            ("atlas-demo", "Atlas Data Steward", "steward", DEMO_TOKENS["atlas_steward"]),
            ("atlas-demo", "Atlas Privacy Officer", "privacy_officer", DEMO_TOKENS["atlas_privacy"]),
            ("atlas-demo", "Atlas Quality Analyst", "analyst", DEMO_TOKENS["atlas_analyst"]),
            ("mar-demo", "Mar Governance Admin", "admin", DEMO_TOKENS["mar_admin"]),
            ("mar-demo", "Mar Privacy Officer", "privacy_officer", DEMO_TOKENS["mar_privacy"]),
        )
        principal_ids: dict[tuple[str, str], int] = {}
        for org_slug, display_name, role, token in principals:
            principal_ids[(org_slug, role)] = self.database.execute(
                "INSERT INTO principals(org_id, display_name, role, token_hash, active, created_at) VALUES(?, ?, ?, ?, 1, ?)",
                (org_ids[org_slug], display_name, role, credential_digest(token), now),
            )
        admin_id = principal_ids[("atlas-demo", "admin")]
        mar_admin = principal_ids[("mar-demo", "admin")]
        self.database.execute(
            "INSERT INTO sources(org_id, name, connector, simulated, owner, description, created_at) VALUES(?, ?, ?, 1, ?, ?, ?)",
            (org_ids["atlas-demo"], "Sample commerce source", "sample_orders", "Data Operations", "In-memory synthetic order fixture", now),
        )
        atlas_source = int(self.database.one("SELECT id FROM sources WHERE org_id = ?", (org_ids["atlas-demo"],))["id"])
        dataset_id = self.database.execute(
            "INSERT INTO datasets(org_id, source_id, name, owner, description, classification, retention_days, version, created_at) VALUES(?, ?, ?, ?, ?, ?, ?, 1, ?)",
            (org_ids["atlas-demo"], atlas_source, "Synthetic order events", "Commerce Data Team", "Five synthetic rows used by local quality demonstrations.", "confidential", self.default_retention_days, now),
        )
        for field in get_fixture("sample_orders").fields:
            self.database.execute(
                "INSERT INTO fields(org_id, dataset_id, name, data_type, classification, contains_personal, masking_rule, glossary_term) VALUES(?, ?, ?, ?, ?, ?, ?, '')",
                (org_ids["atlas-demo"], dataset_id, field.name, field.data_type, field.classification, int(field.contains_personal), field.masking_rule),
            )
        analyst_id = principal_ids[("atlas-demo", "analyst")]
        for rule_name, kind, config in (
            ("Order key is unique", "unique", {"field": "order_id"}),
            ("Amount is non-negative", "numeric_range", {"field": "amount", "minimum": 0, "maximum": 100000}),
            ("Order status is recognized", "allowed_values", {"field": "status", "values": ["paid", "pending", "cancelled"]}),
            ("Customer reference is present", "not_null", {"field": "customer_ref"}),
        ):
            self.database.execute(
                "INSERT INTO quality_rules(org_id, dataset_id, name, kind, config_json, enabled, created_by, created_at) VALUES(?, ?, ?, ?, ?, 1, ?, ?)",
                (org_ids["atlas-demo"], dataset_id, rule_name, kind, canonical_json(config), analyst_id, now),
            )
        term_id = self.database.execute(
            "INSERT INTO glossary_terms(org_id, name, definition, owner, created_at) VALUES(?, ?, ?, ?, ?)",
            (org_ids["atlas-demo"], "Synthetic customer reference", "Non-production join key generated for the local demonstration.", "Data Governance", now),
        )
        self.database.execute(
            "INSERT INTO dataset_terms(org_id, dataset_id, term_id) VALUES(?, ?, ?)",
            (org_ids["atlas-demo"], dataset_id, term_id),
        )
        self.database.execute(
            "INSERT INTO access_policies(org_id, dataset_id, role, action, decision, created_by, created_at) VALUES(?, ?, ?, 'read', 'allow', ?, ?)",
            (org_ids["atlas-demo"], dataset_id, "analyst", admin_id, now),
        )
        self.database.execute(
            "INSERT INTO contracts(org_id, dataset_id, version, contract_json, status, created_by, created_at) VALUES(?, ?, 1, ?, 'active', ?, ?)",
            (org_ids["atlas-demo"], dataset_id, canonical_json({"schema": [field.name for field in get_fixture("sample_orders").fields], "owner": "Commerce Data Team", "breaking_change_policy": "new version"}), admin_id, now),
        )
        self.database.execute(
            "INSERT INTO impact_assessments(org_id, dataset_id, title, risk_level, controls, status, created_by, created_at) VALUES(?, ?, ?, ?, ?, 'draft', ?, ?)",
            (org_ids["atlas-demo"], dataset_id, "Order reference impact review", "medium", "Synthetic fixture; customer reference is hashed in requests; access is role-scoped.", admin_id, now),
        )
        self.database.execute(
            "INSERT INTO sources(org_id, name, connector, simulated, owner, description, created_at) VALUES(?, ?, ?, 1, ?, ?, ?)",
            (org_ids["mar-demo"], "Mar sample support source", "sample_support", "Support Data Team", "Isolated synthetic support fixture", now),
        )

    def list_connectors(self) -> list[dict[str, object]]:
        """Return the local fixture catalog; all entries declare simulated=true."""

        from govprivacy.connectors import list_connectors

        return list_connectors()

    def create_source(self, actor: Principal, payload: object) -> dict[str, object]:
        """Register a local connector reference after validating its fixture key."""

        data = require_object(payload)
        connector = slug(data.get("connector"), "connector")
        fixture = get_fixture(connector)
        source_name = name(data.get("name"), "source name")
        owner = name(data.get("owner", actor.display_name), "owner")
        description = text(data.get("description", fixture.description), "description", maximum=500)
        identifier = self._dedupe_integrity(
            lambda: self.database.execute(
                "INSERT INTO sources(org_id, name, connector, simulated, owner, description, created_at) VALUES(?, ?, ?, 1, ?, ?, ?)",
                (actor.org_id, source_name, connector, owner, description, utc_now()),
            )
        )
        self._audit(actor, "source.created", "source", identifier, {"name": source_name, "connector": connector, "simulated": True})
        return self.get_source(actor, identifier)

    def list_sources(self, actor: Principal) -> list[dict[str, object]]:
        """List only connectors owned by the authenticated organization."""

        return _rows(self.database.many("SELECT * FROM sources WHERE org_id = ? ORDER BY id DESC LIMIT 100", (actor.org_id,)))

    def get_source(self, actor: Principal, identifier: int) -> dict[str, object]:
        """Describe a registered source and its current simulated schema."""

        row = self._owned("sources", actor.org_id, object_id(identifier))
        fixture = get_fixture(str(row["connector"]))
        result = _dict(row)
        result["connector_details"] = {
            "simulated": True,
            "storage": "in-memory fixture",
            "table": fixture.table_name,
            "available_fields": [field.name for field in fixture.fields],
        }
        return result

    def create_dataset(self, actor: Principal, payload: object) -> dict[str, object]:
        """Register a dataset and import only the connector's synthetic schema."""

        data = require_object(payload)
        source_id = object_id(data.get("source_id"), "source_id")
        source = self._owned("sources", actor.org_id, source_id)
        fixture = get_fixture(str(source["connector"]))
        dataset_name = name(data.get("name"), "dataset name")
        owner = name(data.get("owner", source["owner"]), "owner")
        description = text(data.get("description", "Synthetic fixture dataset."), "description", maximum=500)
        classification = choice(data.get("classification", "internal"), "classification", CLASSIFICATIONS)
        retention = integer(data.get("retention_days", self.get_retention(actor)["retention_days"]), "retention_days", minimum=1, maximum=36500)
        identifier = self._dedupe_integrity(
            lambda: self.database.execute(
                "INSERT INTO datasets(org_id, source_id, name, owner, description, classification, retention_days, version, created_at) VALUES(?, ?, ?, ?, ?, ?, ?, 1, ?)",
                (actor.org_id, source_id, dataset_name, owner, description, classification, retention, utc_now()),
            )
        )
        for field in fixture.fields:
            self.database.execute(
                "INSERT INTO fields(org_id, dataset_id, name, data_type, classification, contains_personal, masking_rule, glossary_term) VALUES(?, ?, ?, ?, ?, ?, ?, '')",
                (actor.org_id, identifier, field.name, field.data_type, field.classification, int(field.contains_personal), field.masking_rule),
            )
        self._audit(actor, "dataset.created", "dataset", identifier, {"name": dataset_name, "source_id": source_id, "fields_imported": len(fixture.fields)})
        return self.get_dataset(actor, identifier)

    def list_datasets(self, actor: Principal) -> list[dict[str, object]]:
        """List datasets with a small field count and source name summary."""

        rows = self.database.many(
            "SELECT d.*, s.name AS source_name, s.simulated AS source_simulated, count(f.id) AS field_count "
            "FROM datasets d JOIN sources s ON s.id = d.source_id LEFT JOIN fields f ON f.dataset_id = d.id "
            "WHERE d.org_id = ? AND NOT EXISTS (SELECT 1 FROM access_policies p WHERE p.org_id = d.org_id AND p.dataset_id = d.id AND p.role = ? AND p.action = 'read' AND p.decision = 'deny') GROUP BY d.id ORDER BY d.id DESC LIMIT 100",
            (actor.org_id, actor.role),
        )
        return _rows(rows)

    def get_dataset(self, actor: Principal, identifier: int) -> dict[str, object]:
        """Return a dataset's schema and current contract without fixture rows."""

        dataset, source = self._dataset_and_source(actor, object_id(identifier))
        result = _dict(dataset)
        result["source_name"] = str(source["name"])
        result["source_simulated"] = bool(source["simulated"])
        result["fields"] = _rows(
            self.database.many("SELECT * FROM fields WHERE org_id = ? AND dataset_id = ? ORDER BY id", (actor.org_id, identifier))
        )
        contract = self.database.one(
            "SELECT * FROM contracts WHERE org_id = ? AND dataset_id = ? ORDER BY version DESC LIMIT 1",
            (actor.org_id, identifier),
        )
        result["latest_contract"] = _json_column(_dict(contract), "contract_json") if contract else None
        return result

    def classify_fields(self, actor: Principal, dataset_id: int, payload: object) -> list[dict[str, object]]:
        """Update field-level classification, personal-data flag, and masking choice."""

        self._dataset_and_source(actor, object_id(dataset_id))
        data = require_object(payload)
        fields = data.get("fields")
        if not isinstance(fields, list) or not 1 <= len(fields) <= 100:
            raise ValidationError("fields must be a list of 1 to 100 field classifications.")
        changed: list[dict[str, object]] = []
        for candidate in fields:
            item = require_object(candidate, "field classification")
            field_id = object_id(item.get("id"), "field id")
            current = self._owned("fields", actor.org_id, field_id)
            if int(current["dataset_id"]) != dataset_id:
                raise NotFoundError("The field does not belong to this dataset.")
            classification = choice(item.get("classification"), "classification", CLASSIFICATIONS)
            personal = boolean(item.get("contains_personal"), "contains_personal")
            masking = choice(item.get("masking_rule", "none"), "masking_rule", MASKING_RULES)
            term = text(item.get("glossary_term", ""), "glossary_term", maximum=100, optional=True)
            if personal and classification in {"public", "internal"}:
                raise ValidationError("Fields marked as personal must be classified confidential or restricted.")
            if personal and masking == "none":
                raise ValidationError("Fields marked as personal need a masking rule.")
            self.database.execute(
                "UPDATE fields SET classification = ?, contains_personal = ?, masking_rule = ?, glossary_term = ? WHERE id = ? AND org_id = ? AND dataset_id = ?",
                (classification, int(personal), masking, term, field_id, actor.org_id, dataset_id),
            )
            changed.append(_dict(self._owned("fields", actor.org_id, field_id)))
        self._audit(actor, "dataset.fields_classified", "dataset", dataset_id, {"fields_changed": len(changed)})
        return changed

    def create_contract(self, actor: Principal, dataset_id: int, payload: object) -> dict[str, object]:
        """Append a new immutable contract version for a known dataset."""

        self._dataset_and_source(actor, object_id(dataset_id))
        data = require_object(payload)
        contract = require_object(data.get("contract"), "contract")
        status = choice(data.get("status", "active"), "status", frozenset({"active", "draft", "deprecated"}))
        encoded = bounded_json(contract, "contract", maximum_bytes=8192)
        fields = contract.get("fields")
        if fields is not None and (not isinstance(fields, list) or any(not isinstance(field, str) for field in fields)):
            raise ValidationError("contract.fields must be a list of field names.")
        row = self.database.one("SELECT COALESCE(MAX(version), 0) AS version FROM contracts WHERE org_id = ? AND dataset_id = ?", (actor.org_id, dataset_id))
        version = int(row["version"]) + 1
        identifier = self.database.execute(
            "INSERT INTO contracts(org_id, dataset_id, version, contract_json, status, created_by, created_at) VALUES(?, ?, ?, ?, ?, ?, ?)",
            (actor.org_id, dataset_id, version, encoded, status, actor.id, utc_now()),
        )
        self._audit(actor, "contract.version_created", "contract", identifier, {"dataset_id": dataset_id, "version": version, "status": status})
        created = self.database.one("SELECT * FROM contracts WHERE id = ? AND org_id = ?", (identifier, actor.org_id))
        return _json_column(_dict(created), "contract_json")

    def list_contracts(self, actor: Principal, dataset_id: int) -> list[dict[str, object]]:
        """Return every contract version in ascending sequence for review."""

        self._dataset_and_source(actor, object_id(dataset_id))
        return [_json_column(item, "contract_json") for item in _rows(self.database.many(
            "SELECT * FROM contracts WHERE org_id = ? AND dataset_id = ? ORDER BY version", (actor.org_id, dataset_id)
        ))]

    def create_quality_rule(self, actor: Principal, dataset_id: int, payload: object) -> dict[str, object]:
        """Create a named rule after checking that its referenced field exists."""

        self._dataset_and_source(actor, object_id(dataset_id))
        data = require_object(payload)
        rule_name = name(data.get("name"), "rule name")
        kind = choice(data.get("kind"), "quality rule kind", QUALITY_KINDS)
        config = validate_quality_config(kind, data.get("config"))
        field = self.database.one(
            "SELECT id FROM fields WHERE org_id = ? AND dataset_id = ? AND name = ?",
            (actor.org_id, dataset_id, config["field"]),
        )
        if field is None:
            raise ValidationError("The quality rule field does not exist in this dataset.")
        identifier = self._dedupe_integrity(
            lambda: self.database.execute(
                "INSERT INTO quality_rules(org_id, dataset_id, name, kind, config_json, enabled, created_by, created_at) VALUES(?, ?, ?, ?, ?, 1, ?, ?)",
                (actor.org_id, dataset_id, rule_name, kind, canonical_json(config), actor.id, utc_now()),
            )
        )
        self._audit(actor, "quality.rule_created", "quality_rule", identifier, {"dataset_id": dataset_id, "kind": kind})
        return _json_column(_dict(self.database.one("SELECT * FROM quality_rules WHERE id = ? AND org_id = ?", (identifier, actor.org_id))), "config_json")

    def list_quality_rules(self, actor: Principal, dataset_id: int) -> list[dict[str, object]]:
        """List rule definitions but never include fixture row values."""

        self._dataset_and_source(actor, object_id(dataset_id))
        return [_json_column(item, "config_json") for item in _rows(self.database.many(
            "SELECT * FROM quality_rules WHERE org_id = ? AND dataset_id = ? ORDER BY id", (actor.org_id, dataset_id)
        ))]

    def run_quality(self, actor: Principal, dataset_id: int) -> dict[str, object]:
        """Execute enabled rules over in-memory synthetic records and store aggregates."""

        require(actor, "quality.run")
        self._assert_dataset_policy(actor, object_id(dataset_id), "quality.run")
        _, source = self._dataset_and_source(actor, object_id(dataset_id))
        fixture = get_fixture(str(source["connector"]))
        rows = run_fixture(fixture.key)
        rules = _rows(self.database.many(
            "SELECT * FROM quality_rules WHERE org_id = ? AND dataset_id = ? AND enabled = 1 ORDER BY id",
            (actor.org_id, dataset_id),
        ))
        fields = {
            str(item["name"])
            for item in self.database.many("SELECT name FROM fields WHERE org_id = ? AND dataset_id = ?", (actor.org_id, dataset_id))
        }
        aggregate = evaluate_dataset(rules, rows, fields)
        timestamp = utc_now()
        run_id = self.database.execute(
            "INSERT INTO quality_runs(org_id, dataset_id, row_count, passed, failed, created_at) VALUES(?, ?, ?, ?, ?, ?)",
            (actor.org_id, dataset_id, aggregate["row_count"], aggregate["passed"], aggregate["failed"], timestamp),
        )
        for result in aggregate["results"]:
            self.database.execute(
                "INSERT INTO quality_results(org_id, run_id, rule_id, passed, failed, ratio, message) VALUES(?, ?, ?, ?, ?, ?, ?)",
                (actor.org_id, run_id, result["rule_id"], result["passed"], result["failed"], result["ratio"], result["message"]),
            )
        self._audit(actor, "quality.run_completed", "quality_run", run_id, {"dataset_id": dataset_id, "row_count": aggregate["row_count"], "failed": aggregate["failed"]})
        return {"id": run_id, "dataset_id": dataset_id, "created_at": timestamp, **aggregate}

    def list_quality_runs(self, actor: Principal, dataset_id: int) -> list[dict[str, object]]:
        """Return recent rule outcomes and their aggregate counts."""

        self._dataset_and_source(actor, object_id(dataset_id))
        runs = _rows(self.database.many(
            "SELECT * FROM quality_runs WHERE org_id = ? AND dataset_id = ? ORDER BY id DESC LIMIT 50",
            (actor.org_id, dataset_id),
        ))
        for run in runs:
            run["results"] = _rows(self.database.many(
                "SELECT qr.id, qr.rule_id, r.name AS rule_name, r.kind, qr.passed, qr.failed, qr.ratio, qr.message "
                "FROM quality_results qr JOIN quality_rules r ON r.id = qr.rule_id "
                "WHERE qr.org_id = ? AND qr.run_id = ? ORDER BY qr.id",
                (actor.org_id, run["id"]),
            ))
        return runs

    def create_glossary_term(self, actor: Principal, payload: object) -> dict[str, object]:
        """Register a short business definition within the current organization."""

        data = require_object(payload)
        term_name = name(data.get("name"), "term name")
        definition = text(data.get("definition"), "definition", maximum=1000)
        owner = name(data.get("owner", actor.display_name), "owner")
        identifier = self._dedupe_integrity(lambda: self.database.execute(
            "INSERT INTO glossary_terms(org_id, name, definition, owner, created_at) VALUES(?, ?, ?, ?, ?)",
            (actor.org_id, term_name, definition, owner, utc_now()),
        ))
        self._audit(actor, "glossary.term_created", "glossary_term", identifier, {"name": term_name})
        return _dict(self.database.one("SELECT * FROM glossary_terms WHERE id = ? AND org_id = ?", (identifier, actor.org_id)))

    def list_glossary(self, actor: Principal) -> list[dict[str, object]]:
        """List only glossary terms belonging to the current organization."""

        return _rows(self.database.many("SELECT * FROM glossary_terms WHERE org_id = ? ORDER BY name LIMIT 200", (actor.org_id,)))

    def link_glossary_term(self, actor: Principal, dataset_id: int, payload: object) -> dict[str, object]:
        """Attach a same-organization glossary term to a dataset."""

        self._dataset_and_source(actor, object_id(dataset_id))
        data = require_object(payload)
        term_id = object_id(data.get("term_id"), "term_id")
        if self.database.one("SELECT id FROM glossary_terms WHERE id = ? AND org_id = ?", (term_id, actor.org_id)) is None:
            raise NotFoundError("The glossary term does not exist in your organization.")
        self._dedupe_integrity(lambda: self.database.execute(
            "INSERT INTO dataset_terms(org_id, dataset_id, term_id) VALUES(?, ?, ?)", (actor.org_id, dataset_id, term_id)
        ))
        self._audit(actor, "glossary.term_linked", "dataset", dataset_id, {"term_id": term_id})
        return {"dataset_id": dataset_id, "term_id": term_id, "linked": True}

    def create_lineage(self, actor: Principal, payload: object) -> dict[str, object]:
        """Add a directed data flow after checking both tenant and cycle safety."""

        data = require_object(payload)
        upstream = object_id(data.get("upstream_id"), "upstream_id")
        downstream = object_id(data.get("downstream_id"), "downstream_id")
        self._owned("datasets", actor.org_id, upstream)
        self._owned("datasets", actor.org_id, downstream)
        if upstream == downstream:
            raise ValidationError("A dataset cannot be its own upstream source.")
        cycle = self.database.one(
            "WITH RECURSIVE reachable(id) AS (SELECT downstream_id FROM lineage_edges WHERE org_id = ? AND upstream_id = ? "
            "UNION SELECT e.downstream_id FROM lineage_edges e JOIN reachable r ON e.upstream_id = r.id WHERE e.org_id = ?) "
            "SELECT 1 FROM reachable WHERE id = ? LIMIT 1",
            (actor.org_id, downstream, actor.org_id, upstream),
        )
        if cycle:
            raise ConflictError("This lineage edge would create a cycle.")
        transformation = text(data.get("transformation"), "transformation", maximum=500)
        identifier = self._dedupe_integrity(lambda: self.database.execute(
            "INSERT INTO lineage_edges(org_id, upstream_id, downstream_id, transformation, created_at) VALUES(?, ?, ?, ?, ?)",
            (actor.org_id, upstream, downstream, transformation, utc_now()),
        ))
        self._audit(actor, "lineage.edge_created", "lineage", identifier, {"upstream_id": upstream, "downstream_id": downstream})
        return _dict(self.database.one("SELECT * FROM lineage_edges WHERE id = ? AND org_id = ?", (identifier, actor.org_id)))

    def list_lineage(self, actor: Principal) -> list[dict[str, object]]:
        """Return the organization's lineage graph with safe dataset labels."""

        return _rows(self.database.many(
            "SELECT e.*, u.name AS upstream_name, d.name AS downstream_name FROM lineage_edges e "
            "JOIN datasets u ON u.id = e.upstream_id JOIN datasets d ON d.id = e.downstream_id "
            "WHERE e.org_id = ? ORDER BY e.id LIMIT 500",
            (actor.org_id,),
        ))

    def set_access_policy(self, actor: Principal, dataset_id: int, payload: object) -> dict[str, object]:
        """Create or replace one role/action decision for a dataset."""

        self._dataset_and_source(actor, object_id(dataset_id))
        data = require_object(payload)
        role = choice(data.get("role"), "role", ROLES)
        action = choice(data.get("action"), "action", frozenset({"read", "quality.run", "export"}))
        decision = choice(data.get("decision"), "decision", frozenset({"allow", "deny"}))
        now = utc_now()
        self.database.execute(
            "INSERT INTO access_policies(org_id, dataset_id, role, action, decision, created_by, created_at) VALUES(?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(dataset_id, role, action) DO UPDATE SET decision = excluded.decision, created_by = excluded.created_by, created_at = excluded.created_at",
            (actor.org_id, dataset_id, role, action, decision, actor.id, now),
        )
        self._audit(actor, "access_policy.updated", "dataset", dataset_id, {"role": role, "action": action, "decision": decision})
        return _dict(self.database.one(
            "SELECT * FROM access_policies WHERE org_id = ? AND dataset_id = ? AND role = ? AND action = ?",
            (actor.org_id, dataset_id, role, action),
        ))

    def list_access_policies(self, actor: Principal, dataset_id: int | None = None) -> list[dict[str, object]]:
        """List explicit role policies, optionally restricted to one dataset."""

        if dataset_id is None:
            return _rows(self.database.many("SELECT * FROM access_policies WHERE org_id = ? ORDER BY dataset_id, role, action LIMIT 500", (actor.org_id,)))
        self._dataset_and_source(actor, object_id(dataset_id))
        return _rows(self.database.many("SELECT * FROM access_policies WHERE org_id = ? AND dataset_id = ? ORDER BY role, action", (actor.org_id, dataset_id)))

    def create_consent(self, actor: Principal, payload: object) -> dict[str, object]:
        """Store consent status against a keyed subject reference, never its raw value."""

        data = require_object(payload)
        subject = text(data.get("subject_ref"), "subject_ref", minimum=8, maximum=120)
        purpose = name(data.get("purpose"), "purpose")
        status = choice(data.get("status", "granted"), "status", frozenset({"granted", "revoked"}))
        duration = integer(data.get("duration_days", 365), "duration_days", minimum=1, maximum=3650)
        subject_hash = digest_subject(self.subject_secret, subject)
        captured = utc_now()
        captured = utc_now()
        expires = date_after_days(duration)
        identifier = self.database.execute(
            "INSERT INTO consent_records(org_id, subject_hash, purpose, status, captured_at, expires_at) VALUES(?, ?, ?, ?, ?, ?)",
            (actor.org_id, subject_hash, purpose, status, captured, expires),
        )
        self._audit(actor, "consent.recorded", "consent", identifier, {"purpose": purpose, "status": status, "subject_ref": "[redacted]"})
        return {"id": identifier, "purpose": purpose, "status": status, "captured_at": captured, "expires_at": expires, "subject_ref": f"hmac-sha256:{subject_hash[:10]}…"}

    def list_consent(self, actor: Principal) -> list[dict[str, object]]:
        """Show minimized consent metadata with a short non-reversible reference."""

        records = _rows(self.database.many("SELECT * FROM consent_records WHERE org_id = ? ORDER BY id DESC LIMIT 100", (actor.org_id,)))
        for record in records:
            record["subject_ref"] = f"hmac-sha256:{str(record.pop('subject_hash'))[:10]}…"
        return records

    def create_privacy_request(self, actor: Principal, payload: object) -> dict[str, object]:
        """Submit a data subject request with a pseudonymous, tenant-specific reference."""

        data = require_object(payload)
        subject = text(data.get("subject_ref"), "subject_ref", minimum=8, maximum=120)
        request_type = choice(data.get("request_type"), "request_type", REQUEST_TYPES)
        notes = redact_text(text(data.get("notes", ""), "notes", minimum=0, maximum=1000, optional=True), limit=400)
        due_days = integer(data.get("due_in_days", 30), "due_in_days", minimum=1, maximum=365)
        subject_hash = digest_subject(self.subject_secret + str(actor.org_id).encode(), subject)
        now = utc_now()
        identifier = self.database.execute(
            "INSERT INTO privacy_requests(org_id, subject_hash, request_type, status, notes, created_by, due_at, created_at, updated_at) VALUES(?, ?, ?, 'pending_review', ?, ?, ?, ?, ?)",
            (actor.org_id, subject_hash, request_type, notes, actor.id, date_after_days(due_days), now, now),
        )
        self._audit(actor, "privacy_request.submitted", "privacy_request", identifier, {"request_type": request_type, "status": "pending_review", "subject_ref": "[redacted]"})
        return self._request_view(actor.org_id, identifier)

    def _request_view(self, org_id: int, identifier: int) -> dict[str, object]:
        """Shape a request for the API without exposing its stable subject digest."""

        record = _dict(self._owned("privacy_requests", org_id, identifier))
        digest = str(record.pop("subject_hash"))
        record["subject_ref"] = f"hmac-sha256:{digest[:10]}"
        return record

    def list_privacy_requests(self, actor: Principal) -> list[dict[str, object]]:
        """List requests within the caller's organization using masked references."""

        rows = self.database.many("SELECT id FROM privacy_requests WHERE org_id = ? ORDER BY id DESC LIMIT 100", (actor.org_id,))
        return [self._request_view(actor.org_id, int(row["id"])) for row in rows]

    def review_object(
        self, reviewer: Principal, object_type: str, identifier: int, decision: str, comment: str = ""
    ) -> dict[str, object]:
        """Record approval evidence and transition a request, assessment, or exception."""

        object_kind = choice(object_type, "object_type", frozenset({"privacy_request", "impact_assessment", "exception"}))
        action = choice(decision, "decision", frozenset({"approve", "reject"}))
        safe_comment = redact_text(text(comment, "comment", minimum=0, maximum=500, optional=True), limit=240)
        table = {"privacy_request": "privacy_requests", "impact_assessment": "impact_assessments", "exception": "exceptions"}[object_kind]
        target = self._owned(table, reviewer.org_id, object_id(identifier))
        if int(target["created_by"]) == reviewer.id:
            raise ConflictError("A different reviewer must decide this item.")
        current = str(target["status"])
        expected = "pending_review" if object_kind == "privacy_request" else "draft"
        if current != expected:
            raise ConflictError("The item is no longer awaiting its first review decision.")
        resulting = "approved" if action == "approve" else "rejected"
        now = utc_now()
        payload = {
            "org_id": reviewer.org_id,
            "object_type": object_kind,
            "object_id": identifier,
            "decision": action,
            "reviewer_id": reviewer.id,
            "comment": safe_comment,
            "created_at": now,
        }
        evidence_hash = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
        self.database.execute(f"UPDATE {table} SET status = ?, updated_at = ? WHERE id = ? AND org_id = ?" if object_kind == "privacy_request" else f"UPDATE {table} SET status = ? WHERE id = ? AND org_id = ?", (resulting, now, identifier, reviewer.org_id) if object_kind == "privacy_request" else (resulting, identifier, reviewer.org_id))
        approval_id = self.database.execute(
            "INSERT INTO approvals(org_id, object_type, object_id, action, decision, reviewer_id, comment, created_at, evidence_hash) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (reviewer.org_id, object_kind, identifier, "review", action, reviewer.id, safe_comment, now, evidence_hash),
        )
        audit = self._audit(reviewer, f"{object_kind}.reviewed", object_kind, identifier, {"decision": action, "evidence_hash": evidence_hash})
        return {"approval_id": approval_id, "object_type": object_kind, "object_id": identifier, "decision": action, "status": resulting, "reviewer": reviewer.display_name, "created_at": now, "evidence_hash": evidence_hash, "audit_event_hash": audit["event_hash"]}

    def fulfill_request(self, actor: Principal, identifier: int, payload: object) -> dict[str, object]:
        """Complete an approved request with evidence that no live source was mutated."""

        target = self._owned("privacy_requests", actor.org_id, object_id(identifier))
        if target["status"] != "approved":
            raise ConflictError("Only an approved request can be fulfilled.")
        data = require_object(payload)
        method = choice(data.get("method", "simulated_review"), "method", frozenset({"simulated_review", "access_package", "deletion_recorded"}))
        if method == "access_package" and target["request_type"] not in {"access", "portability"}:
            raise ValidationError("An access package applies only to access or portability requests.")
        if method == "deletion_recorded" and target["request_type"] != "deletion":
            raise ValidationError("A deletion record applies only to deletion requests.")
        now = utc_now()
        evidence = {"request_id": identifier, "request_type": target["request_type"], "method": method, "completed_at": now, "source_mutated": False}
        evidence_hash = hashlib.sha256(canonical_json(evidence).encode("utf-8")).hexdigest()
        self.database.execute("UPDATE privacy_requests SET status = 'fulfilled', updated_at = ?, evidence_hash = ? WHERE id = ? AND org_id = ?", (now, evidence_hash, identifier, actor.org_id))
        self._audit(actor, "privacy_request.fulfilled", "privacy_request", identifier, {**evidence, "evidence_hash": evidence_hash})
        return {**evidence, "status": "fulfilled", "evidence_hash": evidence_hash}

    def create_impact_assessment(self, actor: Principal, payload: object) -> dict[str, object]:
        """Record a human-authored impact review with a bounded risk vocabulary."""

        data = require_object(payload)
        dataset_id = object_id(data.get("dataset_id"), "dataset_id")
        self._owned("datasets", actor.org_id, dataset_id)
        title = name(data.get("title"), "title")
        risk = choice(data.get("risk_level"), "risk_level", frozenset({"low", "medium", "high"}))
        controls = redact_text(text(data.get("controls"), "controls", maximum=1000), limit=700)
        identifier = self.database.execute(
            "INSERT INTO impact_assessments(org_id, dataset_id, title, risk_level, controls, status, created_by, created_at) VALUES(?, ?, ?, ?, ?, 'draft', ?, ?)",
            (actor.org_id, dataset_id, title, risk, controls, actor.id, utc_now()),
        )
        self._audit(actor, "impact_assessment.created", "impact_assessment", identifier, {"dataset_id": dataset_id, "risk_level": risk})
        return _dict(self.database.one("SELECT * FROM impact_assessments WHERE id = ? AND org_id = ?", (identifier, actor.org_id)))

    def list_impact_assessments(self, actor: Principal) -> list[dict[str, object]]:
        """List current-organization assessment metadata."""

        return _rows(self.database.many(
            "SELECT a.*, d.name AS dataset_name FROM impact_assessments a JOIN datasets d ON d.id = a.dataset_id WHERE a.org_id = ? ORDER BY a.id DESC LIMIT 100",
            (actor.org_id,),
        ))

    def create_exception(self, actor: Principal, payload: object) -> dict[str, object]:
        """Document a time-bounded exception that starts in a reviewable state."""

        data = require_object(payload)
        dataset_id = object_id(data.get("dataset_id"), "dataset_id")
        self._owned("datasets", actor.org_id, dataset_id)
        category = name(data.get("category"), "category")
        justification = redact_text(text(data.get("justification"), "justification", maximum=1000), limit=700)
        expires = parse_iso_date(data.get("expires_at"), "expires_at")
        identifier = self.database.execute(
            "INSERT INTO exceptions(org_id, dataset_id, category, justification, expires_at, status, created_by, created_at) VALUES(?, ?, ?, ?, ?, 'draft', ?, ?)",
            (actor.org_id, dataset_id, category, justification, expires, actor.id, utc_now()),
        )
        self._audit(actor, "exception.submitted", "exception", identifier, {"dataset_id": dataset_id, "category": category, "expires_at": expires})
        return _dict(self.database.one("SELECT * FROM exceptions WHERE id = ? AND org_id = ?", (identifier, actor.org_id)))

    def list_exceptions(self, actor: Principal) -> list[dict[str, object]]:
        """List exception records for the authenticated organization."""

        return _rows(self.database.many("SELECT * FROM exceptions WHERE org_id = ? ORDER BY id DESC LIMIT 100", (actor.org_id,)))

    def list_approvals(self, actor: Principal) -> list[dict[str, object]]:
        """Return decision evidence without principal tokens or subject identifiers."""

        return _rows(self.database.many(
            "SELECT a.id, a.object_type, a.object_id, a.action, a.decision, p.display_name AS reviewer, a.comment, a.created_at, a.evidence_hash "
            "FROM approvals a JOIN principals p ON p.id = a.reviewer_id WHERE a.org_id = ? ORDER BY a.id DESC LIMIT 100",
            (actor.org_id,),
        ))

    def get_retention(self, actor: Principal) -> dict[str, object]:
        """Read this organization's configured lifecycle window."""

        row = self.database.one("SELECT slug, name, retention_days FROM organizations WHERE id = ?", (actor.org_id,))
        if row is None:
            raise NotFoundError("The organization is not available.")
        return _dict(row)

    def set_retention(self, actor: Principal, payload: object) -> dict[str, object]:
        """Update retention policy in a bounded, explicit operation."""

        data = require_object(payload)
        days = integer(data.get("retention_days"), "retention_days", minimum=1, maximum=36500)
        self.database.execute("UPDATE organizations SET retention_days = ? WHERE id = ?", (days, actor.org_id))
        self.database.execute("UPDATE datasets SET retention_days = ? WHERE org_id = ?", (days, actor.org_id))
        self._audit(actor, "retention.policy_updated", "organization", actor.org_id, {"retention_days": days})
        return self.get_retention(actor)

    def purge_expired(self, actor: Principal) -> dict[str, object]:
        """Apply configured retention only to closed requests and expired records."""

        days = int(self.get_retention(actor)["retention_days"])
        removed = self.database.purge_expired(actor.org_id, days)
        evidence = self._audit(actor, "retention.purge_completed", "organization", actor.org_id, {"retention_days": days, "removed_counts": removed})
        return {"retention_days": days, "removed_counts": removed, "audit_event_hash": evidence["event_hash"]}

    def list_audit(self, actor: Principal, *, limit: int = 100) -> list[dict[str, object]]:
        """Return a bounded metadata view of the event evidence chain."""

        bounded = integer(limit, "limit", minimum=1, maximum=200)
        return _rows(self.database.many(
            "SELECT e.id, e.actor_id, p.display_name AS actor, e.action, e.entity_type, e.entity_id, e.summary_json, e.previous_hash, e.event_hash, e.created_at "
            "FROM audit_events e JOIN principals p ON p.id = e.actor_id WHERE e.org_id = ? ORDER BY e.id DESC LIMIT ?",
            (actor.org_id, bounded),
        ))

    def verify_audit(self, actor: Principal) -> dict[str, object]:
        """Recalculate the organization-specific event hash chain."""

        return self.database.verify_audit_chain(actor.org_id)

    def _report_rows(self, actor: Principal, scope: str) -> list[dict[str, object]]:
        """Build one allowlisted export from existing aggregate governance data."""

        if scope == "catalog":
            return self.list_datasets(actor)
        if scope == "quality":
            return _rows(self.database.many(
                "SELECT r.id, r.dataset_id, d.name AS dataset, r.row_count, r.passed, r.failed, r.created_at FROM quality_runs r JOIN datasets d ON d.id = r.dataset_id WHERE r.org_id = ? AND NOT EXISTS (SELECT 1 FROM access_policies p WHERE p.org_id = r.org_id AND p.dataset_id = r.dataset_id AND p.role = ? AND p.action = 'export' AND p.decision = 'deny') ORDER BY r.id DESC LIMIT 500",
                (actor.org_id, actor.role),
            ))
        if scope == "privacy":
            return self.list_privacy_requests(actor)
        if scope == "approvals":
            return self.list_approvals(actor)
        if scope == "audit":
            rows = self.list_audit(actor, limit=200)
            for row in rows:
                row["summary"] = json.loads(row.pop("summary_json"))
            return rows
        raise ValidationError("scope must be catalog, quality, privacy, approvals, or audit.")

    def create_export(self, actor: Principal, payload: object) -> dict[str, object]:
        """Create an auditable JSON or CSV export from tenant-scoped aggregates."""

        data = require_object(payload)
        scope = choice(data.get("scope"), "scope", frozenset({"catalog", "quality", "privacy", "approvals", "audit"}))
        export_format = choice(data.get("format", "json"), "format", frozenset({"json", "csv"}))
        if scope in {"privacy", "approvals"}:
            require(actor, "privacy.read")
        if scope == "audit":
            require(actor, "reports.read")
        records = self._report_rows(actor, scope)
        if scope == "catalog":
            records = [record for record in records if self._policy_allows_export(actor, int(record["id"]))]
        serialized = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if export_format == "csv":
            output = io.StringIO(newline="")
            columns = sorted({key for record in records for key in record})
            writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
            if columns:
                writer.writeheader()
                writer.writerows(records)
            serialized = output.getvalue()
        content_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        identifier = self.database.execute(
            "INSERT INTO exports(org_id, requested_by, format, scope, row_count, payload_json, payload_hash, created_at) VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (actor.org_id, actor.id, export_format, scope, len(records), serialized, content_hash, utc_now()),
        )
        self._audit(actor, "export.created", "export", identifier, {"format": export_format, "scope": scope, "row_count": len(records), "sha256": content_hash})
        return {"id": identifier, "format": export_format, "scope": scope, "row_count": len(records), "sha256": content_hash, "created_at": utc_now()}

    def get_export(self, actor: Principal, identifier: int) -> dict[str, object]:
        """Retrieve an organization's export and audit the access to its evidence."""

        row = self.database.one("SELECT * FROM exports WHERE id = ? AND org_id = ?", (object_id(identifier), actor.org_id))
        if row is None:
            raise NotFoundError("The export does not exist in your organization.")
        payload = str(row["payload_json"])
        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != row["payload_hash"]:
            raise ConflictError("The stored export evidence failed its integrity check.")
        self._audit(actor, "export.downloaded", "export", identifier, {"scope": row["scope"], "sha256": row["payload_hash"]})
        return {"id": identifier, "format": row["format"], "scope": row["scope"], "row_count": row["row_count"], "sha256": row["payload_hash"], "created_at": row["created_at"], "payload": payload}

    def report_summary(self, actor: Principal) -> dict[str, object]:
        """Produce counts and recent aggregate quality for the dashboard."""

        tables = ("sources", "datasets", "glossary_terms", "privacy_requests", "approvals", "impact_assessments", "exceptions")
        counts: dict[str, int] = {}
        for table in tables:
            row = self.database.one(f"SELECT count(*) AS total FROM {table} WHERE org_id = ?", (actor.org_id,))
            counts[table] = int(row["total"])
        if "privacy.read" not in ROLE_CAPABILITIES.get(actor.role, frozenset()) and "*" not in ROLE_CAPABILITIES.get(actor.role, frozenset()):
            counts["privacy_requests"] = 0
            counts["approvals"] = 0
        quality = self.database.one(
            "SELECT count(*) AS runs, COALESCE(sum(failed), 0) AS failed_rows, COALESCE(sum(row_count), 0) AS scanned_rows FROM quality_runs WHERE org_id = ?",
            (actor.org_id,),
        )
        request_states = _rows(self.database.many(
            "SELECT status, count(*) AS total FROM privacy_requests WHERE org_id = ? GROUP BY status ORDER BY status",
            (actor.org_id,),
        ))
        return {
            "organization": actor.org_slug,
            "role": actor.role,
            "counts": counts,
            "quality": _dict(quality),
            "privacy_request_states": request_states,
            "retention": self.get_retention(actor),
            "audit_chain": self.verify_audit(actor),
            "generated_at": utc_now(),
        }

    def dashboard(self, actor: Principal) -> dict[str, object]:
        """Collect a small dashboard payload without returning connector rows."""

        return {
            "summary": self.report_summary(actor),
            "sources": self.list_sources(actor),
            "datasets": self.list_datasets(actor),
            "requests": self.list_privacy_requests(actor) if self._has(actor, "privacy.read") else [],
            "approvals": self.list_approvals(actor) if self._has(actor, "privacy.read") else [],
            "connectors": self.list_connectors(),
            "recent_quality": [
                {"dataset_id": dataset["id"], "dataset_name": dataset["name"], "runs": self.list_quality_runs(actor, int(dataset["id"]))[:2]}
                for dataset in self.list_datasets(actor)
            ],
        }

    def list_governance(self, actor: Principal) -> dict[str, object]:
        """Expose the operational governance inventory in a single UI call."""

        result = {
            "glossary": self.list_glossary(actor),
            "lineage": self.list_lineage(actor),
            "access_policies": self.list_access_policies(actor),
            "impact_assessments": self.list_impact_assessments(actor),
            "exceptions": self.list_exceptions(actor),
            "retention": self.get_retention(actor),
        }
        if self._has(actor, "privacy.read"):
            result["consent"] = self.list_consent(actor)
            result["approvals"] = self.list_approvals(actor)
        return result

    @staticmethod
    def _has(actor: Principal, capability: str) -> bool:
        """Check one capability when shaping aggregate UI responses."""

        capabilities = ROLE_CAPABILITIES.get(actor.role, frozenset())
        return "*" in capabilities or capability in capabilities

    def _policy_allows_export(self, actor: Principal, dataset_id: int) -> bool:
        """Apply explicit export denials to one dataset during report assembly."""

        row = self.database.one(
            "SELECT decision FROM access_policies WHERE org_id = ? AND dataset_id = ? AND role = ? AND action = 'export'",
            (actor.org_id, dataset_id, actor.role),
        )
        return row is None or row["decision"] == "allow"
