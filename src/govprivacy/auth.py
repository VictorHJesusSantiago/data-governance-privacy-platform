"""Organization-scoped API authentication and capability checks."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass

from govprivacy.errors import AuthenticationError, AuthorizationError


@dataclass(frozen=True, slots=True)
class Principal:
    """Identity attached to every authorized operation."""

    id: int
    org_id: int
    org_slug: str
    role: str
    display_name: str
    active: bool


ROLE_CAPABILITIES: dict[str, frozenset[str]] = {
    "admin": frozenset({"*"}),
    "steward": frozenset(
        {
            "catalog.read",
            "catalog.write",
            "quality.run",
            "privacy.read",
            "privacy.submit",
            "privacy.review",
            "governance.write",
            "reports.read",
            "exports.create",
        }
    ),
    "privacy_officer": frozenset(
        {"catalog.read", "privacy.read", "privacy.review", "governance.write", "reports.read", "exports.create"}
    ),
    "analyst": frozenset({"catalog.read", "quality.run", "reports.read", "exports.create"}),
    "viewer": frozenset({"catalog.read", "privacy.read", "reports.read"}),
}


def credential_digest(token: str) -> str:
    """Hash API credentials before comparison or durable storage."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def authenticate(database: object, authorization: str | None) -> Principal:
    """Resolve a bearer token to its tenant-scoped principal."""

    if not isinstance(authorization, str) or len(authorization) > 263:
        raise AuthenticationError("Provide a valid Bearer token.")
    scheme, separator, token = authorization.partition(" ")
    if scheme.casefold() != "bearer" or not separator:
        raise AuthenticationError("Provide a valid Bearer token.")
    if not 16 <= len(token) <= 256 or not token.isascii():
        raise AuthenticationError("Provide a valid Bearer token.")
    if not token.isprintable() or " " in token or "," in token:
        raise AuthenticationError("Provide a valid Bearer token.")
    digest = credential_digest(token)
    row = database.find_principal_by_digest(digest)
    if row is None or not hmac.compare_digest(str(row["token_hash"]), digest):
        raise AuthenticationError("The supplied credential is not recognized.")
    if row["active"] != 1 or row["role"] not in ROLE_CAPABILITIES:
        raise AuthenticationError("The supplied credential is not recognized.")
    return Principal(
        id=int(row["id"]),
        org_id=int(row["org_id"]),
        org_slug=str(row["org_slug"]),
        role=str(row["role"]),
        display_name=str(row["display_name"]),
        active=True,
    )


def require(principal: Principal, capability: str) -> None:
    """Raise a safe error when a role cannot perform an operation."""

    if not principal.active or principal.org_id <= 0 or principal.id <= 0:
        raise AuthorizationError("A valid active principal is required.")
    if capability == "*" and principal.role == "admin":
        return
    if capability not in effective_permissions(principal.role):
        raise AuthorizationError("The current role cannot perform this operation.")


def effective_permissions(role: str) -> frozenset[str]:
    assigned = ROLE_CAPABILITIES.get(role, frozenset())
    if "*" not in assigned:
        return assigned
    if role != "admin":
        raise AuthorizationError("Invalid wildcard assignment.")
    return frozenset(
        permission
        for grants in ROLE_CAPABILITIES.values()
        for permission in grants
        if permission != "*"
    )


def access_review() -> dict[str, object]:
    """Summarize configured permissions without opening the identity database."""
    roles = sorted(ROLE_CAPABILITIES)
    permissions = {role: sorted(effective_permissions(role)) for role in roles}
    reviewers = []
    combined = []
    by_permission: dict[str, list[str]] = {}
    for role, grants in permissions.items():
        for grant in grants:
            by_permission.setdefault(grant, []).append(role)
        if "privacy.review" in grants:
            reviewers.append(role)
            if "privacy.submit" in grants:
                combined.append(role)
    return {
        "roles": permissions,
        "administrators": [role for role in roles if "*" in ROLE_CAPABILITIES[role]],
        "reviewers": reviewers,
        "submission_and_review": combined,
        "single_role_permissions": sorted(
            permission for permission, holders in by_permission.items() if len(holders) == 1
        ),
        "grants": by_permission,
        "scope": "Role grants only. Dataset policies and workflow constraints still apply.",
    }
