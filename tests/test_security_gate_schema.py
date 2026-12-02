"""Contract tests for the canonical A16 security-gate event."""

from __future__ import annotations

import unittest
from pathlib import Path

from scripts.validate_schemas import load_schema_catalog, validate_data


ROOT = Path(__file__).resolve().parents[1]
EVENT_SCHEMA = ROOT / "schemas/receiver/event-v2.schema.json"


class SecurityGateSchemaTests(unittest.TestCase):
    def setUp(self):
        self.catalog, errors = load_schema_catalog()
        self.assertEqual(errors, [])

    def event(self):
        return {
            "event_id": "11111111-1111-4111-8111-111111111111",
            "run_id": "run-1",
            "sequence": 1,
            "event_type": "publication_validated",
            "occurred_at": "2026-12-02T09:30:00+02:00",
            "actor": {"type": "system"},
            "references": {
                "publication_id": "22222222-2222-4222-8222-222222222222",
                "publication_request_id": "request-1",
                "delivery_id": "33333333-3333-4333-8333-333333333333",
                "target_id": "html-target",
            },
            "details": {
                "path": "publications/one/index.html",
                "content_digest": "a" * 64,
                "security_gate": {
                    "phase": "pre_main",
                    "status": "passed",
                    "software_revision": "1" * 40,
                    "instance_revision": "2" * 40,
                    "branch_revisions": {
                        "main": "2" * 40,
                        "raportit-inbox": "3" * 40,
                        "raportit-arkisto": "4" * 40,
                    },
                    "repository_scan_sha256": "5" * 64,
                    "configuration_scan_sha256": "6" * 64,
                    "dependency_audit_sha256": "7" * 64,
                    "publication_manifest_sha256": "8" * 64,
                    "artifact_manifest_sha256": "8" * 64,
                    "artifact_scan_sha256": "9" * 64,
                    "artifact_sha256": "a" * 64,
                },
            },
        }

    def test_complete_security_gate_event_is_valid(self):
        self.assertEqual(validate_data(self.event(), EVENT_SCHEMA, self.catalog, "test"), [])

    def test_publication_validated_event_requires_gate_evidence(self):
        event = self.event()
        del event["details"]["security_gate"]
        errors = validate_data(event, EVENT_SCHEMA, self.catalog, "test")
        self.assertTrue(any("security_gate" in error for error in errors))

    def test_gate_requires_exact_three_branch_revisions(self):
        event = self.event()
        del event["details"]["security_gate"]["branch_revisions"]["raportit-inbox"]
        errors = validate_data(event, EVENT_SCHEMA, self.catalog, "test")
        self.assertTrue(any("raportit-inbox" in error or "required" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
