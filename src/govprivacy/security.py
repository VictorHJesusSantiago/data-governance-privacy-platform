"""Redaction and chained event evidence helpers."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime


EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d ().-]{7,}\d)(?!\w)")
SUBJECT_PATTERN = re.compile(r"\b(?:synthetic|subject|person)[-_ ]?[A-Za-z0-9]{3,}\b", re.I)
SENSITIVE_KEYS = frozenset(
    {"email", "phone", "telephone", "address", "name", "full_name", "subject", "subject_id", "token", "authorization"}
)


def utc_now() -> str:
    """Return a timezone-aware timestamp in a stable sortable representation."""

    return datetime.now(UTC).isoformat(timespec="seconds")


def digest_subject(secret: bytes, value: str) -> str:
    """Use a keyed digest so a raw subject identifier is never stored."""

    return hmac.new(secret, value.strip().casefold().encode("utf-8"), hashlib.sha256).hexdigest()


def load_or_create_subject_secret(path: str) -> bytes:
    """Read a local secret or create a random file restricted to its owner."""

    secret_path = os.path.abspath(path)
    os.makedirs(os.path.dirname(secret_path), mode=0o700, exist_ok=True)
    try:
        with open(secret_path, "rb") as handle:
            secret = handle.read(64)
        if len(secret) >= 32:
            return secret
        raise ValueError("The local subject-hash key is invalid.")
    except FileNotFoundError:
        secret = secrets.token_bytes(32)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        descriptor = os.open(secret_path, flags, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(secret)
        return secret


def redact_text(value: str, *, limit: int = 240) -> str:
    """Remove common direct identifiers before storing free-form notes."""

    text = EMAIL_PATTERN.sub("[redacted-email]", value)
    text = PHONE_PATTERN.sub("[redacted-phone]", text)
    text = SUBJECT_PATTERN.sub("[redacted-subject]", text)
    return text[:limit]


def sanitize(value: object, *, depth: int = 0) -> object:
    """Copy event values while redacting risky fields and bounding payload size."""

    if depth > 5:
        return "[depth-limited]"
    if isinstance(value, Mapping):
        result: dict[str, object] = {}
        for key, item in list(value.items())[:40]:
            normalized = str(key).casefold()
            if normalized in SENSITIVE_KEYS or "token" in normalized:
                result[str(key)] = "[redacted]"
            else:
                result[str(key)] = sanitize(item, depth=depth + 1)
        return result
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [sanitize(item, depth=depth + 1) for item in list(value)[:40]]
    if isinstance(value, str):
        return redact_text(value, limit=500)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)[:120]


def canonical_json(value: object) -> str:
    """Serialize a deterministic, sanitized structure for evidence hashing."""

    return json.dumps(sanitize(value), sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def chain_digest(previous: str, payload: str) -> str:
    """Calculate an append-only chain link for a single organization."""

    return hashlib.sha256((previous + "\n" + payload).encode("utf-8")).hexdigest()
