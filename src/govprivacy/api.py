"""Loopback HTTP API and static single-page application delivery."""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import sysconfig
import uuid
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from govprivacy.auth import Principal, authenticate, require
from govprivacy.config import Settings
from govprivacy.db import Database
from govprivacy.errors import ConflictError, PayloadTooLargeError, PlatformError, ValidationError, safe_error_payload
from govprivacy.security import load_or_create_subject_secret
from govprivacy.service import GovernanceService


LOGGER = logging.getLogger("govprivacy.http")
API_PREFIX = "/api"
JSON_HEADERS = {"Content-Type": "application/json; charset=utf-8"}


class PlatformApplication:
    """Dispatch a small explicit route set with JSON-only error boundaries."""

    def __init__(self, settings: Settings, *, service: GovernanceService | None = None) -> None:
        self.settings = settings
        settings.ensure_state_directory()
        database = Database(settings.database_path)
        secret_path = str(settings.database_path.with_name("subject-hash.key"))
        secret = load_or_create_subject_secret(secret_path)
        self.service = service or GovernanceService(database, retention_days=settings.default_retention_days, subject_secret=secret)
        source_web = Path(__file__).resolve().parents[2] / "web"
        installed_web = Path(sysconfig.get_path("data")) / "share" / "data-governance-privacy-platform" / "govprivacy-web"
        self.web_root = source_web if (source_web / "index.html").is_file() else installed_web

    @staticmethod
    def _json_response(status: int, payload: object) -> tuple[int, dict[str, str], bytes]:
        """Encode a deterministic JSON response without emitting a traceback."""

        body = json.dumps(payload, ensure_ascii=True, separators=(",", ":"), default=str).encode("utf-8")
        return status, {**JSON_HEADERS, "Cache-Control": "no-store"}, body

    def _principal(self, headers: dict[str, str]) -> Principal:
        """Authenticate against hashed demo credentials in the local database."""

        database = self.service.database
        return authenticate(database, headers.get("Authorization"))

    def _body(self, method: str, headers: dict[str, str], raw_body: bytes) -> object:
        """Enforce body and media-type limits before parsing JSON."""

        if method not in {"POST", "PUT", "PATCH"}:
            return {}
        if len(raw_body) > self.settings.max_body_bytes:
            raise PayloadTooLargeError("The JSON body exceeds the configured size limit.")
        media_type = headers.get("Content-Type", "application/json").split(";", 1)[0].strip().casefold()
        if media_type != "application/json":
            raise ValidationError("Requests that change state must use application/json.")
        try:
            return json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValidationError("The request body must be valid UTF-8 JSON.") from error

    def _check_origin(self, headers: dict[str, str]) -> None:
        """Reject browser writes initiated by an unrelated web origin."""

        origin = headers.get("Origin")
        if not origin:
            return
        parsed = urlsplit(origin)
        allowed_host = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        expected_port = self.settings.port if parsed.port is None else parsed.port
        if parsed.scheme != "http" or not allowed_host or expected_port != self.settings.port:
            raise ValidationError("Cross-origin requests are not accepted by this local service.")

    def _dispatch_api(self, method: str, path: str, headers: dict[str, str], payload: object) -> tuple[int, object]:
        """Match all supported API routes and invoke scoped service methods."""

        if method == "GET" and path == "/api/health":
            return 200, {"status": "ok", "service": "data-governance-privacy-platform", "storage": "local SQLite", "connectors": "simulated fixtures"}
        principal = self._principal(headers)
        data = payload
        service = self.service
        if method == "GET" and path == "/api/me":
            return 200, {"id": principal.id, "organization": principal.org_slug, "role": principal.role, "display_name": principal.display_name}
        if method == "GET" and path == "/api/dashboard":
            require(principal, "catalog.read")
            return 200, service.dashboard(principal)
        if method == "GET" and path == "/api/catalog":
            require(principal, "catalog.read")
            return 200, {"sources": service.list_sources(principal), "datasets": service.list_datasets(principal)}
        if method == "GET" and path == "/api/connectors":
            require(principal, "catalog.read")
            return 200, service.list_connectors()
        if method == "POST" and path == "/api/sources":
            require(principal, "catalog.write")
            return 201, service.create_source(principal, data)
        if method == "GET" and path == "/api/sources":
            require(principal, "catalog.read")
            return 200, service.list_sources(principal)
        match = re.fullmatch(r"/api/sources/(\d+)", path)
        if method == "GET" and match:
            require(principal, "catalog.read")
            return 200, service.get_source(principal, int(match.group(1)))
        if method == "POST" and path == "/api/datasets":
            require(principal, "catalog.write")
            return 201, service.create_dataset(principal, data)
        if method == "GET" and path == "/api/datasets":
            require(principal, "catalog.read")
            return 200, service.list_datasets(principal)
        match = re.fullmatch(r"/api/datasets/(\d+)", path)
        if method == "GET" and match:
            require(principal, "catalog.read")
            return 200, service.get_dataset(principal, int(match.group(1)))
        match = re.fullmatch(r"/api/datasets/(\d+)/fields/classify", path)
        if method == "POST" and match:
            require(principal, "catalog.write")
            return 200, service.classify_fields(principal, int(match.group(1)), data)
        match = re.fullmatch(r"/api/datasets/(\d+)/contracts", path)
        if match and method == "POST":
            require(principal, "governance.write")
            return 201, service.create_contract(principal, int(match.group(1)), data)
        if match and method == "GET":
            require(principal, "catalog.read")
            return 200, service.list_contracts(principal, int(match.group(1)))
        match = re.fullmatch(r"/api/datasets/(\d+)/quality/rules", path)
        if match and method == "POST":
            require(principal, "quality.run")
            return 201, service.create_quality_rule(principal, int(match.group(1)), data)
        if match and method == "GET":
            require(principal, "catalog.read")
            return 200, service.list_quality_rules(principal, int(match.group(1)))
        match = re.fullmatch(r"/api/datasets/(\d+)/quality/runs", path)
        if match and method == "POST":
            require(principal, "quality.run")
            return 201, service.run_quality(principal, int(match.group(1)))
        if match and method == "GET":
            require(principal, "catalog.read")
            return 200, service.list_quality_runs(principal, int(match.group(1)))
        match = re.fullmatch(r"/api/datasets/(\d+)/access-policies", path)
        if match and method == "POST":
            require(principal, "governance.write")
            return 201, service.set_access_policy(principal, int(match.group(1)), data)
        if match and method == "GET":
            require(principal, "catalog.read")
            return 200, service.list_access_policies(principal, int(match.group(1)))
        if method == "GET" and path == "/api/governance":
            require(principal, "catalog.read")
            return 200, service.list_governance(principal)
        if method == "GET" and path == "/api/glossary":
            require(principal, "catalog.read")
            return 200, service.list_glossary(principal)
        if method == "POST" and path == "/api/glossary":
            require(principal, "governance.write")
            return 201, service.create_glossary_term(principal, data)
        if method == "POST" and path == "/api/lineage":
            require(principal, "governance.write")
            return 201, service.create_lineage(principal, data)
        if method == "GET" and path == "/api/lineage":
            require(principal, "catalog.read")
            return 200, service.list_lineage(principal)
        if method == "POST" and path == "/api/glossary/link":
            require(principal, "governance.write")
            dataset_id = data.get("dataset_id") if isinstance(data, dict) else None
            from govprivacy.validation import object_id

            return 201, service.link_glossary_term(principal, object_id(dataset_id, "dataset_id"), data)
        if method == "POST" and path == "/api/consent":
            require(principal, "governance.write")
            return 201, service.create_consent(principal, data)
        if method == "GET" and path == "/api/consent":
            require(principal, "privacy.read")
            return 200, service.list_consent(principal)
        if method == "POST" and path == "/api/privacy/requests":
            require(principal, "privacy.submit")
            return 201, service.create_privacy_request(principal, data)
        if method == "GET" and path == "/api/privacy/requests":
            require(principal, "privacy.read")
            return 200, service.list_privacy_requests(principal)
        match = re.fullmatch(r"/api/privacy/requests/(\d+)/review", path)
        if method == "POST" and match:
            require(principal, "privacy.review")
            body = data if isinstance(data, dict) else {}
            return 200, service.review_object(principal, "privacy_request", int(match.group(1)), str(body.get("decision", "")), str(body.get("comment", "")))
        match = re.fullmatch(r"/api/privacy/requests/(\d+)/fulfill", path)
        if method == "POST" and match:
            require(principal, "privacy.review")
            return 200, service.fulfill_request(principal, int(match.group(1)), data)
        if method == "POST" and path == "/api/impact-assessments":
            require(principal, "governance.write")
            return 201, service.create_impact_assessment(principal, data)
        if method == "GET" and path == "/api/impact-assessments":
            require(principal, "catalog.read")
            return 200, service.list_impact_assessments(principal)
        if method == "POST" and path == "/api/exceptions":
            require(principal, "governance.write")
            return 201, service.create_exception(principal, data)
        if method == "GET" and path == "/api/exceptions":
            require(principal, "catalog.read")
            return 200, service.list_exceptions(principal)
        match = re.fullmatch(r"/api/governance/approvals/(privacy_request|impact_assessment|exception)/(\d+)", path)
        if method == "POST" and match:
            require(principal, "privacy.review")
            body = data if isinstance(data, dict) else {}
            return 200, service.review_object(principal, match.group(1), int(match.group(2)), str(body.get("decision", "")), str(body.get("comment", "")))
        if method == "GET" and path == "/api/governance/approvals":
            require(principal, "privacy.read")
            return 200, service.list_approvals(principal)
        if method == "GET" and path == "/api/retention":
            require(principal, "catalog.read")
            return 200, service.get_retention(principal)
        if method == "PUT" and path == "/api/retention":
            require(principal, "*")
            return 200, service.set_retention(principal, data)
        if method == "POST" and path == "/api/retention/purge":
            require(principal, "*")
            return 200, service.purge_expired(principal)
        if method == "GET" and path == "/api/audit":
            require(principal, "reports.read")
            return 200, service.list_audit(principal)
        if method == "GET" and path == "/api/audit/verify":
            require(principal, "reports.read")
            return 200, service.verify_audit(principal)
        if method == "GET" and path == "/api/reports/summary":
            require(principal, "reports.read")
            return 200, service.report_summary(principal)
        if method == "POST" and path == "/api/exports":
            require(principal, "exports.create")
            return 201, service.create_export(principal, data)
        match = re.fullmatch(r"/api/exports/(\d+)", path)
        if method == "GET" and match:
            require(principal, "exports.create")
            return 200, service.get_export(principal, int(match.group(1)))
        return 404, {"error": {"code": "not_found", "message": "The requested route does not exist."}}

    def dispatch(self, method: str, target: str, headers: dict[str, str], raw_body: bytes = b"") -> tuple[int, dict[str, str], bytes]:
        """Handle one request, returning safe output and metadata-only logs."""

        request_id = uuid.uuid4().hex[:12]
        path = urlsplit(target).path
        try:
            if method not in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}:
                raise ValidationError("The HTTP method is not supported.")
            self._check_origin(headers)
            if path.startswith(API_PREFIX + "/"):
                payload = self._body(method, headers, raw_body)
                status, result = self._dispatch_api(method, path, headers, payload)
                response = self._json_response(status, result)
            elif method == "GET" and path in {"/", "/index.html"}:
                response = self._static("index.html", "text/html; charset=utf-8")
                status = response[0]
            elif method == "GET" and path == "/assets/app.js":
                response = self._static("app.js", "text/javascript; charset=utf-8")
                status = response[0]
            elif method == "GET" and path == "/assets/styles.css":
                response = self._static("styles.css", "text/css; charset=utf-8")
                status = response[0]
            elif path.startswith(API_PREFIX):
                response = self._json_response(404, {"error": {"code": "not_found", "message": "The requested route does not exist."}})
            else:
                status, result, body = self._json_response(404, {"error": {"code": "not_found", "message": "The requested page does not exist."}})
                response = status, result, body
            LOGGER.info("request_id=%s method=%s status=%s", request_id, method, response[0])
            return response
        except PlatformError as error:
            response = self._json_response(error.status_code, safe_error_payload(error))
            LOGGER.info("request_id=%s method=%s status=%s error=%s", request_id, method, response[0], error.code)
            return response
        except sqlite3.IntegrityError:
            response = self._json_response(409, {"error": {"code": "conflict", "message": "The request conflicts with a stored record."}})
            LOGGER.info("request_id=%s method=%s status=409 error=integrity_conflict", request_id, method)
            return response
        except (OSError, sqlite3.DatabaseError):
            response = self._json_response(503, {"error": {"code": "storage_unavailable", "message": "Local storage is temporarily unavailable."}})
            LOGGER.error("request_id=%s method=%s status=503 error=storage_unavailable", request_id, method)
            return response
        except Exception as error:
            response = self._json_response(500, {"error": {"code": "internal_error", "message": "The operation could not be completed."}})
            LOGGER.error("request_id=%s method=%s status=500 error_type=%s", request_id, method, type(error).__name__)
            return response

    def _static(self, filename: str, content_type: str) -> tuple[int, dict[str, str], bytes]:
        """Serve only allowlisted frontend assets with restrictive browser headers."""

        try:
            body = (self.web_root / filename).read_bytes()
        except OSError:
            return self._json_response(503, {"error": {"code": "ui_unavailable", "message": "The local interface is unavailable."}})
        headers = {
            "Content-Type": content_type,
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        }
        return 200, headers, body


def build_handler(application: PlatformApplication) -> type[BaseHTTPRequestHandler]:
    """Bind an application instance to a standard-library HTTP handler."""

    class RequestHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "DGP-local"
        sys_version = ""

        def _handle(self) -> None:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = -1
            if length < 0:
                status, headers, body = application._json_response(400, {"error": {"code": "invalid_content_length", "message": "Content-Length must be a non-negative integer."}})
            elif length > application.settings.max_body_bytes:
                status, headers, body = application._json_response(413, {"error": {"code": "payload_too_large", "message": "The request body exceeds the configured size limit."}})
            else:
                raw = self.rfile.read(length) if length else b""
                status, headers, body = application.dispatch(self.command, self.path, dict(self.headers.items()), raw)
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self) -> None:
            self._handle()

        def do_POST(self) -> None:
            self._handle()

        def do_PUT(self) -> None:
            self._handle()

        def do_PATCH(self) -> None:
            self._handle()

        def do_HEAD(self) -> None:
            self._handle()

        def log_message(self, format_string: str, *args: object) -> None:
            # BaseHTTPRequestHandler includes client and path details, so keep it silent.
            return

    return RequestHandler
