"""Domain input validation and stable identifiers for the governance service."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


class ValidationError(ValueError):
    """An input is syntactically valid JSON but invalid for the domain."""


class NotFoundError(LookupError):
    """A tenant-scoped object does not exist or is not visible to the caller."""


class ConflictError(RuntimeError):
    """The operation conflicts with an object's current lifecycle state."""


class AuthenticationError(RuntimeError):
    """Authentication information is missing, invalid, or expired."""


class AuthorizationError(PermissionError):
    """The authenticated role lacks the requested capability."""


class RateLimitError(RuntimeError):
    """A caller exceeded the small local authentication attempt window."""


ROLES = {"admin", "steward", "privacy", "approver", "viewer"}
CLASSIFICATIONS = {"public", "internal", "confidential", "personal"}
REQUEST_TYPES = {"access", "deletion"}
DECISIONS = {"approve", "deny"}
DECISION_REASONS = {
    "evidence_verified",
    "scope_confirmed",
    "not_in_scope",
    "duplicate_request",
}
QUALITY_TYPES = {"not_null", "unique", "minimum_length", "allowed_values"}
COLLECTIONS = {
    "sources",
    "datasets",
    "glossary",
    "lineage",
    "contracts",
    "quality_rules",
    "quality_runs",
    "access_policies",
    "retention_policies",
    "masking_policies",
    "consents",
    "privacy_requests",
    "impact_assessments",
    "exceptions",
    "approvals",
    "control_runs",
}
NAME_PATTERN = re.compile(r"^[\w][\w .:/-]{0,119}$", re.UNICODE)
FIELD_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
SUBJECT_PATTERN = re.compile(r"^subj-demo-[a-z0-9]{3,24}$")
EMAIL_LIKE = re.compile(r"(?i)\b[^\s@]+@[^\s@]+\.[^\s@]+\b")
PHONE_LIKE = re.compile(r"(?<!\w)(?:\+?\d[\d ().-]{7,}\d)(?!\w)")
ID_PATTERN = re.compile(r"^[a-f0-9-]{36}$")
MAX_FIELDS = 64
MAX_BODY_TEXT = 500


@dataclass(frozen=True)
class Principal:
    """Identity extracted from a short-lived, process-local bearer session."""

    user_id: str
    organization_id: str
    username: str
    role: str


def utc_now() -> str:
    """Return timezone-aware ISO time with stable UTC normalization."""

    return datetime.now(UTC).isoformat(timespec="seconds")


def new_id() -> str:
    """Create an opaque UUID used for persisted objects and audit targets."""

    return str(uuid.uuid4())


def require_object(value: Any, label: str = "request") -> dict[str, Any]:
    """Reject arrays, scalars, and null where the API expects a JSON object."""

    if not isinstance(value, dict):
        raise ValidationError(f"{label} must be a JSON object")
    return value


def clean_text(value: Any, field: str, limit: int = MAX_BODY_TEXT) -> str:
    """Normalize bounded metadata and reject control characters and empties."""

    if not isinstance(value, str):
        raise ValidationError(f"{field} must be text")
    normalized = " ".join(value.strip().split())
    if not normalized:
        raise ValidationError(f"{field} is required")
    if len(normalized) > limit:
        raise ValidationError(f"{field} must be at most {limit} characters")
    if any(ord(character) < 32 for character in normalized):
        raise ValidationError(f"{field} contains a control character")
    if EMAIL_LIKE.search(normalized) or (
        not ID_PATTERN.fullmatch(normalized) and PHONE_LIKE.search(normalized)
    ):
        raise ValidationError(f"{field} must not contain direct contact details")
    return normalized


def optional_text(value: Any, field: str, limit: int = MAX_BODY_TEXT) -> str:
    """Validate optional bounded metadata without silently accepting objects."""

    if value is None or value == "":
        return ""
    return clean_text(value, field, limit)


def require_enum(value: Any, field: str, allowed: set[str]) -> str:
    """Validate a stable, lower-case domain choice."""

    if not isinstance(value, str) or value not in allowed:
        choices = ", ".join(sorted(allowed))
        raise ValidationError(f"{field} must be one of: {choices}")
    return value


def validate_name(value: Any, field: str = "name") -> str:
    """Validate names that may later appear in a report or user interface."""

    normalized = clean_text(value, field, 120)
    if not NAME_PATTERN.fullmatch(normalized):
        raise ValidationError(f"{field} contains unsupported characters")
    return normalized


def validate_id(value: Any, field: str = "id") -> str:
    """Accept UUID identifiers only, never caller-controlled SQL fragments."""

    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
        raise ValidationError(f"{field} must be a UUID")
    return value


def validate_subject_reference(value: Any) -> str:
    """Permit only synthetic references, never emails or natural identifiers."""

    if not isinstance(value, str) or not SUBJECT_PATTERN.fullmatch(value):
        raise ValidationError("subject_ref must use the synthetic subj-demo-xxxx format")
    return value


def validate_fields(value: Any) -> list[dict[str, str]]:
    """Validate a dataset schema without accepting values or sample records."""

    if not isinstance(value, list) or not value or len(value) > MAX_FIELDS:
        raise ValidationError(f"fields must contain between 1 and {MAX_FIELDS} entries")
    normalized: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, item in enumerate(value):
        field = require_object(item, f"fields[{index}]")
        name = field.get("name")
        if not isinstance(name, str) or not FIELD_PATTERN.fullmatch(name):
            raise ValidationError(f"fields[{index}].name is invalid")
        if name in seen:
            raise ValidationError(f"duplicate field name: {name}")
        seen.add(name)
        field_type = clean_text(field.get("type", "text"), "field type", 40)
        classification = require_enum(
            field.get("classification", "internal"),
            "classification",
            CLASSIFICATIONS,
        )
        normalized.append(
            {"name": name, "type": field_type, "classification": classification}
        )
    return normalized


def validate_classifications(value: Any, known_fields: set[str]) -> dict[str, str]:
    """Validate field classification changes against the registered schema."""

    if not isinstance(value, dict) or not value:
        raise ValidationError("classifications must be a non-empty object")
    changes: dict[str, str] = {}
    for field_name, label in value.items():
        if field_name not in known_fields:
            raise ValidationError(f"unknown field: {field_name}")
        changes[field_name] = require_enum(label, field_name, CLASSIFICATIONS)
    return changes


def validate_days(value: Any, field: str = "days", minimum: int = 1, maximum: int = 3650) -> int:
    """Bound retention settings to an explicit, reviewable interval."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field} must be an integer")
    if value < minimum or value > maximum:
        raise ValidationError(f"{field} must be between {minimum} and {maximum}")
    return value


def validate_string_list(value: Any, field: str, limit: int = 50) -> list[str]:
    """Validate small enumerations used by quality and access rules."""

    if not isinstance(value, list) or not value or len(value) > limit:
        raise ValidationError(f"{field} must be a list with 1 to {limit} entries")
    values = [clean_text(item, field, 100) for item in value]
    if len(set(values)) != len(values):
        raise ValidationError(f"{field} must not contain duplicates")
    return values
