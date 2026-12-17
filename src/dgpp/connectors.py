"""Deterministic local connectors and masking helpers for synthetic examples."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import Any, Callable

from .models import ValidationError


@dataclass(frozen=True)
class ConnectorDescriptor:
    """Public connector facts, including a visible simulation indicator."""

    connector_id: str
    label: str
    simulated: bool
    description: str


@dataclass(frozen=True)
class SyntheticConnector:
    """Connector boundary returning deterministic rows with no real identities."""

    descriptor: ConnectorDescriptor
    _provider: Callable[[], list[dict[str, Any]]]

    def read_rows(self, requested_fields: set[str]) -> list[dict[str, Any]]:
        """Return bounded field subsets and reject unknown schema selections."""

        rows = self._provider()
        known = set(rows[0])
        if not requested_fields.issubset(known):
            raise ValidationError("dataset schema refers to an unsupported connector field")
        return [{key: value for key, value in row.items() if key in requested_fields} for row in rows]

    def schema_names(self) -> tuple[str, ...]:
        """Return a stable ordered schema without exposing any fixture values."""

        rows = self._provider()
        if not rows:
            return ()
        return tuple(rows[0].keys())

    def sample_count(self) -> int:
        """Expose fixture cardinality for the catalog without disclosing rows."""

        return len(self._provider())

    def validate_fixture(self) -> dict[str, object]:
        """Check the connector contract before it is advertised to the API."""

        rows = self._provider()
        if not self.descriptor.simulated:
            raise ValidationError("all bundled connectors must be visibly simulated")
        if not rows or len(rows) > 500:
            raise ValidationError("a simulated connector must provide between one and 500 rows")
        field_names = tuple(rows[0].keys())
        if len(set(field_names)) != len(field_names) or not field_names:
            raise ValidationError("connector fields must be non-empty and unique")
        forbidden = {"email", "phone", "telephone", "address", "full_name", "cpf", "ssn"}
        if forbidden.intersection({field.casefold() for field in field_names}):
            raise ValidationError("synthetic fixtures cannot declare direct identity fields")
        expected = set(field_names)
        for row in rows:
            if set(row) != expected:
                raise ValidationError("fixture rows must use a stable declared schema")
            if any(not isinstance(value, (str, int, float, bool, type(None))) for value in row.values()):
                raise ValidationError("fixture values must be JSON-compatible scalar values")
        return {"id": self.descriptor.connector_id, "simulated": True, "row_count": len(rows), "fields": list(field_names)}


def _ledger_fixture() -> list[dict[str, Any]]:
    """Synthetic ledger fixture with deliberate quality defects for demonstrations."""

    return [
        {"record_key": "REC-DEMO-001", "region_code": "BR-S", "account_tier": "standard", "contact_tag": "person-demo-001"},
        {"record_key": "REC-DEMO-002", "region_code": "BR-SE", "account_tier": "premium", "contact_tag": "person-demo-002"},
        {"record_key": "REC-DEMO-003", "region_code": "BR-S", "account_tier": "standard", "contact_tag": "person-demo-003"},
        {"record_key": "REC-DEMO-004", "region_code": "", "account_tier": "trial", "contact_tag": "person-demo-004"},
        {"record_key": "REC-DEMO-005", "region_code": "BR-NE", "account_tier": "standard", "contact_tag": "person-demo-005"},
    ]


def _events_fixture() -> list[dict[str, Any]]:
    """Synthetic event fixture uses opaque references rather than user details."""

    return [
        {"event_key": "EVT-DEMO-001", "channel": "web", "consent_state": "granted"},
        {"event_key": "EVT-DEMO-002", "channel": "batch", "consent_state": "granted"},
        {"event_key": "EVT-DEMO-003", "channel": "web", "consent_state": "withdrawn"},
        {"event_key": "EVT-DEMO-004", "channel": "api", "consent_state": "granted"},
    ]


CONNECTORS = {
    "synthetic_csv": SyntheticConnector(
        ConnectorDescriptor(
            connector_id="synthetic_csv",
            label="Synthetic CSV fixture",
            simulated=True,
            description="A deterministic local row provider. It does not connect to a network or file.",
        ),
        _ledger_fixture,
    ),
    "synthetic_events": SyntheticConnector(
        ConnectorDescriptor(
            connector_id="synthetic_events",
            label="Synthetic event stream",
            simulated=True,
            description="A fixed local event sample. It does not connect to a broker or service.",
        ),
        _events_fixture,
    ),
}


def public_connectors() -> list[dict[str, Any]]:
    """Return connector descriptions suitable for the authenticated browser UI."""

    public: list[dict[str, Any]] = []
    for connector in CONNECTORS.values():
        diagnostics = connector.validate_fixture()
        public.append({
            "id": connector.descriptor.connector_id,
            "label": connector.descriptor.label,
            "simulated": connector.descriptor.simulated,
            "description": connector.descriptor.description,
            "sample_rows": diagnostics["row_count"],
            "schema_fields": diagnostics["fields"],
        })
    return public


def validate_connector_catalog() -> dict[str, object]:
    """Return aggregate registry checks for diagnostics and synthetic setup tests."""

    if not CONNECTORS:
        raise ValidationError("at least one local simulated connector must be registered")
    checked = [connector.validate_fixture() for connector in CONNECTORS.values()]
    identities = [str(item["id"]) for item in checked]
    if len(identities) != len(set(identities)):
        raise ValidationError("connector identifiers must be unique")
    return {
        "connector_count": len(checked),
        "all_simulated": all(bool(item["simulated"]) for item in checked),
        "total_synthetic_rows": sum(int(item["row_count"]) for item in checked),
        "connectors": checked,
    }


def read_synthetic_rows(connector_id: str, fields: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Resolve the connector by allowlisted identifier and project schema fields."""

    connector = CONNECTORS.get(connector_id)
    if connector is None:
        raise ValidationError("connector_id must identify a local simulated connector")
    return connector.read_rows({field["name"] for field in fields})


def mask_value(value: Any, mode: str, secret: bytes) -> str:
    """Mask one synthetic value using a policy mode, with a keyed token option."""

    text = str(value)
    if mode == "redact":
        return "[REDACTED]"
    if mode == "partial":
        if len(text) <= 4:
            return "*" * len(text)
        return text[:2] + ("*" * (len(text) - 4)) + text[-2:]
    if mode == "tokenize":
        digest = hmac.new(secret, text.encode("utf-8"), hashlib.sha256).hexdigest()
        return "tok_" + digest[:12]
    raise ValidationError("masking mode must be redact, partial, or tokenize")
