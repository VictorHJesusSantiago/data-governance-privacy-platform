"""Versioned domain controls for privacy and data governance operations."""

from __future__ import annotations

import importlib
import pkgutil
import re
from functools import lru_cache
from types import ModuleType
from typing import Any, Mapping

from .runtime import (
    CONTROL_CATALOG_VERSION,
    MAX_CONTROLS,
    MAX_PACKS,
    ControlCheck,
    aggregate_results,
    validate_pack,
)


PACK_MODULE_PATTERN = re.compile(r"^pack_[0-9]{4}$")
EXPECTED_CHECKS_PER_PACK = 13
EXPECTED_DOMAIN_CONTEXTS = 100
EXPECTED_CONTROL_FAMILIES = 10


@lru_cache(maxsize=1)
def discover_packs() -> tuple[ModuleType, ...]:
    """Load packs in stable order and validate their executable definitions."""

    discovered = sorted(
        (
            name
            for _, name, is_package in pkgutil.iter_modules(__path__)
            if not is_package and PACK_MODULE_PATTERN.fullmatch(name)
        ),
        key=str.casefold,
    )
    if len(discovered) != MAX_PACKS:
        raise RuntimeError(f"control catalog expected {MAX_PACKS} packs, found {len(discovered)}")
    modules = tuple(importlib.import_module(f".{name}", __name__) for name in discovered)
    for module in modules:
        validate_pack(module)
    return modules


def validate_catalog() -> dict[str, Any]:
    """Check catalog identity, control uniqueness, version, and family coverage."""

    packs = discover_packs()
    pack_ids = [module.PACK_ID for module in packs]
    check_ids = [check.check_id for module in packs for check in module.CONTROLS]
    domains = {module.DOMAIN_CONTEXT for module in packs}
    families = {module.CONTROL_FAMILY for module in packs}
    domain_family_pairs = {(module.DOMAIN_CONTEXT, module.CONTROL_FAMILY) for module in packs}
    expected_pack_ids = [f"DGC-{index:04d}" for index in range(1, MAX_PACKS + 1)]
    if len(pack_ids) != len(set(pack_ids)):
        raise RuntimeError("control catalog has duplicate pack identifiers")
    if len(check_ids) != len(set(check_ids)):
        raise RuntimeError("control catalog has duplicate check identifiers")
    if pack_ids != expected_pack_ids:
        raise RuntimeError("control pack sequence contains a missing or reordered identifier")
    if len(check_ids) > MAX_CONTROLS:
        raise RuntimeError("control catalog exceeds the configured check limit")
    if any(module.PACK_VERSION != 1 for module in packs):
        raise RuntimeError("control catalog contains an unsupported pack version")
    if len(domains) != EXPECTED_DOMAIN_CONTEXTS:
        raise RuntimeError("control catalog domain context coverage is incomplete")
    if len(families) != EXPECTED_CONTROL_FAMILIES:
        raise RuntimeError("control catalog family coverage is incomplete")
    if len(domain_family_pairs) != EXPECTED_DOMAIN_CONTEXTS * EXPECTED_CONTROL_FAMILIES:
        raise RuntimeError("some domain and control family combinations are missing")
    return {
        "catalog_version": CONTROL_CATALOG_VERSION,
        "pack_count": len(packs),
        "check_count": len(check_ids),
        "checks_per_pack": EXPECTED_CHECKS_PER_PACK,
        "domain_context_count": len(domains),
        "family_count": len(families),
        "domain_family_combination_count": len(domain_family_pairs),
        "pack_ids_unique": True,
        "check_ids_unique": True,
        "source_modules": [module.__name__.rsplit(".", 1)[-1] + ".py" for module in packs],
    }


def catalog_summary() -> dict[str, Any]:
    """Return safe inventory facts for health screens and operator reports."""

    result = validate_catalog()
    return {
        key: value
        for key, value in result.items()
        if key != "source_modules"
    }


def control_definitions() -> tuple[ControlCheck, ...]:
    """Expose immutable definitions for tests and local review tooling."""

    return tuple(check for module in discover_packs() for check in module.CONTROLS)


def find_control(check_id: str) -> ControlCheck | None:
    """Resolve one exact control identifier without reading tenant data."""

    if not isinstance(check_id, str) or not re.fullmatch(r"DGC-[0-9]{4}-[0-9]{2}", check_id):
        return None
    pack_number = int(check_id.split("-")[1])
    pack_name = f"pack_{pack_number:04d}"
    if pack_number < 1 or pack_number > MAX_PACKS:
        return None
    module = importlib.import_module(f".{pack_name}", __name__)
    return next((check for check in module.CONTROLS if check.check_id == check_id), None)


def evaluate_catalog(
    snapshot: Mapping[str, Any],
    organization_id: str,
    collection_counts: Mapping[str, Mapping[str, Any]],
    generated_at: str,
) -> dict[str, Any]:
    """Run all registered operational checks on one tenant-scoped snapshot."""

    if snapshot.get("organization_id") != organization_id:
        raise PermissionError("control snapshot organization does not match principal")
    modules = discover_packs()
    shared_cache: dict[tuple[object, ...], tuple[int, int, str]] = {}
    results: list[dict[str, Any]] = []
    for module in modules:
        outcomes = module.evaluate(snapshot, organization_id, cache=shared_cache)
        results.extend(outcomes)
        if len(results) > MAX_CONTROLS:
            raise RuntimeError("control evaluation exceeded the configured result limit")
    return aggregate_results(
        results,
        pack_count=len(modules),
        collection_counts=collection_counts,
        generated_at=generated_at,
    )


def reset_catalog_cache() -> None:
    """Clear module discovery state so catalog maintenance tests stay isolated."""

    discover_packs.cache_clear()


__all__ = [
    "CONTROL_CATALOG_VERSION",
    "ControlCheck",
    "catalog_summary",
    "control_definitions",
    "discover_packs",
    "evaluate_catalog",
    "find_control",
    "reset_catalog_cache",
    "validate_catalog",
]
