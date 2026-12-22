"""Command-line startup for the local governance and privacy platform."""

from __future__ import annotations

import argparse
import logging
import json
import socket
import sqlite3
from govprivacy.auth import access_review
from http.server import ThreadingHTTPServer

from govprivacy.api import PlatformApplication, build_handler
from govprivacy.config import Settings
from govprivacy.errors import PlatformError


def parser() -> argparse.ArgumentParser:
    """Build the narrow local-service command interface."""

    result = argparse.ArgumentParser(description="Run the local data governance and privacy support platform.")
    modes = result.add_mutually_exclusive_group()
    modes.add_argument("--check-config", action="store_true", help="validate settings and print safe effective values")
    modes.add_argument("--review-access", action="store_true", help="report role grants and overlapping responsibilities")
    modes.add_argument("--check-storage", action="store_true", help="inspect existing SQLite state without seeding it")
    result.add_argument("--quiet-access-log", action="store_true", help="keep metadata-only HTTP log records disabled")
    return result


class LocalServer(ThreadingHTTPServer):
    request_queue_size = 32
    daemon_threads = True

    def __init__(self, application: PlatformApplication):
        settings = application.settings
        self.timeout_seconds = settings.request_timeout_seconds
        if settings.host == "::1":
            self.address_family = socket.AF_INET6
        super().__init__((settings.host, settings.port), build_handler(application))

    def get_request(self):
        client, address = super().get_request()
        try:
            client.settimeout(self.timeout_seconds)
        except OSError:
            client.close()
            raise
        return client, address

    def handle_error(self, request, client_address):
        logging.error("Local HTTP request failed")


def inspect_storage(settings: Settings) -> int:
    report = settings.validate_storage()
    if report["first_start"]:
        print(json.dumps({**report, "status": "uninitialized"}))
        return 1
    uri = settings.database_path.resolve().as_uri() + "?mode=ro"
    database = sqlite3.connect(uri, uri=True, timeout=2)
    try:
        database.execute("PRAGMA query_only=ON")
        database.execute("BEGIN")
        report["quick_check"] = database.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok"
        report["foreign_keys"] = database.execute("PRAGMA foreign_key_check").fetchone() is None
        tables = {
            row[0] for row in database.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        required = {"audit_events", "audit_checkpoints", "datasets"}
        report["missing_tables"] = sorted(required - tables)
        if not report["missing_tables"]:
            counts = database.execute(
                "SELECT COUNT(*), COUNT(DISTINCT org_id) FROM audit_events"
            ).fetchone()
            report["events"] = counts[0]
            report["organizations_with_events"] = counts[1]
        healthy = (
            report["quick_check"]
            and report["foreign_keys"]
            and not report["missing_tables"]
        )
        report["status"] = "ok" if healthy else "failed"
        print(json.dumps(report, sort_keys=True))
        return 0 if healthy else 1
    finally:
        database.close()


def main(argv: list[str] | None = None) -> int:
    """Validate settings, initialize demo data, and serve on a loopback address."""

    arguments = parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING if arguments.quiet_access_log else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        if arguments.review_access:
            print(json.dumps(access_review(), indent=2, sort_keys=True))
            return 0
        settings = Settings.from_environment()
        if arguments.check_storage:
            return inspect_storage(settings)
        if arguments.check_config:
            for key, value in {**settings.public_settings(), **settings.validate_storage()}.items():
                print(f"{key}={value}")
            return 0
        application = PlatformApplication(settings)
        server = LocalServer(application)
        print(f"Data Governance & Privacy Platform running at {settings.local_url}")
        print("Demo credentials are selectable in the interface. Use synthetic identifiers only.")
        try:
            server.serve_forever(poll_interval=0.5)
        except KeyboardInterrupt:
            print("Stopping local service.")
        finally:
            server.server_close()
        return 0
    except PlatformError as error:
        print(f"Configuration error: {error.message}")
        return 2
    except sqlite3.DatabaseError:
        print("SQLite could not validate local state.")
        return 1
    except ValueError:
        print("Invalid local state or key material.")
        return 2
    except OSError:
        print("The local service could not bind its loopback port or open its state directory.")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
