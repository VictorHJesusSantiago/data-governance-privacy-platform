"""Boundary and recovery scenarios for local governance operators."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from govprivacy.api import PlatformApplication
from govprivacy.auth import Principal, authenticate, require
from govprivacy.cli import main
from govprivacy.config import Settings
from govprivacy.errors import (
    AuthenticationError, AuthorizationError, ConflictError, ValidationError,
    NotFoundError, safe_error_payload,
)


class LocalOperations(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "local-state"
        environment = patch.dict("os.environ", {"DGP_STATE_DIR": str(self.root)}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        self.settings = Settings.from_environment()

    def command(self, option):
        stream = io.StringIO()
        with redirect_stdout(stream):
            status = main([option])
        self.assertNotIn(str(self.root), stream.getvalue())
        return status, stream.getvalue()

    def test_no_database_created_during_inspection(self):
        status, report = self.command("--check-storage")
        self.assertEqual(1, status)
        self.assertEqual("uninitialized", json.loads(report)["status"])
        status, config = self.command("--check-config")
        self.assertEqual(0, status)
        self.assertIn("first_start=True", config)
        self.assertFalse(self.root.exists())

    def test_live_inspection_does_not_seed_or_append_events(self):
        app = PlatformApplication(self.settings)
        database = app.service.database
        before = database.many("SELECT id,event_hash FROM audit_events ORDER BY id")
        status, output = self.command("--check-storage")
        report = json.loads(output)
        self.assertEqual(0, status)
        self.assertEqual(len(before), report["events"])
        self.assertTrue(report["foreign_keys"])
        self.assertNotIn("token_hash", report)
        after = database.many("SELECT id,event_hash FROM audit_events ORDER BY id")
        self.assertEqual(before, after)

    def test_absent_key_prevents_silent_reinitialization(self):
        self.root.mkdir()
        self.settings.database_path.write_bytes(b"synthetic-existing-state")
        status, message = self.command("--check-config")
        self.assertEqual(2, status)
        self.assertIn("Restore", message)
        with self.assertRaises(ValidationError):
            PlatformApplication(self.settings)
        self.assertFalse((self.root / "subject-hash.key").exists())

    def test_corruption_is_reported_without_printing_content(self):
        self.root.mkdir()
        self.settings.database_path.write_bytes(b"invalid-private-data" * 256)
        (self.root / "subject-hash.key").write_bytes(b"a" * 32)
        status, output = self.command("--check-storage")
        self.assertEqual(1, status)
        self.assertNotIn("invalid-private-data", output)

    def test_report_exposes_roles_only(self):
        status, output = self.command("--review-access")
        self.assertEqual(0, status)
        report = json.loads(output)
        self.assertIn("admin", report["administrators"])
        self.assertIn("steward", report["submission_and_review"])
        self.assertNotIn("viewer", report["reviewers"])
        self.assertNotIn("catalog.write", report["roles"]["analyst"])
        self.assertFalse(self.root.exists())

    def test_bad_demo_flag_fails_without_creating_state(self):
        with patch.dict("os.environ", DGP_DEMO_MODE="maybe"):
            status, output = self.command("--check-config")
        self.assertEqual(2, status)
        self.assertNotIn("maybe", output)
        self.assertFalse(self.root.exists())

    def test_invalid_identity_is_denied_even_with_admin_role(self):
        for active, org in [(False, 1), (True, 0)]:
            actor = Principal(1, org, "demo", "admin", "Demo", active)
            with self.assertRaises(AuthorizationError):
                require(actor, "*")

    def test_ambiguous_credentials_are_rejected_before_lookup(self):
        for value in ["a" * 20 + ",extra", "a" * 17 + " b", "a" * 17 + "\n"]:
            with self.assertRaises(AuthenticationError):
                authenticate(None, "Bearer " + value)

    def test_structured_hints_drop_untrusted_values(self):
        error = ValidationError("Invalid demo@example.invalid", details={
            "missing": ["owner", "owner", "untrusted"],
            "maximum": False,
            "index": 2,
            "expected_type": "integer",
            "debug": "sensitive",
        })
        result = safe_error_payload(error)["error"]
        self.assertEqual({"missing": ["owner"], "index": 2, "expected_type": "integer"}, result["details"])
        self.assertNotIn("example.invalid", result["message"])
        self.assertEqual("correct_input", result["recovery"])

    def test_resource_and_credential_errors_hide_internal_context(self):
        for kind in (AuthenticationError, AuthorizationError, ConflictError, NotFoundError):
            result = safe_error_payload(kind("private-record-id"))
            self.assertNotIn("private-record-id", json.dumps(result))
            self.assertEqual(kind.code, result["error"]["code"])
