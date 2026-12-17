"""Synthetic account authentication, short-lived sessions, and role checks."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from .models import (
    AuthenticationError,
    AuthorizationError,
    Principal,
    RateLimitError,
    ROLES,
    utc_now,
)
from .storage import Storage


PBKDF2_ITERATIONS = 160_000
SESSION_TTL_SECONDS = 45 * 60
AUTH_WINDOW_SECONDS = 60
MAX_FAILED_ATTEMPTS = 8
DEMO_PASSWORD = "demo-only-2026"


def password_hash(password: str, salt: bytes | None = None) -> str:
    """Create a salted PBKDF2 digest for local synthetic demonstration accounts."""

    selected_salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), selected_salt, PBKDF2_ITERATIONS
    )
    return f"pbkdf2-sha256${PBKDF2_ITERATIONS}${selected_salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    """Verify a stored PBKDF2 digest without returning the password itself."""

    try:
        scheme, iterations_text, salt_text, digest_text = encoded.split("$", 3)
        if scheme != "pbkdf2-sha256":
            return False
        iterations = int(iterations_text)
        if iterations < 100_000 or iterations > 1_000_000:
            return False
        salt = bytes.fromhex(salt_text)
        expected = bytes.fromhex(digest_text)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, iterations
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


@dataclass
class Session:
    """Process-local bearer session that stores only a digest of its token."""

    principal: Principal
    expires_at: float


class Authenticator:
    """Login service with bounded failed attempts and role capability checks."""

    def __init__(self, storage: Storage, ttl_seconds: int = SESSION_TTL_SECONDS):
        self.storage = storage
        self.ttl_seconds = max(60, min(ttl_seconds, 24 * 60 * 60))
        self._sessions: dict[str, Session] = {}
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.RLock()
        self._dummy_hash = password_hash("not-a-demo-account")

    @staticmethod
    def _key(token: str) -> str:
        """Hash bearer tokens before using them as in-memory map keys."""

        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def _prune_failures(self, username: str, now: float) -> deque[float]:
        """Discard attempts outside the rolling authentication time window."""

        attempts = self._failures[username]
        while attempts and attempts[0] < now - AUTH_WINDOW_SECONDS:
            attempts.popleft()
        return attempts

    def login(self, username: str, password: str) -> tuple[str, dict[str, str]]:
        """Authenticate one demo account, rate-limit failures, and issue a token."""

        normalized_user = username.strip().lower()[:80]
        if not normalized_user or len(password) > 128:
            raise AuthenticationError("invalid username or password")
        now = time.monotonic()
        with self._lock:
            attempts = self._prune_failures(normalized_user, now)
            if len(attempts) >= MAX_FAILED_ATTEMPTS:
                raise RateLimitError("too many sign-in attempts; wait one minute")
        row = self.storage.user_by_name(normalized_user)
        encoded = row["password_hash"] if row else self._dummy_hash
        valid = verify_password(password, encoded)
        if row is None or not valid:
            with self._lock:
                self._failures[normalized_user].append(now)
            raise AuthenticationError("invalid username or password")
        principal = Principal(
            user_id=row["id"],
            organization_id=row["organization_id"],
            username=row["username"],
            role=row["role"],
        )
        bearer = secrets.token_urlsafe(32)
        with self._lock:
            self._failures.pop(normalized_user, None)
            self._sessions[self._key(bearer)] = Session(
                principal, time.monotonic() + self.ttl_seconds
            )
        return bearer, {
            "username": principal.username,
            "organization_id": principal.organization_id,
            "role": principal.role,
            "expires_at": (datetime.now(UTC) + timedelta(seconds=self.ttl_seconds)).isoformat(timespec="seconds"),
        }

    def authenticate(self, token: str | None) -> Principal:
        """Resolve a bearer token and eagerly evict expired in-memory sessions."""

        if not token or len(token) > 512:
            raise AuthenticationError("sign-in is required")
        key = self._key(token)
        now = time.monotonic()
        with self._lock:
            session = self._sessions.get(key)
            if session is None:
                raise AuthenticationError("session is invalid or expired")
            if session.expires_at <= now:
                self._sessions.pop(key, None)
                raise AuthenticationError("session is invalid or expired")
            return session.principal

    def logout(self, token: str | None) -> None:
        """Invalidate a local session without logging or persisting its token."""

        if token and len(token) <= 512:
            with self._lock:
                self._sessions.pop(self._key(token), None)

    def require(self, principal: Principal, capability: str) -> None:
        """Enforce a capability matrix instead of trusting submitted role fields."""

        if principal.role not in ROLES or principal.role not in ROLE_CAPABILITIES.get(
            capability, set()
        ):
            raise AuthorizationError("role is not allowed to perform this operation")

    def active_sessions(self) -> int:
        """Return a count-only operational signal with no identities or tokens."""

        now = time.monotonic()
        with self._lock:
            expired = [key for key, session in self._sessions.items() if session.expires_at <= now]
            for key in expired:
                self._sessions.pop(key, None)
            return len(self._sessions)


ROLE_CAPABILITIES = {
    "read": {"admin", "steward", "privacy", "approver", "viewer"},
    "read.sensitive": {"admin", "privacy", "approver"},
    "inventory.write": {"admin", "steward"},
    "quality.write": {"admin", "steward"},
    "policy.write": {"admin", "steward"},
    "privacy.write": {"admin", "privacy"},
    "impact.write": {"admin", "privacy"},
    "exception.write": {"admin", "steward"},
    "approval.decide": {"admin", "approver"},
    "report.export": {"admin", "steward", "privacy", "approver", "viewer"},
    "retention.manage": {"admin"},
}


def seed_demo_users(storage: Storage) -> dict[str, str]:
    """Provision synthetic organizations and role-specific local demo accounts."""

    organizations = {
        "11111111-1111-4111-8111-111111111111": "Cedar Demo Cooperative",
        "22222222-2222-4222-8222-222222222222": "Birch Demo Analytics",
    }
    for organization_id, name in organizations.items():
        storage.ensure_organization(organization_id, name)
    password = __import__("os").environ.get("DGPP_DEMO_PASSWORD", DEMO_PASSWORD)
    if len(password) < 12:
        raise ValueError("DGPP_DEMO_PASSWORD must contain at least 12 characters")
    users = [
        ("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1", "cedar-admin", "admin", next(iter(organizations))),
        ("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa2", "cedar-steward", "steward", next(iter(organizations))),
        ("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa3", "cedar-privacy", "privacy", next(iter(organizations))),
        ("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa4", "cedar-approver", "approver", next(iter(organizations))),
        ("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa5", "cedar-viewer", "viewer", next(iter(organizations))),
        ("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb1", "birch-viewer", "viewer", list(organizations)[1]),
    ]
    account_names: dict[str, str] = {}
    for user_id, username, role, organization_id in users:
        if role not in ROLES:
            raise AssertionError("demo account role is outside the capability matrix")
        storage.add_user(
            user_id,
            organization_id,
            username,
            password_hash(password),
            role,
        )
        account_names[role + ("-other" if organization_id != next(iter(organizations)) else "")] = username
    return account_names
