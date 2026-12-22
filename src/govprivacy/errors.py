"""Stable application errors used by the HTTP boundary."""

from __future__ import annotations

import re
from govprivacy.security import redact_note


class PlatformError(Exception):
    """Expected error with a safe message suitable for an API response."""

    status_code = 400
    code = "invalid_request"

    def __init__(self, message: str, *, details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(PlatformError):
    """The submitted object did not satisfy a domain constraint."""

    status_code = 422
    code = "validation_error"


class AuthenticationError(PlatformError):
    """The caller did not provide a recognized demonstration credential."""

    status_code = 401
    code = "authentication_required"


class AuthorizationError(PlatformError):
    """The authenticated principal lacks the requested capability."""

    status_code = 403
    code = "forbidden"


class NotFoundError(PlatformError):
    """The object is absent or belongs to another organization."""

    status_code = 404
    code = "not_found"


class ConflictError(PlatformError):
    """The request conflicts with the current workflow state."""

    status_code = 409
    code = "conflict"


class PayloadTooLargeError(PlatformError):
    """The body exceeds the deliberately small local API limit."""

    status_code = 413
    code = "payload_too_large"


def public_details(details: object) -> dict[str, object]:
    """Only expose structured hints that can help callers correct input."""
    if not isinstance(details, dict):
        return {}
    output = {}
    expected = details.get("expected_type")
    if isinstance(expected, str) and expected in {"object", "array", "string", "integer", "boolean"}:
        output["expected_type"] = expected
    index = details.get("index")
    if type(index) is int and 0 <= index < 10000:
        output["index"] = index
    for key in ("minimum", "maximum", "max_length", "limit", "retry_after"):
        number = details.get(key)
        if type(number) is int and 0 <= number <= 2**31 - 1:
            output[key] = number
    allowed_fields = {
        "name", "owner", "classification", "dataset_id",
        "source_id", "field", "purpose", "status", "decision",
        "retention_days", "rule_type", "request_type", "config",
    }
    field = details.get("field")
    if isinstance(field, str) and field in allowed_fields:
        output["field"] = field
    missing = details.get("missing")
    if isinstance(missing, list):
        fields = {
            entry for entry in missing[:32]
            if isinstance(entry, str) and entry in allowed_fields
        }
        if fields:
            output["missing"] = sorted(fields)
    return output


def public_message(error: PlatformError) -> str:
    if isinstance(error, AuthenticationError):
        return "Provide a valid Bearer token."
    if isinstance(error, AuthorizationError):
        return "Permission denied for this operation."
    if isinstance(error, NotFoundError):
        return "The requested record was not found."
    if isinstance(error, PayloadTooLargeError):
        return "The request body exceeds the configured size limit."
    if isinstance(error, ConflictError):
        return "The operation conflicts with the current record state."
    if not isinstance(error.message, str):
        return "Invalid request."
    if len(error.message) > 1000:
        return "Invalid request."
    message = redact_note(error.message, limit=320)
    if not message:
        return "Invalid request."
    if re.search(r"(?i)traceback|sqlite3?\.|[a-z]:[\\/]|/home/|/users/|/tmp/", message):
        return "Invalid request."
    return message


def error_recovery(error: PlatformError) -> str:
    """Give clients a stable action independent of translated message text."""
    if isinstance(error, AuthenticationError):
        return "authenticate"
    if isinstance(error, AuthorizationError):
        return "request_permission"
    if isinstance(error, ConflictError):
        return "refresh_record"
    if isinstance(error, NotFoundError):
        return "refresh_catalog"
    if isinstance(error, PayloadTooLargeError):
        return "reduce_payload"
    if isinstance(error, ValidationError):
        return "correct_input"
    return "review_request"


def safe_error_payload(error: PlatformError) -> dict[str, object]:
    """Build an error response without echoing caller data or tracebacks."""

    return {
        "error": {
            "code": error.code,
            "message": public_message(error),
            "details": public_details(error.details),
            "recovery": error_recovery(error),
        }
    }
