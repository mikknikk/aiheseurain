"""Testaa tehtäväpyynnön snapshotit, aikaleimat ja revisioidut viittaukset."""

from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from pathlib import Path

from scripts.validate_instance_functional import validate


class TaskRequestFunctionalTests(unittest.TestCase):
    """Varmista, että tehtäväpyyntö vastaa instanssin lukittuja määrityksiä."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.instance = self.root / "instance"
        self.software = self.root / "software"
        for folder in (
            "config/task-types", "config/topics", "config/profiles",
            "config/maintenance-tasks", "config/production-tasks", "data/sources", "docs/task-types",
            "docs/topics", "docs/maintenance", "docs/production-tasks",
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
            "timezone": "Europe/Helsinki", "queue_policy": {"fairness": {"max_consecutive_same_class": 2}, "atomic_write": {"max_conflict_retries": 3}, "check_interval_minutes": 15},
        })
        self.write(self.instance / "data/sources/registry.json", {"sources": []})
        self.write(self.instance / "config/task-types/news-report.json", {
            "id": "news-report",
            "defaults": {"search_terms": [], "content_scope": "news"},
            "config_schema": {
                "repository": "software",
                "path": "schemas/configuration/task-type-config/news-report.schema.json",
            },
            "overridable_paths": [],
            "instruction": "docs/task-types/news-report.md", "execution_policy": {"task":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":600,"jitter_percent":10}},"receiver":{"deadline_seconds":1800,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":300,"jitter_percent":10}}},
        })
        self.write(self.software / "schemas/configuration/task-type-config/news-report.schema.json", {
            "type": "object",
            "properties": {
                "search_terms": {"type": "array", "items": {"type": "string"}},
                "content_scope": {"type": "string"},
            },
            "additionalProperties": False,
        })
        self.write(self.instance / "docs/task-types/news-report.md", "# Tehtävätyyppi")
        self.write(self.instance / "docs/topics/example-topic.md", "# Aihe")
        self.write(self.instance / "docs/maintenance/integrity-review.md", "# Ylläpito")
        self.write(self.software / "prompts/base.txt", "Esimerkkiohje")

        self.write(self.instance / "config/topics/example-topic.json", {
            "topic_id": "example-topic",
            "tracking_id": self.tracking_id, "initial_due_at": "2026-12-01T12:00:00+02:00",
            "task_type": "news-report",
            "profiles": [],
            "settings": {},
            "source_registry": {"repository": "instance", "path": "data/sources/registry.json"},
            "source_selection": {"mode": "inherit", "entries": []},
            "instruction": "docs/topics/example-topic.md",
        })
        self.write(self.instance / "config/maintenance-tasks/integrity-review.json", {
            "maintenance_task_id": self.maintenance_id,
            "maintenance_type_id": "integrity-review",
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "manual"},
            "settings": {"activity_level": "advisory", "allowed_actions": []},
            "instruction": "docs/maintenance/integrity-review.md", "execution_policy": {"task":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":600,"jitter_percent":10}},"receiver":{"deadline_seconds":1800,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":300,"jitter_percent":10}}},
        })

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write(path: Path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(value, str):
            path.write_text(value, encoding="utf-8")
        else:
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")

    def tracking_task(self):
        return {
            "schema_version": "1.0.0",
            "task_class": "tracking",
            "run_id": "20261201-120000-p0200-example-topic-news-report",
            "software_revision": self.software_sha,
            "instance_revision": self.instance_sha,
            "issued_at": "2026-12-01T12:00:00+02:00",
            "deadline_at": "2026-12-01T13:00:00+02:00",
            "inputs": [],
            "instructions": [
                {"id": "base-prompt", "repository": "software", "path": "prompts/base.txt", "revision": self.software_sha},
                {"id": "task-type-guide", "repository": "instance", "path": "docs/task-types/news-report.md", "revision": self.instance_sha},
                {"id": "topic-guide", "repository": "instance", "path": "docs/topics/example-topic.md", "revision": self.instance_sha},
            ],
            "resolved_config": {
                "timezone": "Europe/Helsinki",
                "search_terms": [],
                "content_scope": "news", "execution_policy": {"task":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":600,"jitter_percent":10}},"receiver":{"deadline_seconds":1800,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":300,"jitter_percent":10}}},
            },
            "tracking_id": self.tracking_id,
            "topic_id": "example-topic",
            "task_type": "news-report",
            "period": {"from": "2026-11-30T12:00:00+02:00", "to": None},
            "history": {
                "repository": "instance",
                "path": "feeds/example-topic/news-report.xml",
                "revision": self.history_sha,
            },
            "profiles": [],
            "scheduled_due_at": "2026-12-01T12:00:00+02:00",
        }

    def maintenance_task(self):
        return {
            "schema_version": "1.0.0",
            "task_class": "maintenance",
            "run_id": "20261201-120000-p0200-maintenance-" + self.maintenance_id,
            "software_revision": self.software_sha,
            "instance_revision": self.instance_sha,
            "issued_at": "2026-12-01T12:00:00+02:00",
            "deadline_at": "2026-12-01T13:00:00+02:00",
            "inputs": [],
            "instructions": [
                {"id": "maintenance-guide", "repository": "instance", "path": "docs/maintenance/integrity-review.md", "revision": self.instance_sha},
            ],
            "resolved_config": {
                "timezone": "Europe/Helsinki",
                "activity_level": "advisory",
                "allowed_actions": [], "execution_policy": {"task":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":600,"jitter_percent":10}},"receiver":{"deadline_seconds":1800,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":300,"jitter_percent":10}}},
            },
            "maintenance_task_id": self.maintenance_id,
            "maintenance_type_id": "integrity-review",
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "manual", "requester_id": "maintainer", "request_id": "11111111-1111-4111-8111-111111111111", "observed_at": "2026-12-01T12:00:00+02:00"},
        }

    def validate_task(self, task):
        if task["task_class"] == "maintenance":
            self.write(self.instance / "data/maintenance-requests/11111111-1111-4111-8111-111111111111.json", {
                "schema_version": "1.0.0", "request_id": "11111111-1111-4111-8111-111111111111",
                "maintenance_task_id": self.maintenance_id, "requester_id": "maintainer",
                "requested_at": "2026-12-01T12:00:00+02:00", "reason": "Testipyyntö",
            })
        self.write(self.instance / "data/tehtava.json", task)
        if task.get("schema_version") == "2.0.0":
            return validate(self.instance, self.software, self.revisions)
        run = {
            "schema_version": "1.0.0", "run_id": task["run_id"],
            "task_class": task["task_class"], "software_revision": task["software_revision"],
            "instance_revision": task["instance_revision"], "issued_at": task["issued_at"],
            "deadline_at": task["deadline_at"], "task_lifecycle": "pending",
            "receiver_status": "pending", "validation": {"status": "not_run", "checks": []},
            "publication": {"status": "not_required"},
            "created_at": task["issued_at"], "updated_at": task["issued_at"],
            "task": (
                {key: task[key] for key in ("tracking_id", "topic_id", "task_type")}
                if task["task_class"] == "tracking"
                else {key: task[key] for key in ("maintenance_task_id", "maintenance_type_id", "scope")}
            ),
        }
        if task["task_class"] == "tracking":
            run["scheduled_due_at"] = task["scheduled_due_at"]
        else:
            trigger = task["trigger"]
            consumed = {"mode": trigger["mode"], "observed_at": trigger["observed_at"]}
            if trigger["mode"] == "manual":
                consumed["request_id"] = trigger["request_id"]
            elif trigger["mode"] == "event":
                for field in ("event_id", "event_type", "source_run_id"):
                    consumed[field] = trigger[field]
            else:
                consumed["schedule"] = trigger["schedule"]
                consumed["scheduled_at"] = trigger["scheduled_at"]
            run["trigger_consumption"] = consumed
        self.write(self.instance / "runs" / task["run_id"] / "run.json", run)
        return validate(self.instance, self.software, self.revisions)


    def add_research_type(self):
        policy = {
            "task": {"deadline_seconds": 3600, "retry": {"max_attempts": 1, "initial_delay_seconds": 60, "multiplier": 2, "max_delay_seconds": 600, "jitter_percent": 10}},
            "receiver": {"deadline_seconds": 1800, "retry": {"max_attempts": 1, "initial_delay_seconds": 30, "multiplier": 2, "max_delay_seconds": 300, "jitter_percent": 10}},
        }
        self.write(self.instance / "config/task-types/research.json", {
            "schema_version": "2.0.0", "id": "research", "description": "Yleinen tutkimustehtävä",
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/research.schema.json"},
            "defaults": {}, "overridable_paths": ["/question", "/scope"],
            "processing": {"purpose": "research", "period_requirement": "optional"},
            "default_sources": [], "required_sources": [],
            "instruction": "docs/task-types/research.md", "execution_policy": policy,
        })
        self.write(self.software / "schemas/configuration/task-type-config/research.schema.json", {
            "type": "object", "additionalProperties": False,
            "properties": {"question": {"type": "string", "minLength": 1}, "scope": {"type": "string"}},
            "required": ["question"],
        })
        self.write(self.instance / "docs/task-types/research.md", "# Tutkimustehtävä")
        return policy

    def production_task_v2(self):
        policy = self.add_research_type()
        production_id = "example-research"
        issued = "2026-12-01T14:00:00+02:00"
        return {
            "schema_version": "2.0.0", "task_class": "production",
            "run_id": f"20261201-140000-p0200-production-{production_id}",
            "software_revision": self.software_sha, "instance_revision": self.instance_sha,
            "issued_at": issued, "deadline_at": "2026-12-01T15:00:00+02:00",
            "inputs": [],
            "instructions": [
                {"id": "research-guide", "repository": "instance", "path": "docs/task-types/research.md", "revision": self.instance_sha},
            ],
            "resolved_config": {"timezone": "Europe/Helsinki", "question": "Tutki valittua aihetta.", "execution_policy": policy},
            "trigger": {"mode": "manual", "request_id": "4b5c6d7e-8f90-4a12-8b34-5c6d7e8f9012", "requester_id": "user-request", "request_reason": "Testi manuaalisesta production-pyynnöstä", "observed_at": issued},
            "production_task_id": production_id, "task_type": "research",
        }

    def add_persistent_production_definition(self, task):
        policy = json.loads((self.instance / "config/task-types/research.json").read_text(encoding="utf-8"))["execution_policy"]
        production_id = task["production_task_id"]
        target = {
            "id": "lichen-html", "format": "html", "enabled": True,
            "settings": {
                "title": "Jäkälien käyttö ravintona",
                "description": "Tutkimus jäkälien ravintokäytöstä.",
                "language": "fi",
            },
        }
        guide = "docs/production-tasks/lichen-nutrition-research.md"
        self.write(self.instance / guide, "# Jäkälätutkimuksen tuotanto-ohje")
        self.write(self.instance / "config/production-tasks/lichen-nutrition-research.json", {
            "schema_version": "1.0.0",
            "production_task_id": production_id,
            "description": "Kertaluonteinen tutkimus jäkälien käytöstä ravintona.",
            "enabled": True,
            "task_type": "research",
            "profiles": [],
            "settings": {"question": "Tutki jäkälien käyttöä ihmisravintona.", "scope": "Kattava ajaton tutkimus."},
            "inputs": [],
            "publication_targets": [target],
            "instruction": guide,
            "execution": {"mode": "manual"},
            "execution_policy": policy,
        })
        request_id = task["trigger"]["request_id"]
        self.write(self.instance / "data/production-requests" / f"{request_id}.json", {
            "schema_version": "1.0.0",
            "request_id": request_id,
            "production_task_id": production_id,
            "requester_id": task["trigger"]["requester_id"],
            "requested_at": task["issued_at"],
            "reason": "Testi manuaalisesta production-pyynnöstä",
        })
        task["resolved_config"]["question"] = "Tutki jäkälien käyttöä ihmisravintona."
        task["resolved_config"]["scope"] = "Kattava ajaton tutkimus."
        task["resolved_config"]["publication_targets"] = [target]
        task["instructions"].append({
            "id": "production-guide", "repository": "instance",
            "path": guide, "revision": self.instance_sha,
        })

    def test_production_publication_targets_are_in_locked_snapshot(self):
        task = self.production_task_v2()
        self.add_persistent_production_definition(task)
        self.assertEqual(self.validate_task(task), [])

    def test_production_publication_target_mismatch_is_rejected(self):
        task = self.production_task_v2()
        self.add_persistent_production_definition(task)
        task["resolved_config"]["publication_targets"][0]["enabled"] = False
        self.assertTrue(any("merge_mismatch" in error for error in self.validate_task(task)))

    def test_production_publication_target_settings_mismatch_is_rejected(self):
        task = self.production_task_v2()
        self.add_persistent_production_definition(task)
        task["resolved_config"]["publication_targets"][0]["settings"]["language"] = "en"
        self.assertTrue(any("merge_mismatch" in error for error in self.validate_task(task)))

    def tracking_task_v2(self):
        policy = self.add_research_type()
        tracking_id = "5b2e4a77-1d80-4c1b-a7c2-9f4b11b6e111"
        self.write(self.instance / "docs/topics/example-topic-v2.md", "# Aihe v2")
        self.write(self.instance / "config/topics/example-topic-v2.json", {
            "schema_version": "2.0.0", "topic_id": "example-topic-v2", "tracking_id": tracking_id,
            "task_type": "research", "enabled": True, "profiles": [],
            "interval": {"value": 7, "unit": "day"}, "settings": {"question": "Seuraa tutkimusaihetta"},
            "source_registry": {"repository": "instance", "path": "data/sources/registry.json"},
            "source_selection": {"mode": "inherit", "entries": []},
            "instruction": "docs/topics/example-topic-v2.md",
            "initial_due_at": "2026-12-01T14:00:00+02:00", "publication_targets": [],
        })
        issued = "2026-12-01T14:00:03+02:00"
        return {
            "schema_version": "2.0.0", "task_class": "tracking",
            "run_id": "20261201-140003-p0200-example-topic-v2-research",
            "software_revision": self.software_sha, "instance_revision": self.instance_sha,
            "issued_at": issued, "deadline_at": "2026-12-01T15:00:00+02:00",
            "inputs": [],
            "instructions": [
                {"id": "research-guide", "repository": "instance", "path": "docs/task-types/research.md", "revision": self.instance_sha},
                {"id": "topic-guide", "repository": "instance", "path": "docs/topics/example-topic-v2.md", "revision": self.instance_sha},
            ],
            "resolved_config": {"timezone": "Europe/Helsinki", "question": "Seuraa tutkimusaihetta", "execution_policy": policy, "publication_targets": []},
            "trigger": {"mode": "scheduled", "schedule": "example-topic-v2-weekly", "scheduled_at": "2026-12-01T14:00:00+02:00", "observed_at": issued},
            "tracking_id": tracking_id, "topic_id": "example-topic-v2", "task_type": "research",
            "period": {"from": "2026-11-24T14:00:00+02:00", "to": None}, "profiles": [],
        }

    def test_tracking_publication_targets_are_in_locked_snapshot(self):
        task = self.tracking_task_v2()
        self.assertEqual(self.validate_task(task), [])

    def test_tracking_publication_target_mismatch_is_rejected(self):
        task = self.tracking_task_v2()
        task["resolved_config"]["publication_targets"] = [{
            "id": "unconfigured-target", "format": "html", "enabled": True, "settings": {},
        }]
        self.assertTrue(any("merge_mismatch" in error for error in self.validate_task(task)))

    def maintenance_task_v2(self):
        task = self.maintenance_task()
        task["schema_version"] = "2.0.0"
        return task


    def test_v2_production_rejects_v1_task_type(self):
        task = self.production_task_v2()
        path = self.instance / "config/task-types/research.json"
        task_type = json.loads(path.read_text(encoding="utf-8"))
        task_type["schema_version"] = "1.0.0"
        self.write(path, task_type)
        self.assertTrue(any("versiota 2.0.0" in error for error in self.validate_task(task)))

    def test_v2_request_rejects_wrong_instance_revision(self):
        task = self.production_task_v2()
        task["instance_revision"] = "c" * 40
        self.assertTrue(any("instance_revision" in error and "revision_mismatch" in error for error in self.validate_task(task)))

    def test_v2_input_reference_is_revision_pinned(self):
        task = self.production_task_v2()
        source = self.instance / "data/examples/research-source.json"
        self.write(source, {"example": True})
        task["inputs"] = [{
            "id": "research-source", "kind": "dataset", "repository": "instance",
            "path": "data/examples/research-source.json", "revision": self.instance_sha,
        }]
        self.assertEqual(self.validate_task(task), [])
        task["inputs"][0]["revision"] = "c" * 40
        self.assertTrue(any("inputs[0].revision" in error and "revision_mismatch" in error for error in self.validate_task(task)))

    def test_valid_production_one_off_without_topic_profiles_or_period(self):
        task = self.production_task_v2()
        self.assertEqual(self.validate_task(task), [])

    def test_production_period_requirement_is_enforced(self):
        task = self.production_task_v2()
        path = self.instance / "config/task-types/research.json"
        task_type = json.loads(path.read_text(encoding="utf-8"))
        task_type["processing"]["period_requirement"] = "required"
        self.write(path, task_type)
        self.assertTrue(any("period" in error and "edellyttää aikaväliä" in error for error in self.validate_task(task)))

    def test_production_not_used_period_is_rejected(self):
        task = self.production_task_v2()
        path = self.instance / "config/task-types/research.json"
        task_type = json.loads(path.read_text(encoding="utf-8"))
        task_type["processing"]["period_requirement"] = "not_used"
        self.write(path, task_type)
        task["period"] = {"from": "2026-11-24T14:00:00+02:00", "to": None}
        self.assertTrue(any("not_applicable" in error for error in self.validate_task(task)))

    def test_production_scheduled_without_persistent_definition_is_rejected(self):
        task = self.production_task_v2()
        task["trigger"] = {"mode": "scheduled", "schedule": "weekly", "scheduled_at": task["issued_at"], "observed_at": task["issued_at"]}
        self.assertTrue(any("pysyvää tehtävämääritystä" in error for error in self.validate_task(task)))

    def test_valid_v2_tracking_without_rss_history(self):
        task = self.tracking_task_v2()
        self.assertEqual(self.validate_task(task), [])
        self.assertNotIn("history", task)

    def test_v2_tracking_requires_period(self):
        task = self.tracking_task_v2()
        del task["period"]
        self.assertTrue(any("period" in error and "required" in error for error in self.validate_task(task)))

    def test_v2_tracking_rejects_legacy_history_field(self):
        task = self.tracking_task_v2()
        task["history"] = {"repository": "instance", "path": "feeds/example-topic-v2/research.xml", "revision": self.history_sha}
        self.assertTrue(any("history" in error and "not_applicable" in error for error in self.validate_task(task)))

    def test_valid_v2_maintenance_snapshot(self):
        task = self.maintenance_task_v2()
        self.assertEqual(self.validate_task(task), [])

    def test_valid_tracking_snapshot_and_open_period(self):
        self.assertEqual(self.validate_task(self.tracking_task()), [])

    def test_valid_maintenance_snapshot(self):
        self.assertEqual(self.validate_task(self.maintenance_task()), [])

    def test_tracking_instructions_must_include_type_before_topic(self):
        task = self.tracking_task()
        task["instructions"] = [task["instructions"][0], task["instructions"][2], task["instructions"][1]]
        errors = self.validate_task(task)
        self.assertTrue(any("instruction_order" in error for error in errors))

    def test_timezone_is_protected_in_snapshot(self):
        task = self.tracking_task()
        task["resolved_config"]["timezone"] = "Europe/London"
        self.assertTrue(any("resolved_config.timezone" in error for error in self.validate_task(task)))

    def test_task_type_settings_must_match_snapshot(self):
        task = self.tracking_task()
        task["resolved_config"]["content_scope"] = "different"
        self.assertTrue(any("merge_mismatch" in error for error in self.validate_task(task)))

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

    def test_history_revision_is_independent_but_path_is_fixed(self):
        task = self.tracking_task()
        task["history"]["path"] = "feeds/other-topic/news-report.xml"
        errors = self.validate_task(task)
        self.assertTrue(any("history_reference" in error for error in errors))
        task = self.tracking_task()
        task["history"]["revision"] = "main"
        self.assertTrue(any("history.revision" in error for error in self.validate_task(task)))

    def test_software_file_reference_revision_is_informational(self):
        task = self.tracking_task()
        task["instructions"][0]["revision"] = "d" * 40
        self.assertFalse(any("instructions[0].revision" in error for error in self.validate_task(task)))

    def test_instance_file_reference_revision_must_match_task_snapshot(self):
        task = self.tracking_task()
        task["instructions"][1]["revision"] = self.software_sha
        self.assertTrue(any("instructions[1].revision" in error for error in self.validate_task(task)))

    def test_missing_canonical_task_means_no_active_task(self):
        self.assertEqual(validate(self.instance, self.software, self.revisions), [])

    def test_parallel_task_file_is_rejected(self):
        self.write(self.instance / "data/tehtava-extra.json", self.tracking_task())
        errors = validate(self.instance, self.software, self.revisions)
        self.assertTrue(any("multiple_task_sources" in error for error in errors))

    def test_non_canonical_task_path_is_rejected(self):
        alternative = self.instance / "data/other-task.json"
        self.write(alternative, self.tracking_task())
        errors = validate(self.instance, self.software, self.revisions, task_path=alternative)
        self.assertTrue(any("non_canonical_task" in error for error in errors))

    def test_task_file_in_alternate_directory_is_rejected(self):
        self.write(self.instance / "data/tasks/second.json", self.tracking_task())
        errors = validate(self.instance, self.software, self.revisions)
        self.assertTrue(any("multiple_task_sources" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
