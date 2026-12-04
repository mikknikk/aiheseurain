"""Testaa V2-tehtäväpyynnöt, snapshotit, aikaleimat ja revisioidut viittaukset."""

from __future__ import annotations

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
REQUEST_ID = "11111111-1111-4111-8111-111111111111"
PRODUCTION_REQUEST_ID = "22222222-2222-4222-8222-222222222222"


class TaskRequestFunctionalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.instance = self.root / "instance"
        self.software = self.root / "software"
        for folder in (
            "config/task-types", "config/topics", "config/profiles",
            "config/maintenance-tasks", "config/production-tasks",
            "data/sources", "data/maintenance-requests", "data/production-requests",
            "docs/task-types", "docs/topics", "docs/maintenance", "docs/profiles",
            "docs/production-tasks",
        ):
            (self.instance / folder).mkdir(parents=True, exist_ok=True)
        for folder in ("schemas/configuration/task-type-config", "prompts"):
            (self.software / folder).mkdir(parents=True, exist_ok=True)

        self.software_sha = "a" * 40
        self.instance_sha = "b" * 40
        self.history_sha = "c" * 40
        self.tracking_id = "77cf6e4d-c78e-40b7-9031-c269aca1e1e0"
        self.maintenance_id = "integrity-review"
        self.revisions = {"software": self.software_sha, "instance": self.instance_sha}

        self.write(self.instance / "config/instance.json", {
            "timezone": "Europe/Helsinki",
            "queue_policy": {
                "fairness": {"max_consecutive_same_class": 2},
                "atomic_write": {"max_conflict_retries": 3},
                "check_interval_minutes": 15,
            },
        })
        self.write(self.instance / "data/sources/registry.json", {"sources": []})
        self.write(self.instance / "config/task-types/news-report.json", {
            "schema_version": "2.0.0", "id": "news-report", "description": "News tracking",
            "defaults": {"search_terms": [], "content_scope": "news"},
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/news-report.schema.json"},
            "overridable_paths": ["/search_terms", "/content_scope"],
            "processing": {"purpose": "news-report", "period_requirement": "required"},
            "default_sources": [], "required_sources": [],
            "instruction": "docs/task-types/news-report.md", "execution_policy": POLICY,
        })
        self.write(self.software / "schemas/configuration/task-type-config/news-report.schema.json", {
            "type": "object", "additionalProperties": False,
            "required": ["search_terms", "content_scope"],
            "properties": {
                "search_terms": {"type": "array", "items": {"type": "string"}},
                "content_scope": {"type": "string"},
            },
        })
        self.write(self.instance / "config/profiles/general-news.json", {
            "schema_version": "1.0.0", "id": "general-news", "task_type": "news-report",
            "description": "General news profile", "settings": {"content_scope": "news"},
            "instruction": "docs/profiles/general-news.md",
        })
        self.write(self.instance / "config/topics/example-topic.json", {
            "schema_version": "2.0.0", "topic_id": "example-topic",
            "tracking_id": self.tracking_id, "task_type": "news-report",
            "enabled": True, "profiles": ["general-news"],
            "interval": {"value": 1, "unit": "day"},
            "initial_due_at": "2026-12-01T00:00:00+02:00",
            "settings": {"search_terms": ["Muumit"]},
            "source_registry": {"repository": "instance", "path": "data/sources/registry.json"},
            "source_selection": {"mode": "inherit", "entries": []},
            "instruction": "docs/topics/example-topic.md", "publication_targets": [],
        })
        self.write(self.instance / "config/maintenance-tasks/integrity-review.json", {
            "schema_version": "1.0.0", "maintenance_task_id": self.maintenance_id,
            "maintenance_type_id": "integrity-review", "description": "Integrity review",
            "enabled": True, "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "manual"}, "settings": {"activity_level": "advisory", "allowed_actions": []},
            "instruction": "docs/maintenance/integrity-review.md", "execution_policy": POLICY,
        })
        for file in (
            "docs/task-types/news-report.md", "docs/profiles/general-news.md",
            "docs/topics/example-topic.md", "docs/maintenance/integrity-review.md",
        ):
            self.write(self.instance / file, "# Test instruction")
        self.write(self.software / "prompts/base.txt", "Shared prompt")
        self.add_research_type()

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write(path: Path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(value, str):
            path.write_text(value, encoding="utf-8")
        else:
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")

    def add_research_type(self):
        self.write(self.software / "schemas/configuration/task-type-config/research.schema.json", {
            "type": "object", "additionalProperties": False,
            "required": ["question"],
            "properties": {"question": {"type": "string", "minLength": 1}, "scope": {"type": "string"}},
        })
        self.write(self.instance / "config/task-types/research.json", {
            "schema_version": "2.0.0", "id": "research", "description": "Research task",
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/research.schema.json"},
            "defaults": {}, "overridable_paths": ["/question", "/scope"],
            "processing": {"purpose": "research", "period_requirement": "optional"},
            "default_sources": [], "required_sources": [],
            "instruction": "docs/task-types/research.md", "execution_policy": POLICY,
        })
        self.write(self.instance / "docs/task-types/research.md", "# Research instructions")
        self.write(self.instance / "docs/production-tasks/research.md", "# Production instructions")
        self.write(self.instance / "config/production-tasks/research.json", {
            "schema_version": "1.0.0", "production_task_id": "research",
            "description": "Research production", "enabled": True, "task_type": "research",
            "profiles": [], "settings": {"question": "Research question", "scope": "Global"},
            "inputs": [], "publication_targets": [],
            "instruction": "docs/production-tasks/research.md", "execution": {"mode": "manual"},
            "execution_policy": POLICY,
        })

    def tracking_task(self):
        issued = "2026-12-01T12:00:00+02:00"
        return {
            "schema_version": "2.0.0", "task_class": "tracking",
            "run_id": "20261201-120000-p0200-example-topic-news-report",
            "software_revision": self.software_sha, "instance_revision": self.instance_sha,
            "issued_at": issued, "deadline_at": "2026-12-01T13:00:00+02:00",
            "inputs": [
                {"id": "topic-config", "kind": "topic_config", "repository": "instance", "path": "config/topics/example-topic.json", "revision": self.instance_sha},
                {"id": "source-registry", "kind": "source_registry", "repository": "instance", "path": "data/sources/registry.json", "revision": self.instance_sha},
            ],
            "instructions": [
                {"id": "task-type-guide", "repository": "instance", "path": "docs/task-types/news-report.md", "revision": self.instance_sha},
                {"id": "profile-guide", "repository": "instance", "path": "docs/profiles/general-news.md", "revision": self.instance_sha},
                {"id": "topic-guide", "repository": "instance", "path": "docs/topics/example-topic.md", "revision": self.instance_sha},
            ],
            "resolved_config": {
                "timezone": "Europe/Helsinki", "search_terms": ["Muumit"], "content_scope": "news",
                "execution_policy": POLICY, "publication_targets": [],
            },
            "trigger": {
                "mode": "scheduled", "schedule": "tracking:example-topic:1-day",
                "scheduled_at": "2026-12-01T00:00:00+02:00", "observed_at": issued,
            },
            "tracking_id": self.tracking_id, "topic_id": "example-topic", "task_type": "news-report",
            "period": {"from": "2026-12-01T00:00:00+02:00", "to": None},
            "profiles": [
                {"id": "general-news", "repository": "instance", "path": "config/profiles/general-news.json", "revision": self.instance_sha},
            ],
        }

    def maintenance_task(self):
        issued = "2026-12-01T12:00:00+02:00"
        return {
            "schema_version": "2.0.0", "task_class": "maintenance",
            "run_id": "20261201-120000-p0200-maintenance-integrity-review",
            "software_revision": self.software_sha, "instance_revision": self.instance_sha,
            "issued_at": issued, "deadline_at": "2026-12-01T13:00:00+02:00",
            "inputs": [
                {"id": "source-registry", "kind": "source_registry", "repository": "instance", "path": "data/sources/registry.json", "revision": self.instance_sha},
            ],
            "instructions": [
                {"id": "maintenance-guide", "repository": "instance", "path": "docs/maintenance/integrity-review.md", "revision": self.instance_sha},
            ],
            "resolved_config": {
                "timezone": "Europe/Helsinki", "activity_level": "advisory", "allowed_actions": [],
                "execution_policy": POLICY,
            },
            "trigger": {
                "mode": "manual", "requester_id": "maintainer", "request_id": REQUEST_ID,
                "observed_at": issued,
            },
            "maintenance_task_id": self.maintenance_id,
            "maintenance_type_id": "integrity-review",
            "scope": {"kind": "instance", "targets": []},
        }

    def production_task(self):
        issued = "2026-12-01T14:00:00+02:00"
        return {
            "schema_version": "2.0.0", "task_class": "production",
            "run_id": "20261201-140000-p0200-production-research",
            "software_revision": self.software_sha, "instance_revision": self.instance_sha,
            "issued_at": issued, "deadline_at": "2026-12-01T15:00:00+02:00",
            "inputs": [],
            "instructions": [
                {"id": "research-guide", "repository": "instance", "path": "docs/task-types/research.md", "revision": self.instance_sha},
                {"id": "production-guide", "repository": "instance", "path": "docs/production-tasks/research.md", "revision": self.instance_sha},
            ],
            "resolved_config": {
                "timezone": "Europe/Helsinki", "question": "Research question", "scope": "Global",
                "execution_policy": POLICY, "publication_targets": [],
            },
            "trigger": {
                "mode": "manual", "request_id": PRODUCTION_REQUEST_ID,
                "requester_id": "user-request", "request_reason": "Test production request",
                "observed_at": issued,
            },
            "production_task_id": "research", "task_type": "research",
        }

    def run_for_task(self, task):
        if task["task_class"] == "tracking":
            task_ref = {key: task.get(key) for key in ("tracking_id", "topic_id", "task_type")}
        elif task["task_class"] == "production":
            task_ref = {key: task.get(key) for key in ("production_task_id", "task_type")}
            if "topic_id" in task:
                task_ref["topic_id"] = task.get("topic_id")
        else:
            task_ref = {key: task.get(key) for key in ("maintenance_task_id", "maintenance_type_id", "scope")}
        issued = task["issued_at"]
        return {
            "schema_version": "2.0.0", "task_class": task["task_class"],
            "run_id": task["run_id"], "task_request": {
                "schema_version": "2.0.0", "repository": "instance",
                "path": "data/producer/tehtava.json", "revision": task["instance_revision"],
            },
            "software_revision": task["software_revision"], "instance_revision": task["instance_revision"],
            "issued_at": issued, "deadline_at": task["deadline_at"], "trigger": task["trigger"],
            "task_lifecycle": "pending", "receiver_status": "pending", "producer_status": "not_started",
            "deliveries": [], "validation": {"status": "not_run", "checks": [], "errors": []},
            "artifacts": [], "approval": [], "changes": [], "publications": [],
            "task_ref": task_ref, "last_event_sequence": 2,
            "created_at": issued, "updated_at": issued,
        }

    def validate_task(self, task, delivery=None, run=None, task_path=None):
        trigger = task.get("trigger", {})
        if task["task_class"] == "maintenance":
            self.write(self.instance / "data/maintenance-requests" / f"{REQUEST_ID}.json", {
                "schema_version": "1.0.0", "request_id": REQUEST_ID,
                "maintenance_task_id": self.maintenance_id, "requester_id": "maintainer",
                "requested_at": "2026-12-01T12:00:00+02:00", "reason": "Test request",
            })
        elif task["task_class"] == "production":
            self.write(self.instance / "data/production-requests" / f"{PRODUCTION_REQUEST_ID}.json", {
                "schema_version": "1.0.0", "request_id": PRODUCTION_REQUEST_ID,
                "production_task_id": "research", "requester_id": "user-request",
                "requested_at": "2026-12-01T14:00:00+02:00", "reason": "Test production request",
            })
        path = task_path or self.instance / "data/producer/tehtava.json"
        self.write(path, task)
        delivery_path = None
        run_path = None
        if delivery is not None:
            delivery_path = self.instance / "deliveries/test/delivery.json"
            self.write(delivery_path, delivery)
        if run is None:
            run = self.run_for_task(task)
        run_path = self.instance / "data/producer/runs" / task["run_id"] / "run.json"
        self.write(run_path, run)
        return validate(self.instance, self.software, self.revisions, path, delivery_path, run_path)

    def test_valid_tracking_snapshot_and_open_period(self):
        self.assertEqual(self.validate_task(self.tracking_task()), [])

    def test_valid_v2_maintenance_snapshot(self):
        self.assertEqual(self.validate_task(self.maintenance_task()), [])

    def test_valid_production_one_off_without_topic_profiles_or_period(self):
        self.assertEqual(self.validate_task(self.production_task()), [])

    def test_v2_tracking_requires_period(self):
        task = self.tracking_task()
        del task["period"]
        self.assertTrue(any("period" in error and "required" in error for error in self.validate_task(task)))

    def test_v2_tracking_rejects_legacy_history_field(self):
        task = self.tracking_task()
        task["history"] = {"repository": "instance", "path": "feeds/example-topic/news-report.xml", "revision": self.history_sha}
        self.assertTrue(any("history" in error and "not_applicable" in error for error in self.validate_task(task)))

    def test_task_snapshot_must_match_profile_and_topic_merge(self):
        task = self.tracking_task()
        task["resolved_config"]["content_scope"] = "different"
        self.assertTrue(any("merge_mismatch" in error for error in self.validate_task(task)))

    def test_tracking_instructions_must_include_type_before_topic(self):
        task = self.tracking_task()
        task["instructions"] = [task["instructions"][0], task["instructions"][2], task["instructions"][1]]
        self.assertTrue(any("instruction_order" in error for error in self.validate_task(task)))

    def test_timezone_is_protected_in_snapshot(self):
        task = self.tracking_task()
        task["resolved_config"]["timezone"] = "Europe/London"
        self.assertTrue(any("resolved_config.timezone" in error for error in self.validate_task(task)))

    def test_timezone_offset_must_match_instance_timezone(self):
        task = self.tracking_task()
        task["issued_at"] = "2026-12-01T12:00:00+03:00"
        self.assertTrue(any("timezone_mismatch" in error for error in self.validate_task(task)))

    def test_deadline_must_be_later_than_issued_at(self):
        task = self.tracking_task()
        task["deadline_at"] = task["issued_at"]
        self.assertTrue(any("deadline_at" in error and "time_order" in error for error in self.validate_task(task)))

    def test_run_id_is_reconstructed_from_task_fields(self):
        task = self.tracking_task()
        task["run_id"] = "20261201-120001-p0200-example-topic-news-report"
        self.assertTrue(any("run_id" in error for error in self.validate_task(task)))

    def test_instance_file_reference_revision_must_match_task_snapshot(self):
        task = self.tracking_task()
        task["instructions"][1]["revision"] = self.software_sha
        self.assertTrue(any("instructions[1].revision" in error for error in self.validate_task(task)))

    def test_instance_instruction_reference_revision_must_match_snapshot(self):
        task = self.tracking_task()
        task["instructions"][0]["revision"] = "d" * 40
        self.assertTrue(any("instructions[0].revision" in error for error in self.validate_task(task)))

    def test_v2_input_reference_is_revision_pinned(self):
        task = self.production_task()
        source = self.instance / "data/examples/research-source.json"
        self.write(source, {"example": True})
        task["inputs"] = [{
            "id": "research-source", "kind": "dataset", "repository": "instance",
            "path": "data/examples/research-source.json", "revision": self.instance_sha,
        }]
        self.assertEqual(self.validate_task(task), [])
        task["inputs"][0]["revision"] = "c" * 40
        self.assertTrue(any("inputs[0].revision" in error and "revision_mismatch" in error for error in self.validate_task(task)))

    def test_production_period_requirement_is_enforced(self):
        task = self.production_task()
        path = self.instance / "config/task-types/research.json"
        task_type = json.loads(path.read_text(encoding="utf-8"))
        task_type["processing"]["period_requirement"] = "required"
        self.write(path, task_type)
        self.assertTrue(any("period" in error and "required" in error for error in self.validate_task(task)))

    def test_production_not_used_period_is_rejected(self):
        task = self.production_task()
        path = self.instance / "config/task-types/research.json"
        task_type = json.loads(path.read_text(encoding="utf-8"))
        task_type["processing"]["period_requirement"] = "not_used"
        self.write(path, task_type)
        task["period"] = {"from": "2026-11-24T14:00:00+02:00", "to": None}
        self.assertTrue(any("not_applicable" in error for error in self.validate_task(task)))

    def test_production_scheduled_without_persistent_definition_is_rejected(self):
        task = self.production_task()
        (self.instance / "config/production-tasks/research.json").unlink()
        task["trigger"] = {
            "mode": "scheduled", "schedule": "weekly",
            "scheduled_at": task["issued_at"], "observed_at": task["issued_at"],
        }
        self.assertTrue(any("pysyvää tehtävämääritystä" in error for error in self.validate_task(task)))

    def test_tracking_delivery_resolves_open_period_end(self):
        task = self.tracking_task()
        example_path = Path(__file__).resolve().parents[1] / "schemas/examples/delivery-tracking-v2-example.json"
        delivery = json.loads(example_path.read_text(encoding="utf-8"))
        delivery["run_id"] = task["run_id"]
        delivery["instance_revision"] = task["instance_revision"]
        delivery["task_ref"] = {
            "tracking_id": task["tracking_id"], "topic_id": task["topic_id"],
            "task_type": task["task_type"],
        }
        delivery["artifacts"] = []
        delivery["publication_requests"] = []
        delivery["quality_checks"] = []
        delivery["result"]["started_at"] = task["issued_at"]
        delivery["result"]["completed_at"] = "2026-12-02T09:00:00+02:00"
        delivery["class_result"]["period"] = {
            "from": task["period"]["from"], "to": "2026-12-02T09:00:00+02:00",
        }
        self.assertEqual(self.validate_task(task, delivery=delivery), [])
        delivery["class_result"]["period"]["to"] = None
        self.assertTrue(any("missing_actual_end" in error for error in self.validate_task(task, delivery=delivery)))

    def test_maintenance_delivery_copies_trigger_into_task_ref(self):
        task = self.maintenance_task()
        example_path = Path(__file__).resolve().parents[1] / "schemas/examples/delivery-maintenance-v2-example.json"
        delivery = json.loads(example_path.read_text(encoding="utf-8"))
        delivery["run_id"] = task["run_id"]
        delivery["instance_revision"] = task["instance_revision"]
        delivery["task_ref"] = {
            "maintenance_task_id": task["maintenance_task_id"],
            "maintenance_type_id": task["maintenance_type_id"],
            "scope": task["scope"],
            "trigger": task["trigger"],
        }
        delivery["artifacts"] = []
        delivery["publication_requests"] = []
        delivery["quality_checks"] = []
        delivery["result"]["started_at"] = task["issued_at"]
        delivery["result"]["completed_at"] = "2026-12-01T12:30:00+02:00"
        self.assertEqual(self.validate_task(task, delivery=delivery), [])

    def test_v2_run_must_match_task_ref_and_trigger(self):
        task = self.maintenance_task()
        run = self.run_for_task(task)
        self.assertEqual(self.validate_task(task, run=run), [])
        run["task_ref"]["maintenance_task_id"] = "other"
        self.assertTrue(any("task_ref" in error for error in self.validate_task(task, run=run)))

    def test_v2_request_rejects_wrong_instance_revision(self):
        task = self.tracking_task()
        task["instance_revision"] = "c" * 40
        self.assertTrue(any("instance_revision" in error and "revision_mismatch" in error for error in self.validate_task(task)))

    def test_missing_canonical_task_means_no_active_task(self):
        self.assertEqual(validate(self.instance, self.software, self.revisions), [])

    def test_parallel_task_file_is_rejected(self):
        self.write(self.instance / "data/tehtava-extra.json", self.tracking_task())
        errors = validate(self.instance, self.software, self.revisions)
        self.assertTrue(any("multiple_task_sources" in error for error in errors))

    def test_non_canonical_task_path_is_rejected(self):
        alternative = self.instance / "data/other-task.json"
        self.assertTrue(any("non_canonical_task" in error for error in self.validate_task(self.tracking_task(), task_path=alternative)))

    def test_task_file_in_alternate_directory_is_rejected(self):
        self.write(self.instance / "data/tasks/second.json", self.tracking_task())
        errors = validate(self.instance, self.software, self.revisions)
        self.assertTrue(any("multiple_task_sources" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
