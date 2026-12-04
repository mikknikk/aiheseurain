"""Testaa V2-only-mallin profiili-, lähde-, polku- ja snapshot-validointi."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_instance_functional import validate


POLICY = {
    "task": {
        "deadline_seconds": 3600,
        "retry": {"max_attempts": 1, "initial_delay_seconds": 60, "multiplier": 2, "max_delay_seconds": 600, "jitter_percent": 10},
    },
    "receiver": {
        "deadline_seconds": 1800,
        "retry": {"max_attempts": 1, "initial_delay_seconds": 30, "multiplier": 2, "max_delay_seconds": 300, "jitter_percent": 10},
    },
}


class FunctionalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.i = base / "instance"
        self.s = base / "software"
        for folder in (
            "config/task-types", "config/profiles", "config/topics",
            "config/maintenance-tasks", "config/production-tasks",
            "data/sources", "docs/task-types", "docs/profiles", "docs/topics",
            "docs/production-tasks",
        ):
            (self.i / folder).mkdir(parents=True, exist_ok=True)
        (self.s / "schemas/configuration/task-type-config").mkdir(parents=True)
        self.put(self.i / "config/instance.json", {
            "timezone": "Europe/Helsinki",
            "queue_policy": {
                "fairness": {"max_consecutive_same_class": 2},
                "atomic_write": {"max_conflict_retries": 3},
                "check_interval_minutes": 15,
            },
        })
        self.put(self.i / "data/sources/registry.json", {
            "schema_version": "1.0.0",
            "sources": [{"id": "src", "channels": [{"channel_id": "web"}]}],
        })
        self.put(self.i / "config/task-types/news.json", {
            "schema_version": "2.0.0", "id": "news", "description": "News task",
            "instruction": "docs/task-types/news.md",
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/news.schema.json"},
            "defaults": {"scope": "global", "terms": []},
            "overridable_paths": ["/scope", "/terms"],
            "processing": {"purpose": "news", "period_requirement": "required"},
            "default_sources": [], "required_sources": [], "execution_policy": POLICY,
        })
        self.put(self.s / "schemas/configuration/task-type-config/news.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object", "additionalProperties": False,
            "required": ["scope", "terms"],
            "properties": {"scope": {"type": "string"}, "terms": {"type": "array", "items": {"type": "string"}}},
        })
        self.put(self.i / "config/profiles/general.json", {
            "schema_version": "1.0.0", "id": "general", "task_type": "news",
            "description": "General profile", "settings": {"scope": "regional"},
            "instruction": "docs/profiles/general.md",
        })
        self.put(self.i / "config/topics/topic.json", {
            "schema_version": "2.0.0", "topic_id": "topic",
            "tracking_id": "77cf6e4d-c78e-40b7-9031-c269aca1e1e0",
            "task_type": "news", "enabled": True, "profiles": ["general"],
            "interval": {"value": 7, "unit": "day"},
            "initial_due_at": "2026-11-30T12:00:00+02:00",
            "settings": {"terms": ["x"]},
            "source_registry": {"repository": "instance", "path": "data/sources/registry.json"},
            "source_selection": {"mode": "inherit", "entries": []},
            "instruction": "docs/topics/topic.md", "publication_targets": [],
        })
        for file in ("docs/task-types/news.md", "docs/profiles/general.md", "docs/topics/topic.md"):
            (self.i / file).write_text("# Example\n", encoding="utf-8")
        self.revs = {"software": "a" * 40, "instance": "b" * 40}

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def add_production_task(self):
        self.put(self.s / "schemas/configuration/task-type-config/research.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object", "additionalProperties": False,
            "required": ["question"],
            "properties": {"question": {"type": "string", "minLength": 1}, "scope": {"type": "string"}},
        })
        self.put(self.i / "config/task-types/research.json", {
            "schema_version": "2.0.0", "id": "research", "description": "Research task",
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/research.schema.json"},
            "defaults": {}, "overridable_paths": ["/question", "/scope"],
            "processing": {"purpose": "research", "period_requirement": "optional"},
            "default_sources": [], "required_sources": [],
            "instruction": "docs/task-types/research.md", "execution_policy": POLICY,
        })
        self.put(self.i / "docs/task-types/research.md", "# Research")
        self.put(self.i / "docs/production-tasks/example-research.md", "# Production")
        self.put(self.i / "config/production-tasks/example-research.json", {
            "schema_version": "1.0.0", "production_task_id": "example-research",
            "description": "Example production task", "enabled": False, "task_type": "research",
            "profiles": [], "settings": {"question": "A research question"}, "inputs": [],
            "publication_targets": [
                {"id": "research-html", "format": "html", "enabled": False, "settings": {}},
                {"id": "research-rss", "format": "rss", "enabled": False, "settings": {}},
            ],
            "instruction": "docs/production-tasks/example-research.md", "execution": {"mode": "manual"},
            "execution_policy": POLICY,
        })

    def valid_tracking_task(self):
        return {
            "schema_version": "2.0.0", "task_class": "tracking",
            "run_id": "20261130-120000-p0200-topic-news",
            "software_revision": "a" * 40, "instance_revision": "b" * 40,
            "issued_at": "2026-11-30T12:00:00+02:00",
            "deadline_at": "2026-11-30T13:00:00+02:00",
            "inputs": [
                {"id": "topic-config", "kind": "topic_config", "repository": "instance", "path": "config/topics/topic.json", "revision": "b" * 40},
                {"id": "source-registry", "kind": "source_registry", "repository": "instance", "path": "data/sources/registry.json", "revision": "b" * 40},
            ],
            "instructions": [
                {"id": "news-instructions", "repository": "instance", "path": "docs/task-types/news.md", "revision": "b" * 40},
                {"id": "general-instructions", "repository": "instance", "path": "docs/profiles/general.md", "revision": "b" * 40},
                {"id": "topic-instructions", "repository": "instance", "path": "docs/topics/topic.md", "revision": "b" * 40},
            ],
            "resolved_config": {
                "timezone": "Europe/Helsinki", "scope": "regional", "terms": ["x"],
                "execution_policy": POLICY, "publication_targets": [],
            },
            "trigger": {
                "mode": "scheduled", "schedule": "tracking:topic:7-day",
                "scheduled_at": "2026-11-30T12:00:00+02:00",
                "observed_at": "2026-11-30T12:00:00+02:00",
            },
            "tracking_id": "77cf6e4d-c78e-40b7-9031-c269aca1e1e0",
            "topic_id": "topic", "task_type": "news",
            "period": {"from": "2026-11-30T12:00:00+02:00", "to": None},
            "profiles": [
                {"id": "general", "repository": "instance", "path": "config/profiles/general.json", "revision": "b" * 40},
            ],
        }

    def write_task(self, task):
        path = self.i / "data/producer/tehtava.json"
        self.put(path, task)
        return path

    def test_valid(self):
        self.assertEqual(validate(self.i, self.s, self.revs), [])

    def test_production_task_without_topic_or_period_is_valid(self):
        self.add_production_task()
        self.assertEqual(validate(self.i, self.s, self.revs), [])

    def test_production_task_requires_v2_task_type(self):
        self.add_production_task()
        path = self.i / "config/task-types/research.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["schema_version"] = "1.0.0"
        self.put(path, data)
        self.assertTrue(any("versiota 2.0.0" in error for error in validate(self.i, self.s, self.revs)))

    def test_production_task_rejects_missing_input_file(self):
        self.add_production_task()
        path = self.i / "config/production-tasks/example-research.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["inputs"] = [{"id": "source-data", "kind": "dataset", "repository": "instance", "path": "data/missing.json"}]
        self.put(path, data)
        self.assertTrue(any("syötetiedostoa ei löydy" in error for error in validate(self.i, self.s, self.revs)))

    def test_missing_profile(self):
        path = self.i / "config/topics/topic.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["profiles"] = ["missing"]
        self.put(path, data)
        self.assertTrue(any("missing_reference" in error for error in validate(self.i, self.s, self.revs)))

    def test_missing_source_and_channel(self):
        path = self.i / "config/topics/topic.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["source_selection"] = {"mode": "replace", "entries": [{"source_id": "absent"}, {"source_id": "src", "channel_id": "bad"}]}
        self.put(path, data)
        errors = validate(self.i, self.s, self.revs)
        self.assertTrue(any("source_id" in error for error in errors))
        self.assertTrue(any("channel_id" in error for error in errors))

    def test_protected_override(self):
        path = self.i / "config/topics/topic.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["settings"]["secret"] = True
        self.put(path, data)
        self.assertTrue(any("protected_override" in error for error in validate(self.i, self.s, self.revs)))

    def test_task_snapshot_must_match_profile_and_topic_merge(self):
        task = self.valid_tracking_task()
        task["resolved_config"]["scope"] = "wrong"
        self.write_task(task)
        self.assertTrue(any("merge_mismatch" in error for error in validate(self.i, self.s, self.revs)))

    def test_task_input_path_must_stay_inside_its_repository(self):
        task = self.valid_tracking_task()
        task["inputs"][1]["path"] = "../../outside.json"
        self.write_task(task)
        self.assertTrue(any("missing_file" in error for error in validate(self.i, self.s, self.revs)))

    def test_bad_revision_manifest(self):
        self.assertTrue(validate(self.i, self.s, {"software": "bad", "instance": "b" * 40}))

    def test_path_escape(self):
        path = self.i / "config/topics/topic.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["instruction"] = "../../escape.md"
        self.put(path, data)
        self.assertTrue(any("missing_file" in error for error in validate(self.i, self.s, self.revs)))


if __name__ == "__main__":
    unittest.main()
