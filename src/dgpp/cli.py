"""Command line entry point for the local demonstration service."""

from __future__ import annotations

import argparse
import json
import logging
import sys
import tempfile
from pathlib import Path

from . import (
    PRODUCT_NAME,
    SUPPORT_STATEMENT,
    describe_runtime,
    describe_security_posture,
    diagnose_runtime,
    feature_summary,
    role_capability_matrix,
)
from .api import create_server
from .service import GovernanceService


ALLOWED_BIND_HOSTS = {"127.0.0.1", "localhost"}


def build_parser() -> argparse.ArgumentParser:
    """Define safe local server and verification options."""

    parser = argparse.ArgumentParser(
        prog="dgpp",
        description="Run the synthetic local governance and privacy operations platform.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="loopback interface (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="HTTP port from 1 to 65535")
    parser.add_argument("--database", default=None, help="SQLite path (default: var/governance.db)")
    parser.add_argument("--check", action="store_true", help="verify runtime schema and synthetic bootstrap")
    parser.add_argument("--describe", action="store_true", help="print machine-readable runtime capabilities")
    return parser


def _check_runtime() -> int:
    """Initialize a disposable database, verify schema, and report safe counts."""

    with tempfile.TemporaryDirectory(prefix="dgpp-check-") as temporary:
        database = str(Path(temporary) / "check.db")
        service = GovernanceService(database)
        health = service.storage.organization_summary("11111111-1111-4111-8111-111111111111")
        required_tables = {"organizations", "users", "records", "audit_events"}
        with service.storage.transaction() as connection:
            actual_tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        missing = sorted(required_tables - actual_tables)
        if missing:
            print(json.dumps({"status": "failed", "missing_tables": missing}))
            return 1
        diagnostic = diagnose_runtime(database)
        if not diagnostic["healthy"]:
            print(json.dumps({"status": "failed", "diagnostics": diagnostic}, sort_keys=True))
            return 1
        print(
            json.dumps(
                {
                    "status": "ok",
                    "storage": "SQLite",
                    "demo_accounts": len(service.accounts),
                    "connectors": len(describe_runtime()["connectors"]),
                    "organization_record_counts": health,
                    "audit_chains_valid": diagnostic["audit_chains_valid"],
                    "audit_events_checked": diagnostic["audit_events_checked"],
                    "all_connectors_simulated": diagnostic["all_connectors_simulated"],
                },
                sort_keys=True,
            )
        )
    return 0


def _describe_runtime() -> int:
    """Print capabilities without opening the configured persistent database."""

    report = describe_runtime()
    report["roles"] = role_capability_matrix()
    report["features"] = feature_summary()
    report["security_posture"] = describe_security_posture()
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


def _serve(host: str, port: int, database: str | None) -> int:
    """Bind to loopback and close the server cleanly after Ctrl+C."""

    if host not in ALLOWED_BIND_HOSTS:
        print("Only loopback hosts are supported by the embedded HTTP server.", file=sys.stderr)
        return 2
    if not 1 <= port <= 65535:
        print("Port must be between 1 and 65535.", file=sys.stderr)
        return 2
    server = create_server(host, port, database)
    runtime_port = server.server_address[1]
    print(f"{PRODUCT_NAME} listening on http://{host}:{runtime_port}")
    print("All source connectors are simulated local fixtures; no remote source is contacted.")
    print(SUPPORT_STATEMENT)
    print("Open /api/demo-info for synthetic local demo accounts.")
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("Stopping the local service.")
    finally:
        server.shutdown()
        server.server_close()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Select diagnostics or serve mode without exposing request details."""

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    arguments = build_parser().parse_args(argv)
    if arguments.check and arguments.describe:
        print("--check and --describe are independent modes; choose one.", file=sys.stderr)
        return 2
    if arguments.check:
        return _check_runtime()
    if arguments.describe:
        return _describe_runtime()
    return _serve(arguments.host, arguments.port, arguments.database)


if __name__ == "__main__":
    raise SystemExit(main())
