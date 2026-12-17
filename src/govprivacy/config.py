"""Validated runtime configuration for the local demonstration service."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from govprivacy.errors import ValidationError


@dataclass(frozen=True, slots=True)
class Settings:
    """Settings intentionally favor a loopback-only, local-first deployment."""

    database_path: Path
    host: str
    port: int
    default_retention_days: int
    max_body_bytes: int
    request_timeout_seconds: int
    demo_mode: bool

    @classmethod
    def from_environment(cls) -> "Settings":
        """Read environment overrides and reject unsafe numeric values."""

        state_dir = Path(os.environ.get("DGP_STATE_DIR", ".state")).expanduser()
        database_name = os.environ.get("DGP_DATABASE", "governance.sqlite3")
        database_path = Path(database_name).expanduser()
        if not database_path.is_absolute():
            database_path = state_dir / database_path
        host = os.environ.get("DGP_HOST", "127.0.0.1").strip()
        port = cls._integer("DGP_PORT", 8765, minimum=1024, maximum=65535)
        retention = cls._integer("DGP_RETENTION_DAYS", 365, minimum=1, maximum=36500)
        body_limit = cls._integer("DGP_MAX_BODY_BYTES", 1_048_576, minimum=1024, maximum=8_388_608)
        timeout = cls._integer("DGP_REQUEST_TIMEOUT_SECONDS", 10, minimum=1, maximum=120)
        demo_mode = os.environ.get("DGP_DEMO_MODE", "true").casefold() in {"1", "true", "yes"}
        if not host or host not in {"127.0.0.1", "localhost", "::1"}:
            raise ValidationError("DGP_HOST must use a loopback address for this local edition.")
        if database_path.suffix.casefold() not in {".sqlite3", ".sqlite", ".db"}:
            raise ValidationError("DGP_DATABASE must name a SQLite database file.")
        return cls(
            database_path=database_path,
            host=host,
            port=port,
            default_retention_days=retention,
            max_body_bytes=body_limit,
            request_timeout_seconds=timeout,
            demo_mode=demo_mode,
        )

    @staticmethod
    def _integer(name: str, default: int, *, minimum: int, maximum: int) -> int:
        raw = os.environ.get(name, str(default))
        try:
            value = int(raw)
        except ValueError as error:
            raise ValidationError(f"{name} must be an integer.") from error
        if not minimum <= value <= maximum:
            raise ValidationError(f"{name} must be between {minimum} and {maximum}.")
        return value

    def ensure_state_directory(self) -> None:
        """Create the database parent with owner-only permissions where possible."""

        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.database_path.parent.chmod(0o700)
        except OSError:
            # Windows ACLs provide the platform-native directory permission model.
            pass

    def public_settings(self) -> dict[str, object]:
        """Return settings that are safe to show in a health response."""

        return {
            "host": self.host,
            "port": self.port,
            "demo_mode": self.demo_mode,
            "default_retention_days": self.default_retention_days,
            "max_body_bytes": self.max_body_bytes,
            "storage": "local SQLite",
            "connectors": "local simulated fixtures",
        }
