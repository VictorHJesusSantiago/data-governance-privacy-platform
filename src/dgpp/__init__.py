"""Local-first data governance and privacy operations support platform."""

from .connectors import public_connectors
from .control_catalog import catalog_summary
from .models import (
    CLASSIFICATIONS,
    COLLECTIONS,
    DECISION_REASONS,
    QUALITY_TYPES,
    REQUEST_TYPES,
    Principal,
)
from .service import GovernanceService
from .security import ROLE_CAPABILITIES


__version__ = "1.0.0"
PRODUCT_NAME = "Data Governance & Privacy Platform"
SUPPORT_STATEMENT = (
    "Operational support software for catalog, quality, and privacy workflows. "
    "It does not determine legal compliance."
)


def describe_runtime() -> dict[str, object]:
    """Expose stable product capabilities to the CLI and health diagnostics."""

    return {
        "name": PRODUCT_NAME,
        "version": __version__,
        "python_minimum": "3.11",
        "runtime_dependencies": [],
        "storage": "SQLite",
        "api": "Python standard library HTTP server",
        "support_statement": SUPPORT_STATEMENT,
        "connectors": public_connectors(),
        "operational_control_catalog": catalog_summary(),
        "collections": sorted(COLLECTIONS),
        "classification_labels": sorted(CLASSIFICATIONS),
        "quality_rule_types": sorted(QUALITY_TYPES),
        "privacy_request_types": sorted(REQUEST_TYPES),
        "approval_reason_codes": sorted(DECISION_REASONS),
        "principal_type": Principal.__name__,
        "network_scope": "loopback only",
        "identity_mode": "local synthetic demo accounts with in-memory bearer sessions",
        "legal_position": "operational support; human review required",
    }


def create_platform(database: str | None = None) -> GovernanceService:
    """Construct a service instance using only the configured local database."""

    return GovernanceService(database)


def role_capability_matrix() -> dict[str, list[str]]:
    """Return the real role-to-capability map for diagnostics and administrators."""

    return {role: sorted(capabilities) for role, capabilities in sorted(ROLE_CAPABILITIES.items())}


def feature_summary() -> dict[str, list[str]]:
    """Describe implemented product areas using the live domain vocabulary."""

    return {
        "inventory": ["sources", "datasets", "field classifications", "owners", "glossary", "lineage", "versioned contracts"],
        "quality": ["not_null", "unique", "minimum_length", "allowed_values", "aggregate run evidence"],
        "privacy": ["access requests", "deletion requests", "consent state", "impact assessments", "time-bounded exceptions"],
        "controls": ["role capabilities", "classification ceilings", "retention policies", "masking previews", "approval reasons", "1,000 versioned domain packs with 13,000 metadata-only checks"],
        "operations": ["tenant-scoped SQLite", "hash-chained audit", "minimized JSON exports", "local simulated connectors"],
    }


def diagnose_runtime(database: str) -> dict[str, object]:
    """Inspect local schema, audit evidence, and fixture health without showing identities."""

    service = create_platform(database)
    try:
        with service.storage.transaction() as connection:
            tables = sorted(
                str(row[0])
                for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            )
            organizations = [
                str(row[0])
                for row in connection.execute("SELECT id FROM organizations ORDER BY id").fetchall()
            ]
            schema_version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        required_tables = {"organizations", "users", "records", "audit_events"}
        audit_checks = [service.storage.verify_audit(organization_id) for organization_id in organizations]
        connector_checks = public_connectors()
        control_checks = catalog_summary()
        all_connectors_simulated = bool(connector_checks) and all(
            connector.get("simulated") is True for connector in connector_checks
        )
        return {
            "healthy": required_tables.issubset(tables) and all(valid for valid, _ in audit_checks) and all_connectors_simulated and control_checks["pack_count"] == 1000 and control_checks["check_count"] == 13000,
            "schema_version": schema_version,
            "required_tables_present": sorted(required_tables.intersection(tables)),
            "missing_required_tables": sorted(required_tables - set(tables)),
            "organization_count": len(organizations),
            "audit_chains_valid": all(valid for valid, _ in audit_checks),
            "audit_events_checked": sum(count for _, count in audit_checks),
            "connector_count": len(connector_checks),
            "all_connectors_simulated": all_connectors_simulated,
            "operational_control_catalog": control_checks,
            "storage": "SQLite",
        }
    finally:
        service.storage.close()


def describe_security_posture() -> dict[str, object]:
    """Expose implementation facts and local-edition limits without certification claims."""

    return {
        "tenant_boundary": "organization_id is included in every record key and collection query",
        "password_storage": "salted PBKDF2-HMAC-SHA256",
        "session_storage": "bearer tokens are hashed in an in-memory process map",
        "audit_integrity": "SQLite append-only triggers and a per-organization SHA-256 chain",
        "request_minimization": "synthetic subject references only; approval uses reason codes",
        "external_services": "none",
        "production_gaps": ["no TLS terminator", "no encrypted database at rest", "no external identity provider", "no managed backup service"],
    }


__all__ = [
    "CLASSIFICATIONS",
    "catalog_summary",
    "COLLECTIONS",
    "DECISION_REASONS",
    "GovernanceService",
    "PRODUCT_NAME",
    "QUALITY_TYPES",
    "REQUEST_TYPES",
    "SUPPORT_STATEMENT",
    "__version__",
    "create_platform",
    "describe_security_posture",
    "describe_runtime",
    "diagnose_runtime",
    "feature_summary",
    "public_connectors",
    "role_capability_matrix",
]
