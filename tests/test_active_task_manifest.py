from __future__ import annotations

import unittest
from pathlib import Path

from scripts.validate_schemas import load_schema_catalog, validate_data

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/producer/active-task.schema.json"


class ActiveTaskManifestSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, errors = load_schema_catalog()
        if errors:
            raise AssertionError(errors)

    def validate(self, value):
        return validate_data(value, SCHEMA, self.catalog, "producer/active-task.schema.json")

    def test_legacy_archive_manifest_remains_readable_but_blocked(self):
        manifest = {
            "schema_version": "1.0.0", "status": "active", "readiness": "blocked",
            "blockers": ["producer_prompt_reference_missing"],
            "updated_at": "2026-12-03T18:49:00+02:00",
            "instance_repository": "mikknikk/aiheseuranta",
            "task_class": "production",
            "run_id": "legacy-production-run",
            "task_snapshot": {
                "repository": "mikknikk/aiheseuranta", "branch": "raportit-arkisto",
                "path": "tasks/legacy-production-run/task.json", "revision": "a" * 40,
            },
            "run": {
                "repository": "mikknikk/aiheseuranta", "branch": "raportit-arkisto",
                "path": "runs/legacy-production-run/run.json",
            },
            "producer_prompt": None,
        }
        self.assertEqual(self.validate(manifest), [])

    def test_new_main_manifest_requires_digest_and_pinned_prompt(self):
        manifest = {
            "schema_version": "1.0.0", "status": "active", "readiness": "ready",
            "blockers": [], "updated_at": "2026-12-03T19:00:00+02:00",
            "instance_repository": "mikknikk/aiheseuranta",
            "task_class": "production", "run_id": "new-production-run",
            "task_snapshot": {
                "repository": "mikknikk/aiheseuranta", "branch": "main",
                "path": "data/producer/tasks/new-production-run/task.json",
                "revision": "b" * 40, "sha256": "c" * 64,
            },
            "run": {
                "repository": "mikknikk/aiheseuranta", "branch": "main",
                "path": "data/producer/runs/new-production-run/run.json", "sha256": "d" * 64,
            },
            "producer_prompt": {
                "prompt_id": "aiheseurain-general-producer", "version": "2.0.6",
                "repository": "software",
                "path": "prompts/producer/aiheseurain-general-producer/v2.0.6.txt",
                "revision": "e" * 40, "sha256": "f" * 64,
            },
        }
        self.assertEqual(self.validate(manifest), [])
        manifest["readiness"] = "ready"
        manifest["blockers"] = ["missing_digest"]
        self.assertTrue(self.validate(manifest))

    def test_empty_manifest_is_explicit(self):
        manifest = {
            "schema_version": "1.0.0", "status": "none", "readiness": "none",
            "blockers": [], "updated_at": "2026-12-03T19:00:00+02:00",
            "instance_repository": "mikknikk/aiheseuranta",
        }
        self.assertEqual(self.validate(manifest), [])


if __name__ == "__main__":
    unittest.main()
