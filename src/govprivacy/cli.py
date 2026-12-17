"""Command-line startup for the local governance and privacy platform."""

from __future__ import annotations

import argparse
import logging
from http.server import ThreadingHTTPServer

from govprivacy.api import PlatformApplication, build_handler
from govprivacy.config import Settings
from govprivacy.errors import PlatformError


def parser() -> argparse.ArgumentParser:
    """Build the narrow local-service command interface."""

    result = argparse.ArgumentParser(description="Run the local data governance and privacy support platform.")
    result.add_argument("--check-config", action="store_true", help="validate settings and print safe effective values")
    result.add_argument("--quiet-access-log", action="store_true", help="keep metadata-only HTTP log records disabled")
    return result


def main(argv: list[str] | None = None) -> int:
    """Validate settings, initialize demo data, and serve on a loopback address."""

    arguments = parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING if arguments.quiet_access_log else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        settings = Settings.from_environment()
        if arguments.check_config:
            for key, value in settings.public_settings().items():
                print(f"{key}={value}")
            return 0
        application = PlatformApplication(settings)
        server = ThreadingHTTPServer((settings.host, settings.port), build_handler(application))
        server.daemon_threads = True
        server.request_queue_size = 32
        print(f"Data Governance & Privacy Platform running at http://{settings.host}:{settings.port}")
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
    except OSError:
        print("The local service could not bind its loopback port or open its state directory.")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
