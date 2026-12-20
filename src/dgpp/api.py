"""Bounded loopback HTTP API and static browser interface."""

from __future__ import annotations

import json
import logging
import mimetypes
import os
import re
import socket
import sysconfig
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .models import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)
from .security import DEMO_PASSWORD
from .service import GovernanceService


SOURCE_WEB_ROOT = Path(__file__).with_name("web")
INSTALLED_WEB_ROOT = (
    Path(sysconfig.get_path("data"))
    / "share"
    / "data-governance-privacy-platform"
    / "dgpp-web"
)
WEB_ROOT = SOURCE_WEB_ROOT if (SOURCE_WEB_ROOT / "index.html").is_file() else INSTALLED_WEB_ROOT
MAX_BODY_BYTES = 128 * 1024
MAX_WORKERS = 12
LOGGER = logging.getLogger("dgpp.http")
RECORD_ID = r"[a-f0-9-]{36}"
SENSITIVE_COLLECTIONS = {"privacy_requests", "approvals", "consents", "impact_assessments"}
STATIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/styles.css": "styles.css",
}


def allowed_hosts() -> set[str]:
    """Return a small hostname allowlist, defaulting to local browsers only."""

    configured = os.environ.get("DGPP_ALLOWED_HOSTS", "127.0.0.1,localhost,::1")
    return {host.strip().lower().strip("[]") for host in configured.split(",") if host.strip()}


class BoundedHTTPServer(ThreadingHTTPServer):
    """Cap request threads and client wait time for the standard-library server."""

    daemon_threads = True
    request_queue_size = 64

    def __init__(self, address, handler, service: GovernanceService, max_workers: int = MAX_WORKERS):
        self.service = service
        self._slots = threading.BoundedSemaphore(max(1, min(max_workers, 64)))
        super().__init__(address, handler)

    def get_request(self):
        request, address = super().get_request()
        request.settimeout(10.0)
        return request, address

    def process_request(self, request, client_address):
        if not self._slots.acquire(blocking=False):
            try:
                request.sendall(
                    b"HTTP/1.1 503 Service Unavailable\r\n"
                    b"Connection: close\r\nContent-Length: 0\r\n\r\n"
                )
            except OSError:
                pass
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()


class GovernanceHandler(BaseHTTPRequestHandler):
    """Handle fixed routes only and avoid logging request bodies or query values."""

    server_version = "DGPP-local/1.0"
    sys_version = ""

    @property
    def platform(self) -> GovernanceService:
        return self.server.service  # type: ignore[attr-defined]

    def log_message(self, format_string: str, *args) -> None:
        """Suppress default logs because they include raw paths and client details."""

        return

    def _route_label(self, path: str) -> str:
        """Map dynamic routes to a fixed label before emitting sanitized logs."""

        fixed = {
            "/api/login": "login",
            "/api/logout": "logout",
            "/api/demo-info": "demo-info",
            "/api/health": "health",
            "/api/dashboard": "dashboard",
            "/api/collections": "collections",
            "/api/connectors": "connectors",
            "/api/reports/export": "report-export",
            "/api/reports/catalog-coverage": "catalog-coverage",
            "/api/reports/control-assurance": "control-assurance",
            "/api/audit/export": "audit-export",
            "/api/sources": "sources",
            "/api/datasets": "datasets",
            "/api/glossary": "glossary",
            "/api/contracts": "contracts",
            "/api/contracts/compare": "contract-compare",
            "/api/quality/rules": "quality-rules",
            "/api/quality/run": "quality-run",
            "/api/lineage": "lineage",
            "/api/lineage/impact": "lineage-impact",
            "/api/access-policies": "access-policies",
            "/api/retention-policies": "retention-policies",
            "/api/masking-policies": "masking-policies",
            "/api/consents": "consents",
            "/api/privacy-requests": "privacy-requests",
            "/api/impact-assessments": "impact-assessments",
            "/api/exceptions": "exceptions",
            "/api/access/evaluate": "access-evaluate",
        }
        if path in fixed:
            return fixed[path]
        patterns = (
            (r"/api/datasets/" + RECORD_ID + r"/classify", "dataset-classify"),
            (r"/api/datasets/" + RECORD_ID + r"/lineage-impact", "lineage-impact"),
            (r"/api/datasets/" + RECORD_ID + r"/masking-preview", "masking-preview"),
            (r"/api/privacy-requests/" + RECORD_ID + r"/decide", "privacy-decision"),
            (r"/api/exceptions/" + RECORD_ID + r"/decide", "exception-decision"),
            (r"/api/consents/" + RECORD_ID + r"/status", "consent-status"),
            (r"/api/retention/" + RECORD_ID + r"/prune", "retention-prune"),
        )
        return next((label for pattern, label in patterns if re.fullmatch(pattern, path)), "unmatched")

    def _write_json(self, status: int, payload: object) -> None:
        """Encode a JSON response with no-store and browser hardening headers."""

        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'")
        self.end_headers()
        self.wfile.write(body)

    def _write_static(self, filename: str) -> None:
        """Read one allowlisted bundled file and set a conservative content type."""

        path = WEB_ROOT / filename
        try:
            body = path.read_bytes()
        except OSError:
            self._write_json(404, {"error": "interface asset not found"})
            return
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in {"application/javascript"}:
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        """Read bounded JSON objects and reject chunked or non-JSON request bodies."""

        if self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            raise ValidationError("Transfer-Encoding is not supported")
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            return {}
        try:
            length = int(raw_length, 10)
        except ValueError as error:
            self.close_connection = True
            raise ValidationError("invalid Content-Length") from error
        if length < 0:
            self.close_connection = True
            raise ValidationError("invalid Content-Length")
        if length > MAX_BODY_BYTES:
            self.close_connection = True
            raise OverflowError("request body exceeds the configured limit")
        if self.headers.get_content_type() != "application/json":
            raise ValidationError("Content-Type must be application/json")
        raw = self.rfile.read(length)
        if len(raw) != length:
            self.close_connection = True
            raise ValidationError("request body is incomplete")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValidationError("request body is not valid UTF-8 JSON") from error
        if not isinstance(payload, dict):
            raise ValidationError("request body must be a JSON object")
        return payload

    def _principal(self):
        """Authenticate a bearer token and keep caller organization from claims only."""

        header = self.headers.get("Authorization", "")
        scheme, separator, token = header.partition(" ")
        if not separator or scheme.lower() != "bearer":
            return self.platform.principal(None), None
        return self.platform.principal(token.strip()), token.strip()

    def _host_is_allowed(self) -> bool:
        """Prevent a browser-hosted UI from accepting arbitrary Host values."""

        host_header = self.headers.get("Host", "")
        parsed = urlsplit("//" + host_header)
        hostname = (parsed.hostname or "").lower().strip("[]")
        return bool(hostname and hostname in allowed_hosts())

    def _dispatch(self, method: str) -> None:
        """Dispatch one request through allowlisted paths and domain workflows."""

        path = urlsplit(self.path).path
        route = self._route_label(path)
        status = 500
        if not self._host_is_allowed():
            status = 403
            self._write_json(status, {"error": "Host is not allowed"})
            LOGGER.warning("request denied method=%s route=%s status=%d", method, route, status)
            return
        try:
            result, status = self._route(method, path)
            if status == 204:
                self.send_response(status)
                self.send_header("Content-Length", "0")
                self.end_headers()
            elif isinstance(result, tuple) and result[0] == "static":
                self._write_static(result[1])
                status = 200
            else:
                self._write_json(status, result)
        except AuthenticationError:
            status = 401
            self._write_json(status, {"error": "authentication required"})
        except AuthorizationError:
            status = 403
            self._write_json(status, {"error": "operation is not allowed for this role"})
        except RateLimitError as error:
            status = 429
            self._write_json(status, {"error": str(error)})
        except ValidationError as error:
            status = 400
            self._write_json(status, {"error": str(error)})
        except NotFoundError as error:
            status = 404
            self._write_json(status, {"error": str(error)})
        except ConflictError as error:
            status = 409
            self._write_json(status, {"error": str(error)})
        except OverflowError as error:
            status = 413
            self._write_json(status, {"error": str(error)})
        except (BrokenPipeError, ConnectionResetError):
            status = 499
        except Exception as error:
            status = 500
            LOGGER.error("request failed method=%s route=%s error_type=%s", method, route, type(error).__name__)
            try:
                self._write_json(status, {"error": "internal service error"})
            except (BrokenPipeError, ConnectionResetError):
                pass
        else:
            LOGGER.info("request completed method=%s route=%s status=%d", method, route, status)

    def _route(self, method: str, path: str):
        """Match literal route templates; dynamic values are validated as UUIDs."""

        if method == "GET" and path in STATIC_FILES:
            return ("static", STATIC_FILES[path]), 200
        if method == "GET" and path == "/api/health":
            return {"status": "ok", "service": "data-governance-privacy-platform"}, 200
        if method == "GET" and path == "/api/demo-info":
            configured = os.environ.get("DGPP_DEMO_PASSWORD", DEMO_PASSWORD)
            return {
                "accounts": self.platform.accounts,
                "password": configured,
                "synthetic_only": True,
                "connector_count": 2,
            }, 200
        if method == "POST" and path == "/api/login":
            body = self._body()
            token, identity = self.platform.auth.login(
                str(body.get("username", "")), str(body.get("password", ""))
            )
            return {"token": token, "identity": identity}, 200

        principal, bearer = self._principal()
        if method == "GET" and path == "/api/dashboard":
            return self.platform.dashboard(principal), 200
        if method == "GET" and path == "/api/collections":
            return self.platform.collections(principal), 200
        if method == "GET" and path == "/api/connectors":
            from .connectors import public_connectors

            return {"connectors": public_connectors()}, 200
        impact = re.fullmatch(r"/api/datasets/(" + RECORD_ID + r")/lineage-impact", path)
        if method == "GET" and impact:
            return self.platform.lineage_dependency_summary(principal, impact.group(1)), 200
        if method == "GET" and path == "/api/reports/export":
            return self.platform.export_report(principal), 200
        if method == "GET" and path == "/api/reports/catalog-coverage":
            return self.platform.catalog_coverage(principal), 200
        if method == "GET" and path == "/api/audit/export":
            return self.platform.export_audit(principal), 200
        if method == "POST" and path == "/api/logout":
            self.platform.auth.logout(bearer)
            return {"ok": True}, 200

        if method != "POST":
            raise NotFoundError("route not found")
        body = self._body()
        fixed_posts = {
            "/api/sources": lambda: self.platform.create_source(principal, body),
            "/api/datasets": lambda: self.platform.create_dataset(principal, body),
            "/api/glossary": lambda: self.platform.create_glossary_term(principal, body),
            "/api/contracts": lambda: self.platform.create_contract(principal, body),
            "/api/contracts/compare": lambda: self.platform.compare_contract_versions(principal, body),
            "/api/reports/control-assurance": lambda: self.platform.control_assurance(principal),
            "/api/quality/rules": lambda: self.platform.create_quality_rule(principal, body),
            "/api/quality/run": lambda: self.platform.run_quality(principal, str(body.get("dataset_id", ""))),
            "/api/lineage": lambda: self.platform.create_lineage(principal, body),
            "/api/lineage/impact": lambda: self.platform.lineage_impact(principal, body),
            "/api/access-policies": lambda: self.platform.create_policy(principal, "access_policies", body),
            "/api/retention-policies": lambda: self.platform.create_policy(principal, "retention_policies", body),
            "/api/masking-policies": lambda: self.platform.create_policy(principal, "masking_policies", body),
            "/api/consents": lambda: self.platform.create_consent(principal, body),
            "/api/privacy-requests": lambda: self.platform.create_privacy_request(principal, body),
            "/api/impact-assessments": lambda: self.platform.create_impact_assessment(principal, body),
            "/api/exceptions": lambda: self.platform.create_exception(principal, body),
            "/api/access/evaluate": lambda: self.platform.evaluate_access(principal, body),
        }
        if path in fixed_posts:
            created = path not in {"/api/quality/run", "/api/access/evaluate", "/api/contracts/compare", "/api/lineage/impact", "/api/reports/control-assurance"}
            return fixed_posts[path](), 201 if created else 200

        patterns = (
            (r"/api/datasets/(" + RECORD_ID + r")/classify", lambda found: self.platform.classify_dataset(principal, found.group(1), body)),
            (r"/api/datasets/(" + RECORD_ID + r")/masking-preview", lambda found: self.platform.masking_preview(principal, found.group(1), body)),
            (r"/api/privacy-requests/(" + RECORD_ID + r")/decide", lambda found: self.platform.decide_privacy_request(principal, found.group(1), body)),
            (r"/api/exceptions/(" + RECORD_ID + r")/decide", lambda found: self.platform.decide_exception(principal, found.group(1), body)),
            (r"/api/consents/(" + RECORD_ID + r")/status", lambda found: self.platform.set_consent_status(principal, found.group(1), body)),
            (r"/api/retention/(" + RECORD_ID + r")/prune", lambda found: self.platform.prune_expired(principal, found.group(1))),
        )
        for pattern, callback in patterns:
            found = re.fullmatch(pattern, path)
            if found:
                return callback(found), 200
        raise NotFoundError("route not found")

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    database: str | None = None,
) -> BoundedHTTPServer:
    """Create a server with one shared service and a bounded request pool."""

    platform = GovernanceService(database)

    class BoundHandler(GovernanceHandler):
        pass

    server = BoundedHTTPServer((host, port), BoundHandler, platform)
    if host not in {"127.0.0.1", "localhost", "::1"}:
        LOGGER.warning("remote bind selected; configure TLS at a trusted reverse proxy")
    return server
