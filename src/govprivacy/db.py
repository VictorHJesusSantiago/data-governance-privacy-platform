"""SQLite schema and organization-filtered persistence primitives."""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from govprivacy.security import canonical_json, chain_digest, sanitize, utc_now


SCHEMA_VERSION = 1


class Database:
    """Small per-operation SQLite repository with explicit tenant predicates."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._audit_lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Open a short-lived connection so request threads never share cursors."""

        connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        try:
            yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create the versioned schema and local-only indexes."""

        statements = [
            "CREATE TABLE IF NOT EXISTS organizations (id INTEGER PRIMARY KEY, slug TEXT NOT NULL UNIQUE, name TEXT NOT NULL, retention_days INTEGER NOT NULL CHECK(retention_days > 0), created_at TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS principals (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), display_name TEXT NOT NULL, role TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS sources (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), name TEXT NOT NULL, connector TEXT NOT NULL, simulated INTEGER NOT NULL CHECK(simulated = 1), owner TEXT NOT NULL, description TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(org_id, name))",
            "CREATE TABLE IF NOT EXISTS datasets (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), source_id INTEGER NOT NULL REFERENCES sources(id), name TEXT NOT NULL, owner TEXT NOT NULL, description TEXT NOT NULL, classification TEXT NOT NULL, retention_days INTEGER NOT NULL, version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, UNIQUE(org_id, name))",
            "CREATE TABLE IF NOT EXISTS fields (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, name TEXT NOT NULL, data_type TEXT NOT NULL, classification TEXT NOT NULL, contains_personal INTEGER NOT NULL, masking_rule TEXT NOT NULL, glossary_term TEXT NOT NULL DEFAULT '', UNIQUE(dataset_id, name))",
            "CREATE TABLE IF NOT EXISTS glossary_terms (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), name TEXT NOT NULL, definition TEXT NOT NULL, owner TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(org_id, name))",
            "CREATE TABLE IF NOT EXISTS dataset_terms (org_id INTEGER NOT NULL, dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, term_id INTEGER NOT NULL REFERENCES glossary_terms(id) ON DELETE CASCADE, PRIMARY KEY(dataset_id, term_id))",
            "CREATE TABLE IF NOT EXISTS lineage_edges (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), upstream_id INTEGER NOT NULL REFERENCES datasets(id), downstream_id INTEGER NOT NULL REFERENCES datasets(id), transformation TEXT NOT NULL, created_at TEXT NOT NULL, CHECK(upstream_id <> downstream_id), UNIQUE(upstream_id, downstream_id))",
            "CREATE TABLE IF NOT EXISTS contracts (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, version INTEGER NOT NULL, contract_json TEXT NOT NULL, status TEXT NOT NULL, created_by INTEGER NOT NULL REFERENCES principals(id), created_at TEXT NOT NULL, UNIQUE(dataset_id, version))",
            "CREATE TABLE IF NOT EXISTS quality_rules (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, name TEXT NOT NULL, kind TEXT NOT NULL, config_json TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, created_by INTEGER NOT NULL REFERENCES principals(id), created_at TEXT NOT NULL, UNIQUE(dataset_id, name))",
            "CREATE TABLE IF NOT EXISTS quality_runs (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, row_count INTEGER NOT NULL, passed INTEGER NOT NULL, failed INTEGER NOT NULL, created_at TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS quality_results (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), run_id INTEGER NOT NULL REFERENCES quality_runs(id) ON DELETE CASCADE, rule_id INTEGER NOT NULL REFERENCES quality_rules(id), passed INTEGER NOT NULL, failed INTEGER NOT NULL, ratio REAL NOT NULL, message TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS access_policies (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, role TEXT NOT NULL, action TEXT NOT NULL, decision TEXT NOT NULL, created_by INTEGER NOT NULL REFERENCES principals(id), created_at TEXT NOT NULL, UNIQUE(dataset_id, role, action))",
            "CREATE TABLE IF NOT EXISTS consent_records (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), subject_hash TEXT NOT NULL, purpose TEXT NOT NULL, status TEXT NOT NULL, captured_at TEXT NOT NULL, expires_at TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS privacy_requests (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), subject_hash TEXT NOT NULL, request_type TEXT NOT NULL, status TEXT NOT NULL, notes TEXT NOT NULL, created_by INTEGER NOT NULL REFERENCES principals(id), due_at TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, evidence_hash TEXT NOT NULL DEFAULT '')",
            "CREATE TABLE IF NOT EXISTS impact_assessments (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, title TEXT NOT NULL, risk_level TEXT NOT NULL, controls TEXT NOT NULL, status TEXT NOT NULL, created_by INTEGER NOT NULL REFERENCES principals(id), created_at TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS exceptions (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, category TEXT NOT NULL, justification TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL, created_by INTEGER NOT NULL REFERENCES principals(id), created_at TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS approvals (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), object_type TEXT NOT NULL, object_id INTEGER NOT NULL, action TEXT NOT NULL, decision TEXT NOT NULL, reviewer_id INTEGER NOT NULL REFERENCES principals(id), comment TEXT NOT NULL, created_at TEXT NOT NULL, evidence_hash TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS audit_events (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), actor_id INTEGER NOT NULL REFERENCES principals(id), action TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id TEXT NOT NULL, summary_json TEXT NOT NULL, previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(org_id, event_hash))",
            "CREATE TABLE IF NOT EXISTS audit_checkpoints (org_id INTEGER PRIMARY KEY REFERENCES organizations(id), anchor_hash TEXT NOT NULL, updated_at TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS exports (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(id), requested_by INTEGER NOT NULL REFERENCES principals(id), format TEXT NOT NULL, scope TEXT NOT NULL, row_count INTEGER NOT NULL, payload_json TEXT NOT NULL, payload_hash TEXT NOT NULL, created_at TEXT NOT NULL)",
            "CREATE INDEX IF NOT EXISTS idx_sources_org ON sources(org_id, id)",
            "CREATE INDEX IF NOT EXISTS idx_datasets_org ON datasets(org_id, id)",
            "CREATE INDEX IF NOT EXISTS idx_requests_org_status ON privacy_requests(org_id, status, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_audit_org_id ON audit_events(org_id, id)",
            "CREATE INDEX IF NOT EXISTS idx_quality_dataset ON quality_runs(org_id, dataset_id, id)",
        ]
        with self.connection() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("BEGIN IMMEDIATE")
            try:
                for statement in statements:
                    connection.execute(statement)
                connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                connection.execute("COMMIT")
            except sqlite3.DatabaseError:
                connection.execute("ROLLBACK")
                raise

    def execute(self, sql: str, parameters: tuple[Any, ...] = ()) -> int:
        """Run an internal parameterized write and return its row identifier."""

        with self.connection() as connection:
            cursor = connection.execute(sql, parameters)
            return int(cursor.lastrowid or cursor.rowcount)

    def one(self, sql: str, parameters: tuple[Any, ...] = ()) -> sqlite3.Row | None:
        """Fetch one row from a parameterized query."""

        with self.connection() as connection:
            return connection.execute(sql, parameters).fetchone()

    def many(self, sql: str, parameters: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        """Fetch a bounded result set from a parameterized query."""

        with self.connection() as connection:
            return list(connection.execute(sql, parameters).fetchall())

    def find_principal_by_digest(self, digest: str) -> sqlite3.Row | None:
        """Resolve a principal without ever accepting an organization from a caller."""

        return self.one(
            "SELECT p.id, p.org_id, o.slug AS org_slug, p.role, p.display_name, p.active, p.token_hash "
            "FROM principals p JOIN organizations o ON o.id = p.org_id WHERE p.token_hash = ?",
            (digest,),
        )

    def record_audit(
        self,
        *,
        org_id: int,
        actor_id: int,
        action: str,
        entity_type: str,
        entity_id: str,
        summary: object,
    ) -> dict[str, object]:
        """Append one hash-chained event under a write lock."""

        with self._audit_lock, self.connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                previous = connection.execute(
                    "SELECT event_hash FROM audit_events WHERE org_id = ? ORDER BY id DESC LIMIT 1",
                    (org_id,),
                ).fetchone()
                anchor = connection.execute("SELECT anchor_hash FROM audit_checkpoints WHERE org_id = ?", (org_id,)).fetchone()
                previous_hash = str(previous["event_hash"]) if previous else (str(anchor["anchor_hash"]) if anchor else "0" * 64)
                created_at = utc_now()
                safe_summary = canonical_json(sanitize(summary))
                payload = canonical_json(
                    {
                        "org_id": org_id,
                        "actor_id": actor_id,
                        "action": action,
                        "entity_type": entity_type,
                        "entity_id": entity_id,
                        "summary": json.loads(safe_summary),
                        "created_at": created_at,
                    }
                )
                event_hash = chain_digest(previous_hash, payload)
                cursor = connection.execute(
                    "INSERT INTO audit_events(org_id, actor_id, action, entity_type, entity_id, summary_json, previous_hash, event_hash, created_at) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (org_id, actor_id, action, entity_type, entity_id, safe_summary, previous_hash, event_hash, created_at),
                )
                connection.execute("COMMIT")
                return {"id": int(cursor.lastrowid), "event_hash": event_hash, "created_at": created_at}
            except sqlite3.DatabaseError:
                connection.execute("ROLLBACK")
                raise

    def verify_audit_chain(self, org_id: int) -> dict[str, object]:
        """Recalculate every event link and identify the first broken sequence."""

        rows = self.many("SELECT * FROM audit_events WHERE org_id = ? ORDER BY id", (org_id,))
        anchor = self.one("SELECT anchor_hash FROM audit_checkpoints WHERE org_id = ?", (org_id,))
        previous_hash = str(anchor["anchor_hash"]) if anchor else "0" * 64
        broken_at: int | None = None
        for row in rows:
            summary = json.loads(str(row["summary_json"]))
            payload = canonical_json(
                {
                    "org_id": int(row["org_id"]),
                    "actor_id": int(row["actor_id"]),
                    "action": str(row["action"]),
                    "entity_type": str(row["entity_type"]),
                    "entity_id": str(row["entity_id"]),
                    "summary": summary,
                    "created_at": str(row["created_at"]),
                }
            )
            expected = chain_digest(previous_hash, payload)
            if row["previous_hash"] != previous_hash or row["event_hash"] != expected:
                broken_at = int(row["id"])
                break
            previous_hash = expected
        return {"valid": broken_at is None, "events_checked": len(rows), "broken_event_id": broken_at}

    def purge_expired(self, org_id: int, retention_days: int) -> dict[str, int]:
        """Prune old closed operational records and aged audit evidence together."""

        with self.connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                cutoff = connection.execute(
                    "SELECT strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?)",
                    (f"-{retention_days} days",),
                ).fetchone()[0]
                removed: dict[str, int] = {}
                prior_event = connection.execute(
                    "SELECT event_hash FROM audit_events WHERE org_id = ? AND created_at < ? ORDER BY id DESC LIMIT 1",
                    (org_id, cutoff),
                ).fetchone()
                for table, condition in (
                    ("privacy_requests", "status IN ('fulfilled', 'rejected')"),
                    ("consent_records", "1 = 1"),
                    ("exports", "1 = 1"),
                    ("audit_events", "1 = 1"),
                ):
                    cursor = connection.execute(
                        f"DELETE FROM {table} WHERE org_id = ? AND created_at < ? AND {condition}"
                        if table != "consent_records"
                        else "DELETE FROM consent_records WHERE org_id = ? AND expires_at < ?",
                        (org_id, cutoff),
                    )
                    removed[table] = int(cursor.rowcount)
                if prior_event is not None:
                    connection.execute(
                        "INSERT INTO audit_checkpoints(org_id, anchor_hash, updated_at) VALUES(?, ?, ?) "
                        "ON CONFLICT(org_id) DO UPDATE SET anchor_hash = excluded.anchor_hash, updated_at = excluded.updated_at",
                        (org_id, str(prior_event["event_hash"]), utc_now()),
                    )
                connection.execute("COMMIT")
                return removed
            except sqlite3.DatabaseError:
                connection.execute("ROLLBACK")
                raise
