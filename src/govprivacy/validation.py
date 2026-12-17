"""Input contracts and bounded field validation for every public workflow."""

from __future__ import annotations

import json
import math
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from govprivacy.errors import ValidationError


SLUG_PATTERN = re.compile(r"^[a-z][a-z0-9_-]{1,62}$")
NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9 _./:-]{1,99}$")
CLASSIFICATIONS = frozenset({"public", "internal", "confidential", "restricted"})
DATA_TYPES = frozenset({"string", "integer", "number", "boolean", "date", "timestamp", "identifier"})
MASKING_RULES = frozenset({"none", "redact", "hash", "last_four", "generalize"})
REQUEST_TYPES = frozenset({"access", "deletion", "correction", "restriction", "portability"})
QUALITY_KINDS = frozenset({"not_null", "unique", "allowed_values", "regex", "numeric_range", "freshness_days"})
ROLES = frozenset({"admin", "steward", "privacy_officer", "analyst", "viewer"})


def require_object(value: object, label: str = "request") -> dict[str, Any]:
    """Require a bounded JSON object rather than a scalar or list."""

    if not isinstance(value, dict):
        raise ValidationError(f"{label} must be a JSON object.")
    if len(value) > 40:
        raise ValidationError(f"{label} has too many fields.")
    return value


def text(value: object, label: str, *, minimum: int = 1, maximum: int = 200, optional: bool = False) -> str:
    """Normalize a human-readable field while rejecting control characters."""

    if optional and (value is None or isinstance(value, str) and not value.strip()):
        return ""
    if not isinstance(value, str):
        raise ValidationError(f"{label} must be text.")
    result = " ".join(value.split()).strip()
    if not minimum <= len(result) <= maximum:
        raise ValidationError(f"{label} must contain {minimum} to {maximum} characters.")
    if any(ord(character) < 32 for character in result):
        raise ValidationError(f"{label} contains an unsupported control character.")
    return result


def name(value: object, label: str = "name") -> str:
    """Validate a compact name used by inventory and governance records."""

    result = text(value, label, maximum=100)
    if not NAME_PATTERN.fullmatch(result):
        raise ValidationError(f"{label} may contain letters, numbers, spaces, and basic punctuation.")
    return result


def slug(value: object, label: str = "identifier") -> str:
    """Validate a stable API-safe identifier."""

    result = text(value, label, maximum=63).casefold()
    if not SLUG_PATTERN.fullmatch(result):
        raise ValidationError(f"{label} must start with a letter and use letters, digits, '_' or '-'.")
    return result


def choice(value: object, label: str, allowed: frozenset[str]) -> str:
    """Return a member of a fixed domain vocabulary."""

    normalized = text(value, label, maximum=40).casefold()
    if normalized not in allowed:
        options = ", ".join(sorted(allowed))
        raise ValidationError(f"{label} must be one of: {options}.")
    return normalized


def integer(value: object, label: str, *, minimum: int, maximum: int) -> int:
    """Accept an actual integer, not a boolean or an imprecise float."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{label} must be an integer.")
    if not minimum <= value <= maximum:
        raise ValidationError(f"{label} must be between {minimum} and {maximum}.")
    return value


def object_id(value: object, label: str = "id") -> int:
    """Validate a positive SQLite identifier from a route or request body."""

    if isinstance(value, str) and value.isdecimal():
        value = int(value)
    return integer(value, label, minimum=1, maximum=2_147_483_647)


def boolean(value: object, label: str, *, default: bool | None = None) -> bool:
    """Require a JSON boolean, with an optional explicit default."""

    if value is None and default is not None:
        return default
    if not isinstance(value, bool):
        raise ValidationError(f"{label} must be true or false.")
    return value


def bounded_json(value: object, label: str, *, maximum_bytes: int = 8192) -> str:
    """Serialize a small JSON policy without accepting unbounded nested input."""

    try:
        encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError) as error:
        raise ValidationError(f"{label} must contain JSON-compatible values.") from error
    if len(encoded.encode("utf-8")) > maximum_bytes:
        raise ValidationError(f"{label} exceeds the {maximum_bytes}-byte limit.")
    if not isinstance(value, (dict, list)):
        raise ValidationError(f"{label} must be an object or array.")
    return encoded


def date_after_days(days: int) -> str:
    """Build an ISO deadline using UTC and a validated duration."""

    integer(days, "duration", minimum=1, maximum=3650)
    return (datetime.now(UTC) + timedelta(days=days)).isoformat(timespec="seconds")


def parse_iso_date(value: object, label: str) -> str:
    """Normalize a timezone-aware ISO timestamp supplied for retention controls."""

    raw = text(value, label, maximum=40)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValidationError(f"{label} must use an ISO 8601 date or timestamp.") from error
    if parsed.tzinfo is None:
        raise ValidationError(f"{label} must include a timezone.")
    return parsed.astimezone(UTC).isoformat(timespec="seconds")


def validate_quality_config(kind: str, config: object) -> dict[str, Any]:
    """Check rule-specific options and disallow executable expressions."""

    rule = choice(kind, "quality rule kind", QUALITY_KINDS)
    options = require_object(config, "rule config")
    if rule in {"not_null", "unique"}:
        return {"field": slug(options.get("field"), "field")}
    if rule == "allowed_values":
        values = options.get("values")
        if not isinstance(values, list) or not 1 <= len(values) <= 100:
            raise ValidationError("allowed_values requires a list of 1 to 100 values.")
        clean_values = [text(item, "allowed value", maximum=100) for item in values]
        return {"field": slug(options.get("field"), "field"), "values": clean_values}
    if rule == "regex":
        pattern = text(options.get("pattern"), "pattern", maximum=120)
        if any(symbol in pattern for symbol in "()|") or len(re.findall(r"[+*]", pattern)) > 1 or "(?" in pattern or "\\1" in pattern:
            raise ValidationError("The supported regular expression subset excludes groups and repeated unbounded quantifiers.")
        try:
            re.compile(pattern)
        except re.error as error:
            raise ValidationError("pattern is not a valid regular expression.") from error
        return {"field": slug(options.get("field"), "field"), "pattern": pattern}
    if rule == "numeric_range":
        low, high = options.get("minimum"), options.get("maximum")
        if isinstance(low, bool) or isinstance(high, bool) or not isinstance(low, (int, float)) or not isinstance(high, (int, float)):
            raise ValidationError("numeric_range requires numeric minimum and maximum values.")
        if not math.isfinite(float(low)) or not math.isfinite(float(high)):
            raise ValidationError("numeric_range bounds must be finite numbers.")
        if low > high:
            raise ValidationError("numeric_range minimum cannot exceed maximum.")
        return {"field": slug(options.get("field"), "field"), "minimum": low, "maximum": high}
    days = integer(options.get("days"), "days", minimum=1, maximum=3650)
    return {"field": slug(options.get("field"), "field"), "days": days}
