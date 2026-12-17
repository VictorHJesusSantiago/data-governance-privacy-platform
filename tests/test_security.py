"""Authorization, isolation, session, and privacy-minimization tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from dgpp.models import AuthenticationError, AuthorizationError, NotFoundError, Principal, RateLimitError, ValidationError
from dgpp.security import Authenticator, password_hash, verify_password
from dgpp.service import GovernanceService


class SecurityBoundaryTests(unittest.TestCase):
    """Verify tenant and role boundaries independently of browser controls."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dgpp-security-")
        self.platform = GovernanceService(str(Path(self.temporary.name) / "security.db"))
        self.admin = self.login("admin")
        self.steward = self.login("steward")
        self.privacy = self.login("privacy")
        self.approver = self.login("approver")
        self.viewer = self.login("viewer")
        other_token, _ = self.platform.auth.login("birch-viewer", "demo-only-2026")
        self.other_tenant = self.platform.principal(other_token)

    def tearDown(self):
        self.platform.storage.close()
        self.temporary.cleanup()

    def login(self, role: str) -> Principal:
        token, _ = self.platform.auth.login(self.platform.accounts[role], "demo-only-2026")
        return self.platform.principal(token)

    def create_dataset(self):
        source = self.platform.create_source(
            self.steward,
            {"name": "Security fixture", "connector_id": "synthetic_csv", "owner": "cedar-steward"},
        )
        return self.platform.create_dataset(
            self.steward,
            {
                "name": "Scoped fixture",
                "source_id": source["id"],
                "fields": [
                    {"name": "record_key", "type": "identifier", "classification": "internal"},
                    {"name": "region_code", "type": "text", "classification": "internal"},
                    {"name": "account_tier", "type": "text", "classification": "internal"},
                    {"name": "contact_tag", "type": "pseudonymous_reference", "classification": "personal"},
                ],
            },
        )

    def test_user_passwords_are_salted_and_verified(self):
        first = password_hash("synthetic-password-123")
        second = password_hash("synthetic-password-123")
        self.assertNotEqual(first, second)
        self.assertTrue(verify_password("synthetic-password-123", first))
        self.assertFalse(verify_password("wrong-password", first))
        self.assertFalse(verify_password("synthetic-password-123", "plaintext"))

    def test_failed_login_does_not_reveal_whether_username_exists(self):
        with self.assertRaises(AuthenticationError) as known_error:
            self.platform.auth.login("cedar-admin", "not-correct")
        with self.assertRaises(AuthenticationError) as unknown_error:
            self.platform.auth.login("unknown-demo-user", "not-correct")
        self.assertEqual(str(known_error.exception), str(unknown_error.exception))
        self.assertEqual("invalid username or password", str(known_error.exception))

    def test_login_attempts_are_bounded_per_account_name(self):
        for _ in range(8):
            with self.assertRaises(AuthenticationError):
                self.platform.auth.login("lockout-demo-user", "incorrect-password")
        with self.assertRaises(RateLimitError):
            self.platform.auth.login("lockout-demo-user", "incorrect-password")

    def test_session_token_is_not_stored_in_plaintext_or_database(self):
        token, _ = self.platform.auth.login("cedar-steward", "demo-only-2026")
        session_key = self.platform.auth._key(token)
        self.assertIn(session_key, self.platform.auth._sessions)
        self.assertNotIn(token, self.platform.auth._sessions)
        with self.platform.storage.transaction() as connection:
            tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertNotIn("sessions", tables)

    def test_logout_revokes_the_bearer_session(self):
        token, _ = self.platform.auth.login("cedar-viewer", "demo-only-2026")
        self.platform.auth.logout(token)
        with self.assertRaises(AuthenticationError):
            self.platform.auth.authenticate(token)

    def test_expired_session_is_removed_when_used(self):
        authenticator = Authenticator(self.platform.storage, ttl_seconds=60)
        token, _ = authenticator.login("cedar-viewer", "demo-only-2026")
        key = authenticator._key(token)
        authenticator._sessions[key].expires_at = 0
        with self.assertRaises(AuthenticationError):
            authenticator.authenticate(token)
        self.assertNotIn(key, authenticator._sessions)

    def test_cross_organization_reads_return_not_found(self):
        dataset = self.create_dataset()
        self.assertIsNone(
            self.platform.storage.get_record(self.other_tenant.organization_id, "datasets", dataset["id"])
        )
        with self.assertRaises(NotFoundError):
            self.platform._get(self.other_tenant, "datasets", dataset["id"])

    def test_collection_queries_never_mix_organizations(self):
        self.create_dataset()
        cedar_data = self.platform.collections(self.viewer)
        birch_data = self.platform.collections(self.other_tenant)
        self.assertEqual(1, len(cedar_data["datasets"]))
        self.assertEqual([], birch_data["datasets"])
        self.assertNotEqual(self.viewer.organization_id, self.other_tenant.organization_id)

    def test_sensitive_collections_are_hidden_from_stewards_and_viewers(self):
        self.platform.create_privacy_request(
            self.privacy,
            {"request_type": "access", "subject_ref": "subj-demo-sec001"},
        )
        for principal in (self.steward, self.viewer, self.other_tenant):
            visible = self.platform.collections(principal)
            self.assertNotIn("privacy_requests", visible)
            self.assertNotIn("approvals", visible)
        approved_view = self.platform.collections(self.approver)
        self.assertEqual(1, len(approved_view["privacy_requests"]))

    def test_viewer_cannot_mutate_catalog_or_privacy_requests(self):
        with self.assertRaises(AuthorizationError):
            self.platform.create_source(
                self.viewer,
                {"name": "Denied source", "connector_id": "synthetic_csv", "owner": "cedar-viewer"},
            )
        with self.assertRaises(AuthorizationError):
            self.platform.create_privacy_request(
                self.viewer,
                {"request_type": "access", "subject_ref": "subj-demo-usr002"},
            )

    def test_steward_cannot_make_an_approval_decision(self):
        request = self.platform.create_privacy_request(
            self.privacy,
            {"request_type": "deletion", "subject_ref": "subj-demo-rbac1"},
        )
        with self.assertRaises(AuthorizationError):
            self.platform.decide_privacy_request(
                self.steward,
                request["id"],
                {"decision": "approve", "reason_code": "scope_confirmed"},
            )

    def test_audit_rows_reject_update_and_delete(self):
        self.platform.create_glossary_term(
            self.steward,
            {"term": "retention_window", "definition": "Synthetic operational setting"},
        )
        with self.assertRaises(Exception):
            with self.platform.storage.transaction() as connection:
                connection.execute("UPDATE audit_events SET action='tampered' WHERE organization_id=?", (self.steward.organization_id,))
        with self.assertRaises(Exception):
            with self.platform.storage.transaction() as connection:
                connection.execute("DELETE FROM audit_events WHERE organization_id=?", (self.steward.organization_id,))
        self.assertTrue(self.platform.storage.verify_audit(self.steward.organization_id)[0])

    def test_contact_details_are_rejected_from_free_text_metadata(self):
        with self.assertRaises(ValidationError):
            self.platform.create_exception(
                self.steward,
                {
                    "title": "Synthetic exception",
                    "control": "masking_review",
                    "justification": "Contact person@example.test after checking",
                    "owner": "cedar-steward",
                },
            )

    def test_session_count_contains_no_identity_information(self):
        self.assertGreaterEqual(self.platform.auth.active_sessions(), 5)
        result = self.platform.auth.active_sessions()
        self.assertIsInstance(result, int)
        self.assertNotIn("cedar-admin", str(result))


if __name__ == "__main__":
    unittest.main()
