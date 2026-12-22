"""Focused tests for validators, redaction, audit hashing, and fixture safety."""

from __future__ import annotations

import json
import unittest
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from govprivacy.security import load_or_create_subject_secret

from govprivacy.connectors import get_fixture
from govprivacy.security import redact_note
from govprivacy.errors import ValidationError
from govprivacy.quality import evaluate
from govprivacy.security import canonical_json, chain_digest, digest_subject, redact_text, sanitize
from govprivacy.validation import bounded_json, parse_iso_date, validate_quality_config


class ValidationAndSecurityTests(unittest.TestCase):
    """Cover malformed policy input and direct identifier minimization."""

    def test_parallel_first_start_observes_one_durable_key(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "subject-hash.key"
            with ThreadPoolExecutor(max_workers=6) as workers:
                keys = list(workers.map(load_or_create_subject_secret, [str(path)] * 24))
            self.assertEqual(1, len(set(keys)))
            self.assertEqual(32, len(keys[0]))
            self.assertEqual(path.read_bytes(), keys[0])
            self.assertEqual([path], list(Path(directory).iterdir()))

    def test_damaged_key_is_never_replaced_or_truncated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "secret"
            for size in (0, 31, 65, 1024):
                original = b"x" * size
                path.write_bytes(original)
                with self.assertRaises(ValueError):
                    load_or_create_subject_secret(str(path))
                self.assertEqual(original, path.read_bytes())

    def test_nested_secrets_are_removed_before_serialization(self):
        fields = ["api-key", "clientSecret", "X_Api_Key", "subjectRef", "password", "fullName"]
        event = {key: "synthetic-private-value" for key in fields}
        event["demo@example.invalid"] = "unexpected"
        event["note"] = "Bearer opaque-demo-key subj-demo-123"
        event["binary"] = b"private-bytes"
        safe = canonical_json(sanitize({"items": [event]}))
        for fragment in ("private", "example.invalid", "opaque-demo-key", "subj-demo-123"):
            self.assertNotIn(fragment, safe)
        self.assertEqual("synthetic-private-value", event["password"])
        self.assertEqual(40, len(sanitize(range(1000000))))

    def test_subject_hash_is_keyed_and_not_a_plain_hash(self) -> None:
        raw = "SYNTHETIC-PRIVACY-991"
        first = digest_subject(b"first-secret-0123456789abcdef", raw)
        same = digest_subject(b"first-secret-0123456789abcdef", raw)
        other = digest_subject(b"other-secret-0123456789abcde", raw)
        self.assertEqual(first, same)
        self.assertNotEqual(first, other)
        self.assertNotEqual(first, __import__("hashlib").sha256(raw.casefold().encode()).hexdigest())
        self.assertEqual(64, len(first))

    def test_notes_and_nested_event_fields_are_redacted(self) -> None:
        note = redact_text("Contact audit@example.invalid or call +1 415 555 0134 about SYNTHETIC-USER-77")
        self.assertNotIn("audit@example.invalid", note)
        self.assertNotIn("415 555 0134", note)
        self.assertNotIn("SYNTHETIC-USER-77", note)
        value = sanitize({"email": "private@example.invalid", "token_hash": "abc", "summary": note})
        self.assertEqual("[redacted]", value["email"])
        self.assertEqual("[redacted]", value["token_hash"])
        self.assertIn("[redacted-email]", value["summary"])

    def test_canonical_audit_hash_is_stable_and_linked(self) -> None:
        first = canonical_json({"z": 2, "email": "private@example.invalid", "a": 1})
        second = canonical_json({"a": 1, "email": "other@example.invalid", "z": 2})
        self.assertEqual(first, second)
        link = chain_digest("0" * 64, first)
        self.assertEqual(64, len(link))
        self.assertNotEqual(link, chain_digest("1" * 64, first))

    def test_quality_configuration_rejects_unknown_fields_and_unsafe_regex(self) -> None:
        configured = validate_quality_config("regex", {"field": "order_id", "pattern": "ORD-[0-9]{3}"})
        self.assertEqual("ORD-[0-9]{3}", configured["pattern"])
        for pattern in ("(a+)+$", "a|b", "(?=x)"):
            with self.subTest(pattern=pattern), self.assertRaises(ValidationError):
                validate_quality_config("regex", {"field": "order_id", "pattern": pattern})
        with self.assertRaises(ValidationError):
            validate_quality_config("not_null", {"field": "../../secrets"})

    def test_bounded_json_limits_nested_policy_size(self) -> None:
        encoded = bounded_json({"allowed": [1, 2], "action": "read"}, "policy")
        self.assertEqual('{"action":"read","allowed":[1,2]}', encoded)
        with self.assertRaises(ValidationError):
            bounded_json({"payload": "x" * 1000}, "policy", maximum_bytes=100)
        with self.assertRaises(ValidationError):
            bounded_json("not an object", "policy")

    def test_timezone_aware_dates_are_normalized(self) -> None:
        normalized = parse_iso_date("2026-12-17T12:30:00-03:00", "date")
        self.assertEqual("2026-12-17T15:30:00+00:00", normalized)
        for value in ("invalid-date", "2026-12-17T12:30:00"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                parse_iso_date(value, "date")

    def test_quality_engine_handles_missing_values_without_returning_them(self) -> None:
        rows = ({"status": "ready"}, {"status": None}, {"status": "unexpected"})
        result = evaluate("allowed_values", json.dumps({"field": "status", "values": ["ready"]}), rows)
        self.assertEqual(1, result["passed"])
        self.assertEqual(2, result["failed"])
        self.assertNotIn("unexpected", result["message"])
        self.assertEqual(1 / 3, result["ratio"])

    def test_empty_fixture_result_has_a_defined_pass_ratio(self) -> None:
        result = evaluate("not_null", json.dumps({"field": "value"}), ())
        self.assertEqual(0, result["passed"])
        self.assertEqual(0, result["failed"])
        self.assertEqual(1.0, result["ratio"])

    def test_connector_registry_refuses_live_or_unknown_sources(self) -> None:
        fixture = get_fixture("sample_orders")
        self.assertEqual("orders", fixture.table_name)
        with self.assertRaises(ValidationError):
            get_fixture("postgres-production")
        self.assertTrue(all(field.name for field in fixture.fields))
        self.assertTrue(all("@" not in value for row in fixture.rows for value in [str(row.get("order_id"))]))


    def test_note_credentials_are_removed_before_truncation(self):
        for raw in (
            "Bearer demo-private-fragment",
            "Basic demo-private-fragment",
            ' "password": "demo private fragment" ',
            "api-key=demo-private-fragment",
            "senha='demo private fragment'",
            "refresh_token: demo-private-fragment",
        ):
            with self.subTest(raw=raw):
                self.assertNotIn("demo", redact_note(raw, limit=20))
                self.assertIn("[redacted-credential]", redact_note(raw))

    def test_note_normalizes_width_and_invisible_characters(self):
        note = "Review Ａ＠example.invalid and subj-demo-opaque-xyz"
        self.assertEqual("Review [redacted-email] and [redacted-subject]", redact_note(note))
        self.assertEqual("[redacted-credential]", redact_note("Bea\u200brer demo-only"))
        self.assertEqual("[redacted-document]", redact_note("000.000.000-00"))

    def test_private_links_are_removed_with_queries_and_fragments(self):
        note = "See https://demo.invalid/case/abc?key=fake#private for evidence"
        self.assertEqual("See [redacted-link] for evidence", redact_note(note))
        self.assertEqual("See", redact_note(note, limit=3))
        self.assertEqual("", redact_note(note, limit=0))
        for length in (-1, True, 1001, 1.5):
            with self.assertRaises(ValueError):
                redact_note(note, limit=length)

    def test_new_note_rules_preserve_legacy_evidence_encoding(self):
        historical = {"action": "review", "summary": "subj-demo-abc"}
        self.assertEqual('{"action":"review","summary":"subj-demo-abc"}', canonical_json(historical))
        self.assertEqual("[redacted-subject]", redact_note(historical["summary"]))


if __name__ == "__main__":
    unittest.main()
