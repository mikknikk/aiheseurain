"""Test manual production queue request creation."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.create_production_request import create_request


class CreateProductionRequestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "config/production-tasks").mkdir(parents=True)
        (self.root / "config/task-types").mkdir(parents=True)
        (self.root / "config/topics").mkdir(parents=True)
        (self.root / "config/profiles").mkdir(parents=True)
        (self.root / "config").mkdir(exist_ok=True)
        (self.root / "config/instance.json").write_text(json.dumps({
            "timezone": "Europe/Helsinki",
        }), encoding="utf-8")
        self.production_id = "3b1a2c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
        (self.root / "config/task-types/research.json").write_text(json.dumps({
            "schema_version": "2.0.0", "id": "research",
            "processing": {"period_requirement": "optional"},
        }), encoding="utf-8")
        self.definition_path = self.root / "config/production-tasks/research.json"
        self.definition_path.write_text(json.dumps({
            "production_task_id": self.production_id,
            "task_type": "research",
            "enabled": True,
            "execution": {"mode": "manual"},
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_creates_valid_request_without_changing_definition(self):
        original = self.definition_path.read_bytes()
        path = create_request(
            self.root, production_task_id=self.production_id,
            requester_id="human-operator", reason="Run this research now",
            now="2026-12-03T12:00:00+02:00",
            request_id="11111111-1111-4111-8111-111111111111",
        )
        request = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(request["production_task_id"], self.production_id)
        self.assertEqual(request["requester_id"], "human-operator")
        self.assertEqual(request["requested_at"], "2026-12-03T12:00:00+02:00")
        self.assertEqual(self.definition_path.read_bytes(), original)
        with self.assertRaises(FileExistsError):
            create_request(
                self.root, production_task_id=self.production_id,
                requester_id="human-operator", reason="Duplicate request",
                request_id=request["request_id"],
            )

    def test_rejects_non_manual_and_disabled_tasks(self):
        definition = json.loads(self.definition_path.read_text(encoding="utf-8"))
        definition["execution"] = {"mode": "scheduled", "schedule": "0 9 * * *"}
        self.definition_path.write_text(json.dumps(definition), encoding="utf-8")
        with self.assertRaises(ValueError):
            create_request(
                self.root, production_task_id=self.production_id,
                requester_id="human-operator", reason="Should not work",
            )
        definition["execution"] = {"mode": "manual"}
        definition["enabled"] = False
        self.definition_path.write_text(json.dumps(definition), encoding="utf-8")
        with self.assertRaises(ValueError):
            create_request(
                self.root, production_task_id=self.production_id,
                requester_id="human-operator", reason="Should not work",
            )


if __name__ == "__main__":
    unittest.main()
