"""HTTP boundary tests including authorization and browser-origin defenses."""

from __future__ import annotations

import json
import logging
import socket
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from govprivacy.api import PlatformApplication, build_handler
from govprivacy.config import Settings
from govprivacy.service import DEMO_TOKENS


class HttpBoundaryTests(unittest.TestCase):
    """Use the real dispatcher and one loopback server for end-to-end requests."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.settings = Settings(
            database_path=Path(self.temporary.name) / "state.sqlite3",
            host="127.0.0.1",
            port=8765,
            default_retention_days=120,
            max_body_bytes=4096,
            request_timeout_seconds=10,
            demo_mode=True,
        )
        self.application = PlatformApplication(self.settings)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def headers(self, persona: str = "atlas_steward", **extra: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {DEMO_TOKENS[persona]}", **extra}

    def json_call(self, method: str, path: str, body: object | None = None, persona: str = "atlas_steward", **headers: str):
        raw = b"" if body is None else json.dumps(body).encode()
        actual_headers = self.headers(persona, **headers)
        if body is not None and "Content-Type" not in actual_headers:
            actual_headers["Content-Type"] = "application/json"
        status, response_headers, response_body = self.application.dispatch(method, path, actual_headers, raw)
        decoded = json.loads(response_body.decode()) if response_body else None
        return status, response_headers, decoded

    def test_health_and_static_interface_are_local_and_have_security_headers(self) -> None:
        status, headers, payload = self.application.dispatch("GET", "/api/health", {}, b"")
        self.assertEqual(200, status)
        self.assertEqual("ok", json.loads(payload)["status"])
        ui_status, ui_headers, html = self.application.dispatch("GET", "/", {}, b"")
        self.assertEqual(200, ui_status)
        self.assertIn(b"Governance Desk", html)
        self.assertIn("frame-ancestors 'none'", ui_headers["Content-Security-Policy"])
        self.assertEqual("no-store", ui_headers["Cache-Control"])

    def test_api_requires_authentication_except_health(self) -> None:
        status, _, raw_payload = self.application.dispatch("GET", "/api/dashboard", {}, b"")
        payload = json.loads(raw_payload.decode())
        self.assertEqual(401, status)
        self.assertEqual("authentication_required", payload["error"]["code"])
        authorized, _, result = self.json_call("GET", "/api/me")
        self.assertEqual(200, authorized)
        self.assertEqual("steward", result["role"])
        self.assertNotIn("token", json.dumps(result).casefold())

    def test_analyst_permissions_allow_quality_and_deny_catalog_mutation(self) -> None:
        forbidden, _, result = self.json_call("POST", "/api/sources", {
            "name": "Blocked local source", "connector": "sample_orders", "owner": "Data Operations",
        }, persona="atlas_analyst")
        self.assertEqual(403, forbidden)
        self.assertEqual("forbidden", result["error"]["code"])
        datasets_status, _, datasets = self.json_call("GET", "/api/datasets", persona="atlas_analyst")
        self.assertEqual(200, datasets_status)
        self.assertTrue(datasets)

    def test_validation_errors_do_not_echo_raw_body_values(self) -> None:
        status, _, result = self.json_call("POST", "/api/sources", {
            "name": "Invalid Source", "connector": "remote-prod-database", "owner": "Operations",
        })
        self.assertEqual(422, status)
        serialized = json.dumps(result)
        self.assertNotIn("remote-prod-database", serialized)
        malformed_status, _, raw_malformed = self.application.dispatch("POST", "/api/sources", self.headers(**{"Content-Type": "application/json"}), b"{broken")
        malformed = json.loads(raw_malformed.decode())
        self.assertEqual(422, malformed_status)
        self.assertEqual("validation_error", malformed["error"]["code"])

    def test_disallowed_cross_origin_and_non_json_requests_are_rejected(self) -> None:
        origin_status, _, origin = self.json_call("POST", "/api/glossary", {"name": "Blocked", "definition": "Not created."}, Origin="https://attacker.invalid")
        self.assertEqual(422, origin_status)
        self.assertIn("Cross-origin", origin["error"]["message"])
        media_status, _, raw_media = self.application.dispatch("POST", "/api/glossary", self.headers(**{"Content-Type": "text/plain"}), b"unsafe")
        media = json.loads(raw_media.decode())
        self.assertEqual(422, media_status)
        self.assertIn("application/json", media["error"]["message"])

    def test_body_limit_is_enforced_before_json_parsing(self) -> None:
        raw = b"{" + b" " * 4096 + b"}"
        status, _, raw_result = self.application.dispatch("POST", "/api/sources", self.headers(**{"Content-Type": "application/json"}), raw)
        result = json.loads(raw_result.decode())
        self.assertEqual(413, status)
        self.assertEqual("payload_too_large", result["error"]["code"])

    def test_org_switch_changes_every_dashboard_inventory_result(self) -> None:
        atlas_status, _, atlas = self.json_call("GET", "/api/catalog", persona="atlas_admin")
        mar_status, _, mar = self.json_call("GET", "/api/catalog", persona="mar_admin")
        self.assertEqual(200, atlas_status)
        self.assertEqual(200, mar_status)
        self.assertIn("Sample commerce source", [source["name"] for source in atlas["sources"]])
        self.assertNotIn("Sample commerce source", [source["name"] for source in mar["sources"]])
        self.assertIn("Mar sample support source", [source["name"] for source in mar["sources"]])

    def test_privacy_review_endpoint_requires_privacy_capability(self) -> None:
        created_status, _, request = self.json_call("POST", "/api/privacy/requests", {
            "subject_ref": "SYNTHETIC-API-REQUEST-01", "request_type": "access", "notes": "API end-to-end demo.",
        })
        self.assertEqual(201, created_status)
        request_id = request["id"]
        analyst_status, _, analyst_error = self.json_call("POST", f"/api/privacy/requests/{request_id}/review", {"decision": "approve"}, persona="atlas_analyst")
        self.assertEqual(403, analyst_status)
        self.assertEqual("forbidden", analyst_error["error"]["code"])
        approved_status, _, approval = self.json_call("POST", f"/api/privacy/requests/{request_id}/review", {"decision": "approve"}, persona="atlas_privacy")
        self.assertEqual(200, approved_status)
        self.assertEqual("approved", approval["status"])
        fulfilled_status, _, fulfilled = self.json_call("POST", f"/api/privacy/requests/{request_id}/fulfill", {"method": "access_package"}, persona="atlas_privacy")
        self.assertEqual(200, fulfilled_status)
        self.assertEqual("fulfilled", fulfilled["status"])

    def test_logs_do_not_contain_subject_or_note_values(self) -> None:
        logger = logging.getLogger("govprivacy.http")
        stream = __import__("io").StringIO()
        handler = logging.StreamHandler(stream)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        secret_subject = "SYNTHETIC-LOG-CHECK-541"
        email = "audit-example@example.invalid"
        try:
            status, _, _ = self.json_call("POST", "/api/privacy/requests", {
                "subject_ref": secret_subject, "request_type": "access", "notes": f"Reference {email}",
            })
            self.assertEqual(201, status)
        finally:
            logger.removeHandler(handler)
            handler.close()
        logs = stream.getvalue()
        self.assertNotIn(secret_subject, logs)
        self.assertNotIn(email, logs)
        self.assertIn("request_id=", logs)
        self.assertNotIn("Authorization", logs)

    def test_bad_routes_return_a_json_body_without_traceback(self) -> None:
        status, headers, raw_payload = self.application.dispatch("GET", "/api/route-that-does-not-exist", self.headers(), b"")
        payload = json.loads(raw_payload.decode())
        self.assertEqual(404, status)
        self.assertIn("application/json", headers["Content-Type"])
        self.assertEqual("not_found", payload["error"]["code"])
        self.assertNotIn("Traceback", json.dumps(payload))

    def test_loopback_server_completes_a_real_http_request(self) -> None:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        server = ThreadingHTTPServer(("127.0.0.1", port), build_handler(self.application))
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
        thread.start()
        try:
            request = Request(f"http://127.0.0.1:{port}/api/health", method="GET")
            with urlopen(request, timeout=3) as response:
                self.assertEqual(200, response.status)
                self.assertEqual("ok", json.loads(response.read())["status"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
