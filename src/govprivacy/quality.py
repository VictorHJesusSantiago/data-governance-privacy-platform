"""Deterministic, bounded quality rules for local connector fixtures."""

from __future__ import annotations

import json
import math
import re
from datetime import UTC, datetime
from typing import Any

from govprivacy.errors import ValidationError


def _is_missing(value: object) -> bool:
    """Treat null and whitespace-only strings as missing values."""

    return value is None or (isinstance(value, str) and not value.strip())


def _number(value: object) -> float | None:
    """Convert finite numeric values while rejecting booleans and infinities."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _timestamp(value: object) -> datetime | None:
    """Parse an ISO timestamp and normalize it to UTC."""

    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _values(rows: tuple[dict[str, Any], ...], field: str) -> list[object]:
    """Extract a single fixture field without returning values in result text."""

    return [row.get(field) for row in rows]


def evaluate(kind: str, config_json: str, rows: tuple[dict[str, Any], ...]) -> dict[str, object]:
    """Return aggregate results and a safe message for one configured rule."""

    try:
        config = json.loads(config_json)
    except json.JSONDecodeError as error:
        raise ValidationError("Stored quality rule configuration is invalid.") from error
    field = str(config.get("field", ""))
    values = _values(rows, field)
    failures = 0
    if kind == "not_null":
        failures = sum(_is_missing(value) for value in values)
        explanation = "Required values are present."
    elif kind == "unique":
        seen: set[object] = set()
        for value in values:
            if _is_missing(value):
                continue
            try:
                duplicate = value in seen
                seen.add(value)
            except TypeError:
                stable = json.dumps(value, sort_keys=True, ensure_ascii=True)
                duplicate = stable in seen
                seen.add(stable)
            failures += int(duplicate)
        explanation = "Non-empty values are unique."
    elif kind == "allowed_values":
        allowed = set(config["values"])
        failures = sum(_is_missing(value) or value not in allowed for value in values)
        explanation = "Values use an approved vocabulary."
    elif kind == "regex":
        pattern = re.compile(str(config["pattern"]))
        failures = sum(not _is_missing(value) and not pattern.fullmatch(str(value)) for value in values)
        explanation = "Values match the configured format."
    elif kind == "numeric_range":
        minimum, maximum = float(config["minimum"]), float(config["maximum"])
        failures = sum(
            not _is_missing(value)
            and (_number(value) is None or not minimum <= float(_number(value)) <= maximum)
            for value in values
        )
        explanation = "Values are within the configured numeric range."
    elif kind == "freshness_days":
        cutoff = datetime.now(UTC).timestamp() - int(config["days"]) * 86400
        failures = sum(
            _timestamp(value) is None or _timestamp(value).timestamp() < cutoff
            for value in values
            if not _is_missing(value)
        )
        explanation = "Timestamps are inside the configured freshness window."
    else:
        raise ValidationError("The stored quality rule kind is not supported.")
    passed = len(values) - failures
    ratio = 1.0 if not values else passed / len(values)
    return {
        "passed": passed,
        "failed": failures,
        "ratio": ratio,
        "message": explanation if failures == 0 else f"{failures} of {len(values)} synthetic rows failed this check.",
    }


def evaluate_dataset(
    rules: list[dict[str, Any]], rows: tuple[dict[str, Any], ...], fields: set[str]
) -> dict[str, object]:
    """Evaluate enabled rules while rejecting configuration drift safely."""

    results: list[dict[str, object]] = []
    total_failed = 0
    total_passed = 0
    for rule in rules:
        try:
            options = json.loads(str(rule["config_json"]))
        except json.JSONDecodeError as error:
            raise ValidationError("A stored quality rule configuration is invalid.") from error
        if options.get("field") not in fields:
            raise ValidationError("A quality rule refers to a field that no longer exists.")
        result = evaluate(str(rule["kind"]), str(rule["config_json"]), rows)
        total_passed += int(result["passed"])
        total_failed += int(result["failed"])
        results.append(
            {
                "rule_id": int(rule["id"]),
                "name": str(rule["name"]),
                "kind": str(rule["kind"]),
                **result,
            }
        )
    return {
        "row_count": len(rows),
        "passed": total_passed,
        "failed": total_failed,
        "results": results,
    }
