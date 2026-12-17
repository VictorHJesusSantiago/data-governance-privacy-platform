"""Tenant-scoped SQLite persistence with an append-only hash-chained audit log."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .models import new_id, utc_now


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS organizations (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    organization_id TEXT NOT NULL REFERENCES organizations(id),
    username TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    UNIQUE(organization_id, username)
);
CREATE TABLE IF NOT EXISTS records (
    organization_id TEXT NOT NULL REFERENCES organizations(id),
    collection TEXT NOT NULL,
    id TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY(organization_id, collection, id)
);
CREATE INDEX IF NOT EXISTS records_by_tenant_collection
    ON records(organization_id, collection, updated_at DESC);
CREATE TABLE IF NOT EXISTS audit_events (
    organization_id TEXT NOT NULL REFERENCES organizations(id),
    sequence INTEGER NOT NULL,
    id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    resource TEXT NOT NULL,
    metadata TEXT NOT NULL,
    happened_at TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    event_hash TEXT NOT NULL,
    PRIMARY KEY(organization_id, sequence),
    UNIQUE(organization_id, id)
);
CREATE INDEX IF NOT EXISTS audit_by_tenant_time
    ON audit_events(organization_id, happened_at DESC);
CREATE TRIGGER IF NOT EXISTS audit_events_no_update
BEFORE UPDATE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit events are append only');
END;
CREATE TRIGGER IF NOT EXISTS audit_events_no_delete
BEFORE DELETE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit events are append only');
END;
"""


GENESIS_HASH = "0" * 64


def encode_json(value: Any) -> str:
    """Canonical encoding makes stored metadata and evidence hashes stable."""

    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def decode_record(row: sqlite3.Row) -> dict[str, Any]:
    """Return the public shape of one tenant-scoped record row."""

    return {
        "id": row["id"],
        "collection": row["collection"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        **json.loads(row["payload"]),
    }


class Storage:
    """Small repository boundary; every record operation requires a tenant."""

    def __init__(self, path: str | Path | None = None):
        configured = os.environ.get("DGPP_DATABASE", "var/governance.db")
        selected = str(path if path is not None else configured)
        self.path = selected
        self._memory_database = selected == ":memory:"
        self._keeper: sqlite3.Connection | None = None
        if self._memory_database:
            self.path = f"file:dgpp-{new_id()}?mode=memory&cache=shared"
            self._keeper = sqlite3.connect(self.path, uri=True, timeout=8.0)
        else:
            self._prepare_path()
        self.initialize()

    def _prepare_path(self) -> None:
        """Create a private database directory and reject symlink destinations."""

        if self.path == ":memory:":
            return
        target = Path(self.path).expanduser().resolve(strict=False)
        if Path(self.path).expanduser().is_symlink():
            raise ValueError("database path must not be a symbolic link")
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            target.parent.chmod(0o700)
            if target.exists():
                target.chmod(0o600)
        except OSError:
            # Windows ACLs are inherited from the private user workspace.
            pass
        self.path = str(target)

    def _connect(self) -> sqlite3.Connection:
        """Open one bounded-wait connection; callers close it per operation."""

        connection = sqlite3.connect(
            self.path,
            timeout=8.0,
            isolation_level="DEFERRED",
            uri=self._memory_database,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 8000")
        if not self._memory_database:
            connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def initialize(self) -> None:
        """Create the small schema without reading or importing local business data."""

        connection = self._connect()
        try:
            connection.executescript(SCHEMA)
            connection.commit()
        finally:
            connection.close()

    def close(self) -> None:
        """Close the keeper connection used by shared in-memory databases."""

        if self._keeper is not None:
            self._keeper.close()
            self._keeper = None

    @contextmanager
    def transaction(self, immediate: bool = False) -> Iterator[sqlite3.Connection]:
        """Provide an explicit unit of work for atomic state and audit updates."""

        connection = self._connect()
        try:
            if immediate:
                connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def ensure_organization(self, organization_id: str, name: str) -> None:
        """Create a synthetic organization idempotently during local bootstrap."""

        with self.transaction() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO organizations(id,name,created_at) VALUES(?,?,?)",
                (organization_id, name, utc_now()),
            )

    def add_user(
        self,
        user_id: str,
        organization_id: str,
        username: str,
        password_hash: str,
        role: str,
    ) -> None:
        """Insert a synthetic demo account only when its tenant-scoped name is new."""

        with self.transaction() as connection:
            connection.execute(
                """INSERT OR IGNORE INTO users
                   (id,organization_id,username,password_hash,role,active,created_at)
                   VALUES(?,?,?,?,?,1,?)""",
                (user_id, organization_id, username, password_hash, role, utc_now()),
            )

    def user_by_name(self, username: str) -> sqlite3.Row | None:
        """Resolve usernames globally only to detect one unambiguous demo identity."""

        with self.transaction() as connection:
            rows = connection.execute(
                "SELECT * FROM users WHERE username=? AND active=1 ORDER BY organization_id",
                (username,),
            ).fetchall()
        if len(rows) != 1:
            return None
        return rows[0]

    def put_record(
        self,
        organization_id: str,
        collection: str,
        record_id: str,
        payload: dict[str, Any],
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Insert or replace a record only inside the supplied tenant boundary."""

        timestamp = utc_now()
        values = (
            organization_id,
            collection,
            record_id,
            encode_json(payload),
            timestamp,
            timestamp,
        )
        statement = """INSERT INTO records
            (organization_id,collection,id,payload,created_at,updated_at)
            VALUES(?,?,?,?,?,?)
            ON CONFLICT(organization_id,collection,id) DO UPDATE SET
            payload=excluded.payload,updated_at=excluded.updated_at"""
        if connection is not None:
            connection.execute(statement, values)
            return
        with self.transaction() as active:
            active.execute(statement, values)

    def get_record(
        self, organization_id: str, collection: str, record_id: str
    ) -> dict[str, Any] | None:
        """Fetch a record with all three primary-key components constrained."""

        with self.transaction() as connection:
            row = connection.execute(
                """SELECT id,collection,payload,created_at,updated_at FROM records
                   WHERE organization_id=? AND collection=? AND id=?""",
                (organization_id, collection, record_id),
            ).fetchone()
        return decode_record(row) if row else None

    def list_records(
        self, organization_id: str, collection: str, limit: int = 250
    ) -> list[dict[str, Any]]:
        """List only rows belonging to the authenticated organization."""

        bounded = max(1, min(int(limit), 500))
        with self.transaction() as connection:
            rows = connection.execute(
                """SELECT id,collection,payload,created_at,updated_at FROM records
                   WHERE organization_id=? AND collection=?
                   ORDER BY updated_at DESC,id LIMIT ?""",
                (organization_id, collection, bounded),
            ).fetchall()
        return [decode_record(row) for row in rows]

    def delete_record(
        self,
        organization_id: str,
        collection: str,
        record_id: str,
        connection: sqlite3.Connection | None = None,
    ) -> bool:
        """Delete a single matching tenant record and report whether it existed."""

        statement = "DELETE FROM records WHERE organization_id=? AND collection=? AND id=?"
        values = (organization_id, collection, record_id)
        if connection is not None:
            cursor = connection.execute(statement, values)
            return cursor.rowcount == 1
        with self.transaction() as active:
            cursor = active.execute(statement, values)
            return cursor.rowcount == 1

    def append_audit(
        self,
        organization_id: str,
        actor_id: str,
        action: str,
        resource: str,
        metadata: dict[str, Any],
        connection: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        """Append one immutable, tenant-local event whose hash includes its parent."""

        event_id = new_id()
        happened_at = utc_now()
        encoded_metadata = encode_json(metadata)
        if connection is None:
            with self.transaction(immediate=True) as active:
                return self.append_audit(
                    organization_id, actor_id, action, resource, metadata, active
                )
        last = connection.execute(
            "SELECT sequence,event_hash FROM audit_events WHERE organization_id=? "
            "ORDER BY sequence DESC LIMIT 1",
            (organization_id,),
        ).fetchone()
        sequence = int(last["sequence"] + 1) if last else 1
        previous_hash = last["event_hash"] if last else GENESIS_HASH
        signed = {
            "organization_id": organization_id,
            "sequence": sequence,
            "id": event_id,
            "actor_id": actor_id,
            "action": action,
            "resource": resource,
            "metadata": json.loads(encoded_metadata),
            "happened_at": happened_at,
            "previous_hash": previous_hash,
        }
        event_hash = hashlib.sha256(encode_json(signed).encode("utf-8")).hexdigest()
        connection.execute(
            """INSERT INTO audit_events
               (organization_id,sequence,id,actor_id,action,resource,metadata,
                happened_at,previous_hash,event_hash)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (
                organization_id,
                sequence,
                event_id,
                actor_id,
                action,
                resource,
                encoded_metadata,
                happened_at,
                previous_hash,
                event_hash,
            ),
        )
        return {**signed, "event_hash": event_hash}

    def audit_events(self, organization_id: str, limit: int = 500) -> list[dict[str, Any]]:
        """Return a bounded tenant-only audit export with decision evidence hashes."""

        bounded = max(1, min(int(limit), 2000))
        with self.transaction() as connection:
            rows = connection.execute(
                """SELECT sequence,id,actor_id,action,resource,metadata,happened_at,
                   previous_hash,event_hash FROM audit_events WHERE organization_id=?
                   ORDER BY sequence DESC LIMIT ?""",
                (organization_id, bounded),
            ).fetchall()
        return [
            {
                **dict(row),
                "metadata": json.loads(row["metadata"]),
            }
            for row in reversed(rows)
        ]

    def verify_audit(self, organization_id: str) -> tuple[bool, int]:
        """Recompute the full chain and report the first broken sequence."""

        expected_previous = GENESIS_HASH
        verified = 0
        with self.transaction() as connection:
            cursor = connection.execute(
                """SELECT sequence,id,actor_id,action,resource,metadata,happened_at,
                   previous_hash,event_hash FROM audit_events WHERE organization_id=?
                   ORDER BY sequence ASC""",
                (organization_id,),
            )
            for row in cursor:
                signed = {
                    "organization_id": organization_id,
                    "sequence": row["sequence"],
                    "id": row["id"],
                    "actor_id": row["actor_id"],
                    "action": row["action"],
                    "resource": row["resource"],
                    "metadata": json.loads(row["metadata"]),
                    "happened_at": row["happened_at"],
                    "previous_hash": row["previous_hash"],
                }
                actual = hashlib.sha256(encode_json(signed).encode("utf-8")).hexdigest()
                if row["previous_hash"] != expected_previous or row["event_hash"] != actual:
                    return False, int(row["sequence"])
                expected_previous = actual
                verified += 1
        return True, verified

    def organization_summary(self, organization_id: str) -> dict[str, int]:
        """Summarize counts without retrieving payloads or subject references."""

        with self.transaction() as connection:
            rows = connection.execute(
                """SELECT collection,COUNT(*) AS amount FROM records
                   WHERE organization_id=? GROUP BY collection""",
                (organization_id,),
            ).fetchall()
            audit_count = connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE organization_id=?",
                (organization_id,),
            ).fetchone()[0]
        result = {row["collection"]: int(row["amount"]) for row in rows}
        result["audit_events"] = int(audit_count)
        return result
