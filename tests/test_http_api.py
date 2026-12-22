"""HTTP integration tests against the actual local server and browser assets."""

from __future__ import annotations

import http.client
import io
import json
import logging
import tempfile
import threading
import unittest
from pathlib import Path

from dgpp.api import create_server


class HTTPApiTests(unittest.TestCase):
    """Start a real ephemeral server and verify authentication and workflows."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dgpp-http-")
        database = Path(self.temporary.name) / "http.db"
        self.server = create_server("127.0.0.1", 0, str(database))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]
        self.capture = io.StringIO()
        self.log_handler = logging.StreamHandler(self.capture)
        self.http_logger = logging.getLogger("dgpp.http")
        self.http_logger.setLevel(logging.INFO)
        self.http_logger.addHandler(self.log_handler)
        self.addCleanup(self.stop_server)

    def stop_server(self):
        self.http_logger.removeHandler(self.log_handler)
        self.log_handler.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        self.server.service.storage.close()
        self.temporary.cleanup()

    def call(self, method, path, payload=None, token=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        request_headers = {"Accept": "application/json"}
        body = None
        if payload is not None:
            body = json.dumps(payload)
            request_headers["Content-Type"] = "application/json"
        if token:
            request_headers["Authorization"] = f"Bearer {token}"
        if headers:
            request_headers.update(headers)
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        content_type = response.getheader("Content-Type", "")
        raw = response.read()
        connection.close()
        if "application/json" in content_type and raw:
            decoded = json.loads(raw.decode("utf-8"))
        else:
            decoded = raw.decode("utf-8", errors="replace")
        return response.status, decoded, response.getheaders()

    def login(self, username):
        status, info, _ = self.call("GET", "/api/demo-info")
        self.assertEqual(200, status)
        status, result, _ = self.call(
            "POST",
            "/api/login",
            {"username": username, "password": info["password"]},
        )
        self.assertEqual(200, status)
        self.assertIn("token", result)
        return result["token"]

    def test_ui_and_health_are_available_without_a_session(self):
        status, page, headers = self.call("GET", "/")
        self.assertEqual(200, status)
        self.assertIn("Governança de Dados", page)
        header_map = {name.lower(): value for name, value in headers}
        self.assertIn("content-security-policy", header_map)
        self.assertIn("frame-ancestors 'none'", header_map["content-security-policy"])
        status, health, _ = self.call("GET", "/api/health")
        self.assertEqual(200, status)
        self.assertEqual("ok", health["status"])

    def test_api_rejects_anonymous_workspace_requests(self):
        status, body, _ = self.call("GET", "/api/dashboard")
        self.assertEqual(401, status)
        self.assertEqual("authentication required", body["error"])

    def test_contract_comparison_is_authenticated_and_tenant_scoped(self):
        admin_token = self.login("cedar-admin")
        other_token = self.login("birch-viewer")
        status, source, _ = self.call("POST", "/api/sources", {
            "name": "Demo source", "connector_id": "synthetic_csv",
        }, admin_token)
        self.assertEqual(201, status)
        status, dataset, _ = self.call("POST", "/api/datasets", {
            "name": "Demo dataset", "source_id": source["id"],
            "fields": [{"name": "region_code", "type": "text", "classification": "internal"}],
        }, admin_token)
        self.assertEqual(201, status)
        status, first, _ = self.call("POST", "/api/contracts", {
            "dataset_id": dataset["id"], "change_note": "Initial schema",
        }, admin_token)
        self.assertEqual(201, status)
        status, _, _ = self.call("POST", f"/api/datasets/{dataset['id']}/classify", {
            "classifications": {"region_code": "confidential"},
        }, admin_token)
        self.assertEqual(200, status)
        status, second, _ = self.call("POST", "/api/contracts", {
            "dataset_id": dataset["id"], "change_note": "Review classification",
        }, admin_token)
        self.assertEqual(201, status)
        payload = {"before_id": first["id"], "after_id": second["id"]}
        status, result, _ = self.call("POST", "/api/contracts/compare", payload, admin_token)
        self.assertEqual(200, status)
        self.assertEqual(1, result["summary"]["classification_increased"])
        status, _, _ = self.call("POST", "/api/contracts/compare", payload, other_token)
        self.assertEqual(404, status)
        status, _, _ = self.call("POST", "/api/contracts/compare", payload)
        self.assertEqual(401, status)

    def test_lineage_dependency_summary_requires_tenant_session(self):
        admin_token = self.login("cedar-admin")
        other_token = self.login("birch-viewer")
        status, source, _ = self.call("POST", "/api/sources", {
            "name": "Local lineage source", "connector_id": "synthetic_csv",
        }, admin_token)
        self.assertEqual(201, status)
        dataset_ids = []
        for name in ("First lineage set", "Second lineage set"):
            status, dataset, _ = self.call("POST", "/api/datasets", {
                "name": name, "source_id": source["id"],
                "fields": [{"name": "record_key", "type": "text", "classification": "internal"}],
            }, admin_token)
            self.assertEqual(201, status)
            dataset_ids.append(dataset["id"])
        status, _, _ = self.call("POST", "/api/lineage", {
            "source_dataset_id": dataset_ids[0], "target_dataset_id": dataset_ids[1],
            "operation": "transform",
        }, admin_token)
        self.assertEqual(201, status)
        route = f"/api/datasets/{dataset_ids[0]}/lineage-impact"
        status, result, _ = self.call("GET", route, token=admin_token)
        self.assertEqual(200, status)
        self.assertEqual([dataset_ids[1]], [item["dataset_id"] for item in result["downstream"]])
        status, _, _ = self.call("GET", route, token=other_token)
        self.assertEqual(404, status)
        status, _, _ = self.call("GET", route)
        self.assertEqual(401, status)

    def test_catalog_coverage_requires_session_and_returns_scoped_summary(self):
        status, _, _ = self.call("GET", "/api/reports/catalog-coverage")
        self.assertEqual(401, status)
        token = self.login("cedar-viewer")
        status, body, _ = self.call("GET", "/api/reports/catalog-coverage", token=token)
        self.assertEqual(200, status)
        self.assertEqual(0, body["dataset_count"])
        self.assertEqual({}, body["truncated_collections"])
        self.assertIn("human review", body["interpretation"])

    def test_lineage_impact_requires_session_and_hides_foreign_dataset(self):
        status, _, _ = self.call("POST", "/api/lineage/impact", {"dataset_id": "unknown"})
        self.assertEqual(401, status)
        steward = self.login("cedar-steward")
        status, source, _ = self.call("POST", "/api/sources", {
            "name": "Impact source", "connector_id": "synthetic_csv", "owner": "Demo steward",
        }, token=steward)
        self.assertEqual(201, status)
        status, dataset, _ = self.call("POST", "/api/datasets", {
            "name": "Impact dataset", "source_id": source["id"],
            "fields": [{"name": "record_key", "type": "identifier", "classification": "internal"}],
        }, token=steward)
        self.assertEqual(201, status)
        status, impact, _ = self.call("POST", "/api/lineage/impact", {"dataset_id": dataset["id"]}, token=steward)
        self.assertEqual(200, status)
        self.assertEqual([], impact["downstream"])
        other = self.login("birch-viewer")
        status, _, _ = self.call("POST", "/api/lineage/impact", {"dataset_id": dataset["id"]}, token=other)
        self.assertEqual(404, status)

    def test_api_rejects_an_untrusted_host_header(self):
        status, body, _ = self.call(
            "GET", "/api/health", headers={"Host": "untrusted.example"}
        )
        self.assertEqual(403, status)
        self.assertEqual("Host is not allowed", body["error"])

    def test_http_workflow_registers_quality_and_approved_subject_request(self):
        admin_token = self.login("cedar-steward")
        privacy_token = self.login("cedar-privacy")
        approver_token = self.login("cedar-approver")

        status, source, _ = self.call(
            "POST",
            "/api/sources",
            {
                "name": "HTTP synthetic source",
                "connector_id": "synthetic_csv",
                "owner": "cedar-steward",
                "description": "A local demonstration source",
            },
            admin_token,
        )
        self.assertEqual(201, status)
        self.assertTrue(source["simulated"])
        fields = [
            {"name": "record_key", "type": "identifier", "classification": "internal"},
            {"name": "region_code", "type": "text", "classification": "internal"},
            {"name": "account_tier", "type": "text", "classification": "internal"},
            {"name": "contact_tag", "type": "pseudonymous_reference", "classification": "personal"},
        ]
        status, dataset, _ = self.call(
            "POST",
            "/api/datasets",
            {"name": "HTTP account sample", "source_id": source["id"], "fields": fields},
            admin_token,
        )
        self.assertEqual(201, status)
        status, _, _ = self.call(
            "POST",
            "/api/datasets/" + dataset["id"] + "/classify",
            {"classifications": {"region_code": "confidential"}},
            admin_token,
        )
        self.assertEqual(200, status)
        status, rule, _ = self.call(
            "POST",
            "/api/quality/rules",
            {
                "name": "HTTP region set",
                "dataset_id": dataset["id"],
                "field": "region_code",
                "rule_type": "allowed_values",
                "allowed_values": ["BR-S", "BR-SE", "BR-NE"],
            },
            admin_token,
        )
        self.assertEqual(201, status)
        self.assertEqual("allowed_values", rule["rule_type"])
        status, run, _ = self.call(
            "POST", "/api/quality/run", {"dataset_id": dataset["id"]}, admin_token
        )
        self.assertEqual(200, status)
        self.assertEqual(5, run["row_count"])
        self.assertEqual(1, run["results"][0]["failed"])

        synthetic_reference = "subj-demo-http007"
        status, request, _ = self.call(
            "POST",
            "/api/privacy-requests",
            {"request_type": "deletion", "subject_ref": synthetic_reference},
            privacy_token,
        )
        self.assertEqual(201, status)
        self.assertEqual("pending_approval", request["status"])
        status, decided, _ = self.call(
            "POST",
            f"/api/privacy-requests/{request['id']}/decide",
            {"decision": "approve", "reason_code": "evidence_verified"},
            approver_token,
        )
        self.assertEqual(200, status)
        self.assertEqual("approved", decided["status"])
        self.assertTrue(decided["evidence_id"])
        self.assertNotIn(synthetic_reference, self.capture.getvalue())

    def test_api_body_limit_and_json_type_are_enforced(self):
        token = self.login("cedar-admin")
        status, body, _ = self.call(
            "POST",
            "/api/sources",
            {"padding": "x" * (128 * 1024 + 100)},
            token,
        )
        self.assertEqual(413, status)
        self.assertIn("configured limit", body["error"])

    def test_browser_assets_are_static_and_not_directory_listings(self):
        status, script, headers = self.call("GET", "/app.js")
        self.assertEqual(200, status)
        self.assertIn("sessionStorage", script)
        self.assertIn("Content-Security-Policy", str(headers))
        token = self.login("cedar-viewer")
        status, error, _ = self.call("GET", "/../pyproject.toml", token=token)
        self.assertEqual(404, status)
        self.assertIn("route not found", error["error"])

    def test_json_request_body_is_required_for_post_workflows(self):
        token = self.login("cedar-admin")
        status, body, _ = self.call(
            "POST",
            "/api/sources",
            {},
            token,
            {"Content-Type": "text/plain"},
        )
        self.assertEqual(400, status)
        self.assertIn("application/json", body["error"])

    def test_versioned_control_report_is_authenticated_persisted_and_minimized(self):
        status, anonymous, _ = self.call("POST", "/api/reports/control-assurance", {})
        self.assertEqual(401, status)
        self.assertEqual("authentication required", anonymous["error"])
        viewer = self.login("cedar-viewer")
        status, result, _ = self.call(
            "POST", "/api/reports/control-assurance", {}, viewer
        )
        self.assertEqual(200, status)
        self.assertEqual(1000, result["pack_count"])
        self.assertEqual(13000, result["check_count"])
        self.assertEqual("2026.1", result["catalog_version"])
        self.assertEqual("control_runs", result["collection"])
        self.assertNotIn("subject_ref", json.dumps(result))
        self.assertNotIn("subj-demo", json.dumps(result))
        self.assertIn("route=control-assurance", self.capture.getvalue())
        status, collections, _ = self.call("GET", "/api/collections", token=viewer)
        self.assertEqual(200, status)
        self.assertEqual(result["id"], collections["control_runs"][0]["id"])


if __name__ == "__main__":
    unittest.main()
