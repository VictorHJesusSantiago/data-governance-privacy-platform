"""Focused tests for validators, redaction, audit hashing, and fixture safety."""

from __future__ import annotations

import json
import unittest

from govprivacy.connectors import get_fixture
from govprivacy.errors import ValidationError
from govprivacy.quality import evaluate
from govprivacy.security import canonical_json, chain_digest, digest_subject, redact_text, sanitize
from govprivacy.validation import bounded_json, parse_iso_date, validate_quality_config


class ValidationAndSecurityTests(unittest.TestCase):
    """Cover malformed policy input and direct identifier minimization."""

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


if __name__ == "__main__":
    unittest.main()
