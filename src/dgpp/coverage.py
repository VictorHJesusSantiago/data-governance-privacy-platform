"""Organization-scoped operational coverage of catalog controls."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Mapping, Sequence


CHECKS = (
    "owner_present",
    "fields_classified",
    "contract_present",
    "quality_rule_present",
    "quality_run_present",
    "access_policy_present",
    "sensitive_fields_masked",
)
COLLECTIONS = (
    "datasets",
    "contracts",
    "quality_rules",
    "quality_runs",
    "access_policies",
    "masking_policies",
)
SENSITIVE = frozenset({"confidential", "personal"})
VALID_CLASSIFICATIONS = frozenset({"public", "internal", "confidential", "personal"})


def _by_dataset(records: Sequence[Mapping[str, Any]]) -> dict[str, list[Mapping[str, Any]]]:
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for record in records:
        dataset_id = record.get("dataset_id")
        if isinstance(dataset_id, str) and dataset_id:
            grouped[dataset_id].append(record)
    return grouped


def _field_names(dataset: Mapping[str, Any]) -> set[str]:
    fields = dataset.get("fields")
    if not isinstance(fields, list):
        return set()
    return {
        field["name"]
        for field in fields
        if isinstance(field, dict) and isinstance(field.get("name"), str)
    }


def _fields_classified(dataset: Mapping[str, Any]) -> bool:
    fields = dataset.get("fields")
    if not isinstance(fields, list) or not fields:
        return False
    return all(
        isinstance(field, dict)
        and isinstance(field.get("name"), str)
        and bool(field["name"])
        and field.get("classification") in VALID_CLASSIFICATIONS
        for field in fields
    )


def _sensitive_fields(dataset: Mapping[str, Any]) -> set[str]:
    fields = dataset.get("fields")
    if not isinstance(fields, list):
        return set()
    return {
        field["name"]
        for field in fields
        if isinstance(field, dict)
        and isinstance(field.get("name"), str)
        and field.get("classification") in SENSITIVE
    }


def _active_rule_exists(dataset: Mapping[str, Any], rules: Sequence[Mapping[str, Any]]) -> bool:
    fields = _field_names(dataset)
    return any(rule.get("enabled") is True and rule.get("field") in fields for rule in rules)


def _masking_complete(dataset: Mapping[str, Any], policies: Sequence[Mapping[str, Any]]) -> bool:
    sensitive = _sensitive_fields(dataset)
    covered = {
        policy["field"]
        for policy in policies
        if isinstance(policy.get("field"), str)
        and policy.get("mode") in {"redact", "partial", "tokenize"}
    }
    return sensitive.issubset(covered)


def _checks_for_dataset(
    dataset: Mapping[str, Any],
    groups: Mapping[str, Mapping[str, Sequence[Mapping[str, Any]]]],
) -> dict[str, bool]:
    identifier = str(dataset["id"])
    contracts = groups["contracts"].get(identifier, ())
    rules = groups["quality_rules"].get(identifier, ())
    runs = groups["quality_runs"].get(identifier, ())
    access = groups["access_policies"].get(identifier, ())
    masking = groups["masking_policies"].get(identifier, ())
    return {
        "owner_present": bool(str(dataset.get("owner") or "").strip()),
        "fields_classified": _fields_classified(dataset),
        "contract_present": any(item.get("status") == "active" for item in contracts),
        "quality_rule_present": _active_rule_exists(dataset, rules),
        "quality_run_present": any(isinstance(item.get("rule_count"), int) and item["rule_count"] > 0 for item in runs),
        "access_policy_present": bool(access),
        "sensitive_fields_masked": _masking_complete(dataset, masking),
    }


def assess_coverage(
    records: Mapping[str, Sequence[Mapping[str, Any]]],
    totals: Mapping[str, int],
) -> dict[str, Any]:
    """Summarize bounded metadata without disclosing field or source values."""

    groups = {
        collection: _by_dataset(records.get(collection, ()))
        for collection in ("contracts", "quality_rules", "quality_runs", "access_policies", "masking_policies")
    }
    missing: Counter[str] = Counter()
    datasets: list[dict[str, Any]] = []
    for dataset in records.get("datasets", ()):
        if not isinstance(dataset.get("id"), str):
            continue
        checks = _checks_for_dataset(dataset, groups)
        failures = [key for key in CHECKS if not checks[key]]
        missing.update(failures)
        datasets.append({"dataset_id": dataset["id"], "checks": checks, "missing": failures})
    truncated = {
        name: {"total": totals.get(name, 0), "examined": len(records.get(name, ()))}
        for name in COLLECTIONS
        if totals.get(name, 0) > len(records.get(name, ()))
    }
    return {
        "dataset_count": len(datasets),
        "datasets_with_gaps": sum(bool(item["missing"]) for item in datasets),
        "missing_counts": {key: missing[key] for key in CHECKS},
        "datasets": datasets,
        "truncated_collections": truncated,
        "interpretation": "Operational metadata coverage only; human review is required.",
    }
