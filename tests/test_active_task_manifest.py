from __future__ import annotations

import unittest
from pathlib import Path

from scripts.validate_schemas import load_schema_catalog, validate_data

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/producer/task-candidate.schema.json"


class TaskQueueCandidateSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.errors = load_schema_catalog()
        if cls.errors:
            raise AssertionError(cls.errors)

    def validate(self, value):
        return validate_data(value, SCHEMA, self.catalog, "producer/task-candidate.schema.json")

    def valid_candidate(self):
        return {
            "schema_version": "1.0.0",
            "candidate_id": "research:manual:11111111-1111-4111-8111-111111111111",
            "task_class": "production",
            "due_at": "2026-12-04T09:00:00+02:00",
            "eligible": True,
            "payload": {"production_task_id": "research", "trigger": {"mode": "manual"}},
        }

    def test_valid_waiting_candidate(self):
        self.assertEqual(self.validate(self.valid_candidate()), [])

    def test_candidate_requires_eligible_true_and_a_payload(self):
        candidate = self.valid_candidate()
        candidate["eligible"] = False
        self.assertTrue(self.validate(candidate))
        candidate = self.valid_candidate()
        candidate["payload"] = {}
        self.assertTrue(self.validate(candidate))

    def test_unknown_candidate_fields_are_rejected(self):
        candidate = self.valid_candidate()
        candidate["active"] = True
        self.assertTrue(self.validate(candidate))


if __name__ == "__main__":
    unittest.main()
