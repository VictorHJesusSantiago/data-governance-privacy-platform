"""Shared evaluator for the versioned operational governance control catalog."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable, Mapping


CONTROL_CATALOG_VERSION = "2026.1"
SUPPORTED_OPERATORS = frozenset(
    {
        "present",
        "one_of",
        "integer_range",
        "non_empty_list",
        "bounded_list",
        "bool_true",
        "unique",
        "classification",
        "prefix",
        "max_length",
        "synthetic_id",
        "optional_synthetic_id",
        "iso8601",
        "bounded_count",
    }
)
SEVERITIES = frozenset({"low", "medium", "high", "critical"})
MAX_PACKS = 1000
MAX_CONTROLS = 20000
MAX_FINDINGS = 50
UUID_PATTERN = re.compile(r"^[a-f0-9-]{36}$")
SYNTHETIC_SUBJECT_PATTERN = re.compile(r"^subj-demo-[a-z0-9]{3,24}$")
CLASSIFICATION_RANK = {"public": 0, "internal": 1, "confidential": 2, "personal": 3}


@dataclass(frozen=True, slots=True)
class ControlCheck:
    """One metadata-only, versioned check and its human review guidance."""

    check_id: str
    collection: str
    path: str
    operator: str
    expected: Any
    severity: str
    objective: str
    recommendation: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"DGC-[0-9]{4}-[0-9]{2}", self.check_id):
            raise ValueError("control identifier is outside the catalog format")
        if self.operator not in SUPPORTED_OPERATORS:
            raise ValueError("control operator is not supported")
        if self.severity not in SEVERITIES:
            raise ValueError("control severity is not supported")
        if not self.collection or not self.path or not self.objective:
            raise ValueError("control scope and objective are required")
        if len(self.objective) > 180 or len(self.recommendation) > 220:
            raise ValueError("control guidance exceeds its safe display limit")


def _path_values(value: Any, path: str) -> list[Any]:
    """Read a bounded field path, expanding only an explicit list wildcard."""

    current = [value]
    for segment in path.split("."):
        wildcard = segment.endswith("[]")
        key = segment[:-2] if wildcard else segment
        following: list[Any] = []
        for parent in current:
            if not isinstance(parent, Mapping) or key not in parent:
                continue
            child = parent[key]
            if wildcard and isinstance(child, list):
                following.extend(child[:128])
            elif not wildcard:
                following.append(child)
        current = following
        if not current:
            break
    return current


def _is_nonempty(value: Any) -> bool:
    """Treat whitespace and empty containers as missing without echoing values."""

    if value is None or value is False:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return bool(value)
    return True


def _matches(value: Any, operator: str, expected: Any) -> bool:
    """Apply one allowlisted predicate without coercing caller-controlled data."""

    if operator == "present":
        return _is_nonempty(value)
    if operator == "one_of":
        return value in expected
    if operator == "integer_range":
        if isinstance(value, bool) or not isinstance(value, int):
            return False
        minimum, maximum = expected
        return minimum <= value <= maximum
    if operator == "non_empty_list":
        return isinstance(value, list) and 0 < len(value) <= expected
    if operator == "bounded_list":
        return isinstance(value, list) and len(value) <= expected
    if operator == "bool_true":
        return value is True
    if operator == "unique":
        return True
    if operator == "classification":
        minimum_rank = CLASSIFICATION_RANK.get(expected)
        current_rank = CLASSIFICATION_RANK.get(value) if isinstance(value, str) else None
        return current_rank is not None and minimum_rank is not None and current_rank >= minimum_rank
    if operator == "prefix":
        return isinstance(value, str) and value.startswith(expected)
    if operator == "max_length":
        return isinstance(value, str) and 0 < len(value.strip()) <= expected
    if operator == "synthetic_id":
        return isinstance(value, str) and bool(
            UUID_PATTERN.fullmatch(value) or SYNTHETIC_SUBJECT_PATTERN.fullmatch(value)
        )
    if operator == "iso8601":
        if not isinstance(value, str) or len(value) > 40:
            return False
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return False
        return True
    if operator == "bounded_count":
        return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= expected
    return False


def _check_unique(values: list[Any]) -> tuple[int, int]:
    """Count duplicates with stable JSON-free scalar keys and bounded memory."""

    seen: set[tuple[str, str]] = set()
    duplicate_count = 0
    assessed_count = 0
    for value in values[:2000]:
        if not isinstance(value, (str, int, bool)):
            continue
        assessed_count += 1
        key = (type(value).__name__, str(value))
        if key in seen:
            duplicate_count += 1
        else:
            seen.add(key)
    return assessed_count, duplicate_count


def _evaluate_check(
    check: ControlCheck,
    rows: list[Mapping[str, Any]],
    cache: dict[tuple[object, ...], tuple[int, int, str]],
) -> dict[str, Any]:
    """Evaluate one check and return aggregate counts only."""

    signature = (
        check.collection,
        check.path,
        check.operator,
        repr(check.expected),
    )
    cached = cache.get(signature)
    if cached is None:
        observed: list[Any] = []
        for row in rows[:500]:
            observed.extend(_path_values(row, check.path))
        if check.operator == "unique":
            assessed, failed = _check_unique(observed)
            status = "not_applicable" if assessed == 0 else "pass" if failed == 0 else "attention"
        else:
            assessed = len(observed)
            failed = sum(not _matches(value, check.operator, check.expected) for value in observed)
            status = "not_applicable" if assessed == 0 else "pass" if failed == 0 else "attention"
        cached = (assessed, failed, status)
        cache[signature] = cached
    assessed, failed, status = cached
    return {
        "check_id": check.check_id,
        "collection": check.collection,
        "severity": check.severity,
        "status": status,
        "assessed_count": assessed,
        "failed_count": failed,
        "objective": check.objective,
        "recommendation": check.recommendation,
    }


def validate_pack(pack: Any) -> None:
    """Reject malformed, duplicate, or oversized versioned pack definitions."""

    checks = getattr(pack, "CONTROLS", None)
    pack_id = getattr(pack, "PACK_ID", None)
    if not isinstance(pack_id, str) or not re.fullmatch(r"DGC-[0-9]{4}", pack_id):
        raise ValueError("control pack identifier is invalid")
    if not isinstance(checks, tuple) or not 1 <= len(checks) <= 50:
        raise ValueError("control pack must declare between one and fifty checks")
    if any(not isinstance(check, ControlCheck) for check in checks):
        raise ValueError("control pack contains an unsupported check object")
    identifiers = [check.check_id for check in checks]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("control pack contains duplicate check identifiers")


def evaluate_pack(
    pack_id: str,
    pack_name: str,
    checks: tuple[ControlCheck, ...],
    snapshot: Mapping[str, Any],
    organization_id: str,
    *,
    cache: dict[tuple[object, ...], tuple[int, int, str]] | None = None,
) -> list[dict[str, Any]]:
    """Evaluate one pack only when the metadata snapshot tenant matches."""

    if snapshot.get("organization_id") != organization_id:
        raise PermissionError("control snapshot organization does not match principal")
    collections = snapshot.get("collections")
    if not isinstance(collections, Mapping):
        raise ValueError("control snapshot collections must be an object")
    working_cache = cache if cache is not None else {}
    results: list[dict[str, Any]] = []
    for check in checks:
        source_rows = collections.get(check.collection, [])
        if not isinstance(source_rows, list):
            raise ValueError("control snapshot collection must be a list")
        safe_rows = [row for row in source_rows[:500] if isinstance(row, Mapping)]
        outcome = _evaluate_check(check, safe_rows, working_cache)
        outcome["pack_id"] = pack_id
        outcome["pack_name"] = pack_name
        results.append(outcome)
    return results


def aggregate_results(
    results: Iterable[Mapping[str, Any]],
    *,
    pack_count: int,
    collection_counts: Mapping[str, Mapping[str, Any]],
    generated_at: str,
) -> dict[str, Any]:
    """Produce persistable, minimized run evidence with a bounded finding list."""

    items = list(results)
    if len(items) > MAX_CONTROLS:
        raise ValueError("control run exceeds its configured result limit")
    by_status = {name: 0 for name in ("pass", "attention", "not_applicable")}
    by_severity = {name: 0 for name in sorted(SEVERITIES)}
    findings: list[dict[str, Any]] = []
    for item in items:
        status = item.get("status")
        severity = item.get("severity")
        if status not in by_status or severity not in by_severity:
            raise ValueError("control result contains an unsupported classification")
        by_status[status] += 1
        if status == "attention":
            by_severity[severity] += 1
            if len(findings) < MAX_FINDINGS:
                findings.append(
                    {
                        key: item[key]
                        for key in (
                            "check_id",
                            "pack_id",
                            "collection",
                            "severity",
                            "assessed_count",
                            "failed_count",
                            "objective",
                            "recommendation",
                        )
                    }
                )
    return {
        "catalog_version": CONTROL_CATALOG_VERSION,
        "generated_at": generated_at,
        "pack_count": pack_count,
        "check_count": len(items),
        "passed_count": by_status["pass"],
        "attention_count": by_status["attention"],
        "not_applicable_count": by_status["not_applicable"],
        "attention_by_severity": by_severity,
        "findings": findings,
        "findings_truncated": by_status["attention"] > len(findings),
        "collection_coverage": dict(collection_counts),
        "legal_assessment": "Operational support only; human review is required.",
    }
