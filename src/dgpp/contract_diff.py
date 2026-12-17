"""Compare captured data-contract schemas without reading source data."""

from __future__ import annotations

from collections import Counter
from typing import Any

from .models import ValidationError, validate_fields


CLASSIFICATION_ORDER = {
    "public": 0,
    "internal": 1,
    "confidential": 2,
    "personal": 3,
}


def _schema(contract: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Validate a captured schema and index its unique fields by name."""

    if not isinstance(contract, dict):
        raise ValidationError("contract must be an object")
    fields = validate_fields(contract.get("schema"))
    return {field["name"]: field for field in fields}


def _contract_metadata(contract: dict[str, Any]) -> dict[str, Any]:
    """Extract stable identifiers while rejecting invalid version metadata."""

    contract_id = contract.get("id")
    dataset_id = contract.get("dataset_id")
    version = contract.get("version")
    if not isinstance(contract_id, str) or not contract_id:
        raise ValidationError("contract id is missing")
    if not isinstance(dataset_id, str) or not dataset_id:
        raise ValidationError("contract dataset is missing")
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise ValidationError("contract version must be a positive integer")
    return {"id": contract_id, "dataset_id": dataset_id, "version": version}


def _field_change(
    name: str,
    change: str,
    before: dict[str, str] | None,
    after: dict[str, str] | None,
) -> dict[str, Any]:
    """Describe one schema change using metadata only and no source values."""

    return {
        "field": name,
        "kind": change,
        "before": before,
        "after": after,
    }


def _modified_field(
    name: str,
    before: dict[str, str],
    after: dict[str, str],
) -> list[dict[str, Any]]:
    """Separate type and classification changes so each can be reviewed."""

    changes: list[dict[str, Any]] = []
    if before["type"] != after["type"]:
        changes.append(
            _field_change(
                name,
                "type_changed",
                {"type": before["type"]},
                {"type": after["type"]},
            )
        )
    if before["classification"] != after["classification"]:
        old_label = before["classification"]
        new_label = after["classification"]
        direction = (
            "classification_increased"
            if CLASSIFICATION_ORDER[new_label] > CLASSIFICATION_ORDER[old_label]
            else "classification_decreased"
        )
        changes.append(
            _field_change(
                name,
                direction,
                {"classification": old_label},
                {"classification": new_label},
            )
        )
    return changes


def compare_contracts(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Compare two versions of one dataset in explicit chronological order.

    The compatibility indicator is a conservative engineering hint: removing
    a field or changing its type requires review. It makes no legal judgment.
    Classification changes are always shown separately for human review.
    """

    old_meta = _contract_metadata(before)
    new_meta = _contract_metadata(after)
    if old_meta["dataset_id"] != new_meta["dataset_id"]:
        raise ValidationError("contracts must belong to the same dataset")
    if old_meta["version"] >= new_meta["version"]:
        raise ValidationError("before version must precede after version")
    old_fields = _schema(before)
    new_fields = _schema(after)
    old_names = set(old_fields)
    new_names = set(new_fields)
    changes: list[dict[str, Any]] = []
    for name in sorted(old_names - new_names):
        changes.append(_field_change(name, "removed", old_fields[name], None))
    for name in sorted(new_names - old_names):
        changes.append(_field_change(name, "added", None, new_fields[name]))
    for name in sorted(old_names & new_names):
        changes.extend(_modified_field(name, old_fields[name], new_fields[name]))
    counts = Counter(change["kind"] for change in changes)
    breaking = counts["removed"] + counts["type_changed"]
    classification_changes = (
        counts["classification_increased"] + counts["classification_decreased"]
    )
    return {
        "dataset_id": old_meta["dataset_id"],
        "before": old_meta,
        "after": new_meta,
        "changes": changes,
        "summary": {
            "added": counts["added"],
            "removed": counts["removed"],
            "type_changed": counts["type_changed"],
            "classification_increased": counts["classification_increased"],
            "classification_decreased": counts["classification_decreased"],
            "total": len(changes),
            "compatibility": "review_required" if breaking else "no_breaking_change_detected",
            "classification_review": classification_changes > 0,
        },
    }
