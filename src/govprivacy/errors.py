"""Stable application errors used by the HTTP boundary."""

from __future__ import annotations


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


def safe_error_payload(error: PlatformError) -> dict[str, object]:
    """Build an error response without echoing caller data or tracebacks."""

    return {
        "error": {
            "code": error.code,
            "message": error.message,
            "details": error.details,
        }
    }
