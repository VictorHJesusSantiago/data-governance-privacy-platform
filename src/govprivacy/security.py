"""Redaction and chained event evidence helpers."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import stat
import tempfile
import unicodedata
from itertools import islice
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
        return _read_secret(secret_path)
    except FileNotFoundError:
        pass
    descriptor, staging = tempfile.mkstemp(dir=os.path.dirname(secret_path), prefix=".key-")
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(secrets.token_bytes(32))
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(staging, secret_path)
        except FileExistsError:
            # Another server published the tenant key while we were writing.
            pass
    finally:
        os.unlink(staging)
    return _read_secret(secret_path)


def _read_secret(path: str) -> bytes:
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("The subject key must be a regular file.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as handle:
        current = os.fstat(handle.fileno())
        if not os.path.samestat(info, current):
            raise ValueError("The subject key changed while opening.")
        secret = handle.read(65)
    if not 32 <= len(secret) <= 64:
        raise ValueError("The local subject-hash key is invalid.")
    return secret


def sensitive_key(key: str) -> bool:
    normalized = unicodedata.normalize("NFKC", key).casefold()
    compact = re.sub(r"[^a-z0-9]", "", normalized)
    if normalized in SENSITIVE_KEYS or "token" in compact:
        return True
    return compact.endswith((
        "password", "passphrase", "apikey", "secret", "cookie",
        "authorization", "email", "emailaddress", "phone", "phonenumber",
        "fullname", "subjectref", "subjectid", "postaladdress",
    ))


def redact_text(value: str, *, limit: int = 240) -> str:
    """Remove common direct identifiers before storing free-form notes."""

    text = EMAIL_PATTERN.sub("[redacted-email]", value)
    text = PHONE_PATTERN.sub("[redacted-phone]", text)
    text = SUBJECT_PATTERN.sub("[redacted-subject]", text)
    return text[:limit]


NOTE_PATTERNS = (
    (
        re.compile(r"(?i)\b(?:bearer|basic)\s+[^\s,;]+"),
        "[redacted-credential]",
    ),
    (
        re.compile(
            r"""(?ix)(?<!\w)["']?"""
            r"(?:api[_-]?key|access[_-]?token|refresh[_-]?token|password|senha|secret|authorization)"
            r"""["']?\s*[:=]\s*(?:"[^"]*"|'[^']*'|[^\s,;]+)"""
        ),
        "[redacted-credential]",
    ),
    (
        re.compile(r"(?i)\b(?:subj|synthetic|subject|person|titular)[-_][\w-]+"),
        "[redacted-subject]",
    ),
    (
        re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)"),
        "[redacted-document]",
    ),
    (
        re.compile(r"(?i)\bhttps?://[^\s<>]+"),
        "[redacted-link]",
    ),
)


def redact_note(value: str, *, limit: int = 240) -> str:
    """Protect new free text without changing the digest format of historical events."""

    import unicodedata

    if not isinstance(value, str):
        raise TypeError("A note must be text.")
    if type(limit) is not int or not 0 <= limit <= 1000:
        raise ValueError("Invalid note length limit.")
    text = unicodedata.normalize("NFKC", value)
    text = "".join(
        character
        for character in text
        if unicodedata.category(character) != "Cf"
    )
    text = " ".join(text.split())
    for pattern, replacement in NOTE_PATTERNS:
        text = pattern.sub(replacement, text)
    return redact_text(text, limit=limit)


def sanitize(value: object, *, depth: int = 0, legacy: bool = False) -> object:
    """Copy event values while redacting risky fields and bounding payload size."""

    if depth > 5:
        return "[depth-limited]"
    if isinstance(value, Mapping):
        result: dict[str, object] = {}
        for key, item in islice(value.items(), 40):
            if legacy:
                key = str(key)
                sensitive = key.casefold() in SENSITIVE_KEYS or "token" in key.casefold()
            else:
                if not isinstance(key, str) or len(key) > 128:
                    continue
                if "@" in key or any(ord(char) < 32 for char in key):
                    continue
                sensitive = sensitive_key(key)
            if sensitive:
                result[key] = "[redacted]"
            else:
                result[key] = sanitize(item, depth=depth + 1, legacy=legacy)
        return result
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [sanitize(item, depth=depth + 1, legacy=legacy) for item in islice(value, 40)]
    if isinstance(value, str):
        return redact_text(value, limit=500) if legacy else redact_note(value, limit=500)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return "[unsupported]"


def canonical_json(value: object) -> str:
    """Serialize a deterministic, sanitized structure for evidence hashing."""

    return json.dumps(sanitize(value, legacy=True), sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def chain_digest(previous: str, payload: str) -> str:
    """Calculate an append-only chain link for a single organization."""

    return hashlib.sha256((previous + "\n" + payload).encode("utf-8")).hexdigest()
