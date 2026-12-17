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

    if not authorization or not authorization.startswith("Bearer "):
        raise AuthenticationError("Provide a valid Bearer token.")
    token = authorization[7:].strip()
    if not 16 <= len(token) <= 256:
        raise AuthenticationError("Provide a valid Bearer token.")
    digest = credential_digest(token)
    row = database.find_principal_by_digest(digest)
    if row is None or not hmac.compare_digest(str(row["token_hash"]), digest):
        raise AuthenticationError("The supplied credential is not recognized.")
    if not bool(row["active"]):
        raise AuthenticationError("This principal is disabled.")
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

    capabilities = ROLE_CAPABILITIES.get(principal.role, frozenset())
    if "*" not in capabilities and capability not in capabilities:
        raise AuthorizationError(f"Role '{principal.role}' cannot perform '{capability}'.")
