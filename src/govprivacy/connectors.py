"""Local simulated source connectors with synthetic, non-production fixtures."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from govprivacy.errors import ValidationError


@dataclass(frozen=True, slots=True)
class FieldFixture:
    """A simulated column description returned by a connector."""

    name: str
    data_type: str
    classification: str
    contains_personal: bool
    masking_rule: str


@dataclass(frozen=True, slots=True)
class ConnectorFixture:
    """Schema and rows for one deterministic in-process example connector."""

    key: str
    display_name: str
    description: str
    table_name: str
    fields: tuple[FieldFixture, ...]
    rows: tuple[dict[str, Any], ...]


def _orders_fixture() -> ConnectorFixture:
    """Create a small retail order fixture with deliberately varied quality."""

    now = datetime.now(UTC)
    rows = (
        {"order_id": "ORD-001", "customer_ref": "SYN-1001", "amount": 49.5, "status": "paid", "created_at": now.isoformat()},
        {"order_id": "ORD-002", "customer_ref": "SYN-1002", "amount": 22.0, "status": "pending", "created_at": now.isoformat()},
        {"order_id": "ORD-003", "customer_ref": "SYN-1003", "amount": -4.0, "status": "paid", "created_at": now.isoformat()},
        {"order_id": "ORD-003", "customer_ref": "SYN-1004", "amount": 10.0, "status": "unknown", "created_at": now.isoformat()},
        {"order_id": "ORD-005", "customer_ref": None, "amount": 0.0, "status": "paid", "created_at": now.isoformat()},
    )
    fields = (
        FieldFixture("order_id", "identifier", "internal", False, "none"),
        FieldFixture("customer_ref", "identifier", "confidential", True, "hash"),
        FieldFixture("amount", "number", "internal", False, "none"),
        FieldFixture("status", "string", "internal", False, "none"),
        FieldFixture("created_at", "timestamp", "internal", False, "generalize"),
    )
    return ConnectorFixture(
        "sample_orders",
        "Synthetic orders fixture",
        "In-memory rows with duplicate, missing, negative, and unrecognized values for quality demonstrations.",
        "orders",
        fields,
        rows,
    )


def _support_fixture() -> ConnectorFixture:
    """Create a support fixture using reserved invalid-domain addresses only."""

    now = datetime.now(UTC)
    rows = tuple(
        {
            "ticket_id": f"TKT-{index:03d}",
            "contact_ref": f"SYN-{2000 + index}",
            "email_example": f"person-{index:03d}@example.invalid",
            "priority": priority,
            "opened_at": (now - timedelta(days=index)).isoformat(),
        }
        for index, priority in enumerate(("normal", "urgent", "normal", "low", "urgent"), start=1)
    )
    fields = (
        FieldFixture("ticket_id", "identifier", "internal", False, "none"),
        FieldFixture("contact_ref", "identifier", "confidential", True, "hash"),
        FieldFixture("email_example", "string", "restricted", True, "redact"),
        FieldFixture("priority", "string", "internal", False, "none"),
        FieldFixture("opened_at", "timestamp", "internal", False, "generalize"),
    )
    return ConnectorFixture(
        "sample_support",
        "Synthetic support fixture",
        "In-memory support records; email-like examples use the reserved .invalid domain and are never exported.",
        "tickets",
        fields,
        rows,
    )


FIXTURES = {fixture.key: fixture for fixture in (_orders_fixture(), _support_fixture())}


def list_connectors() -> list[dict[str, object]]:
    """Describe all bundled connectors and label them as simulated."""

    return [
        {
            "key": fixture.key,
            "name": fixture.display_name,
            "simulated": True,
            "storage": "in-memory fixture",
            "description": fixture.description,
            "table": fixture.table_name,
            "fields": [field.__dict__ if hasattr(field, "__dict__") else _field_dict(field) for field in fixture.fields],
            "sample_rows": len(fixture.rows),
        }
        for fixture in FIXTURES.values()
    ]


def _field_dict(field: FieldFixture) -> dict[str, object]:
    """Convert a compact fixture field into a JSON-ready mapping."""

    return {
        "name": field.name,
        "data_type": field.data_type,
        "classification": field.classification,
        "contains_personal": field.contains_personal,
        "masking_rule": field.masking_rule,
    }


def get_fixture(key: str) -> ConnectorFixture:
    """Return a known fixture or fail closed for an unrecognized connector."""

    fixture = FIXTURES.get(key)
    if fixture is None:
        raise ValidationError("connector must name one of the bundled local simulated fixtures.")
    return fixture


def run_fixture(key: str) -> tuple[dict[str, Any], ...]:
    """Return copies of synthetic rows so rules cannot mutate shared fixtures."""

    fixture = get_fixture(key)
    return tuple(dict(row) for row in fixture.rows)
