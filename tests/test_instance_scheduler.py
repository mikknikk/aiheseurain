"""Testaa instanssikohtaisen jonotuksen tehtäväpyynnön ja ajohistorian muodostus."""
from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from pathlib import Path

from scripts.instance_scheduler import append_queue_check, process_instance
from scripts.finalize_v2_queue import finalize_main as finalize_v2_main
from scripts.task_queue import schedule_retry, start_scheduled_retry
from scripts.validate_schemas import load_schema_catalog, make_resolver, validate_data

ROOT = Path(__file__).resolve().parents[1]
SOFTWARE_SHA = "a" * 40
INSTANCE_SHA = "b" * 40
NOW = "2026-12-01T12:00:00+02:00"
POLICY = {
    "task": {
        "deadline_seconds": 3600,
        "retry": {"max_attempts": 2, "initial_delay_seconds": 60, "multiplier": 2,
                  "max_delay_seconds": 600, "jitter_percent": 10},
    },
    "receiver": {
        "deadline_seconds": 1800,
        "retry": {"max_attempts": 1, "initial_delay_seconds": 30, "multiplier": 2,
                  "max_delay_seconds": 300, "jitter_percent": 10},
    },
}


class InstanceSchedulerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.archive = self.root / "archive"
        self.archive.mkdir(exist_ok=True)
        for folder in (
            "config/task-types", "config/profiles", "config/topics",
            "config/maintenance-tasks", "config/production-tasks", "data/sources",
            "data/maintenance-requests", "data/production-requests",
            "docs/task-types", "docs/profiles", "docs/topics", "docs/maintenance", "docs/production-tasks",
        ):
            (self.root / folder).mkdir(parents=True, exist_ok=True)
        self.write("config/instance.json", {
            "timezone": "Europe/Helsinki",
            "queue_policy": {"fairness": {"max_consecutive_same_class": 2}, "atomic_write": {"max_conflict_retries": 3}, "check_interval_minutes": 15},
        })
        self.write("data/sources/registry.json", {"schema_version": "1.0.0", "sources": []})
        self.catalog, self.schema_errors = load_schema_catalog()
        self.assertEqual(self.schema_errors, [])

    def tearDown(self):
        self.temp.cleanup()

    def process(self, *args, **kwargs):
        kwargs.setdefault("archive_root", self.archive)
        result = process_instance(*args, **kwargs)
        if result.get("created") and result.get("task_class") in {"tracking", "maintenance"}:
            finalize_v2_main(self.root, "c" * 40, "test/instance")
        return result

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def add_tracking_configuration(self):
        self.write("config/task-types/news-report.json", {
            "schema_version": "2.0.0", "id": "news-report",
            "description": "Test task type",
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/news-report.schema.json"},
            "defaults": {"source_discovery": {"mode": "disabled"}, "source_registry_addition": {"mode": "disabled"}},
            "overridable_paths": ["/search_terms", "/content_scope"],
            "processing": {"purpose": "test", "period_requirement": "required"},
            "default_sources": [], "required_sources": [],
            "execution_policy": POLICY, "instruction": "docs/task-types/news-report.md",
        })
        self.write("config/profiles/general-news.json", {
            "schema_version": "1.0.0", "id": "general-news",
            "task_type": "news-report", "description": "Test profile", "settings": {},
            "instruction": "docs/profiles/general-news.md",
        })
        self.write("config/topics/test-topic.json", {
            "schema_version": "2.0.0", "topic_id": "test-topic",
            "tracking_id": "9c9b8b2e-8a11-4e31-bbf5-9d8b43ed16b7",
            "task_type": "news-report", "enabled": True, "profiles": ["general-news"],
            "interval": {"value": 7, "unit": "day"},
            "initial_due_at": "2026-12-01T09:00:00+02:00",
            "settings": {"search_terms": ["example"]},
            "source_registry": {"repository": "instance", "path": "data/sources/registry.json"},
            "source_selection": {"mode": "inherit", "entries": []},
            "instruction": "docs/topics/test-topic.md",
            "publication_targets": [],
        })
        for path in (
            "docs/task-types/news-report.md", "docs/profiles/general-news.md",
            "docs/topics/test-topic.md",
        ):
            (self.root / path).write_text("# Test instruction\n", encoding="utf-8")

    def add_production_configuration(self, mode="manual"):
        production_id = "lichen-nutrition-research"
        production_policy = POLICY
        self.write("config/task-types/research.json", {
            "schema_version": "2.0.0", "id": "research",
            "description": "Research task type",
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/research.schema.json"},
            "defaults": {}, "overridable_paths": ["/question", "/scope"],
            "processing": {"purpose": "structured_research_and_synthesis", "period_requirement": "optional"},
            "default_sources": [], "required_sources": [],
            "instruction": "docs/task-types/research.md", "execution_policy": POLICY,
        })
        (self.root / "docs/task-types/research.md").write_text("# Research instructions\n", encoding="utf-8")
        (self.root / "docs/production-tasks/research.md").write_text("# Production instructions\n", encoding="utf-8")
        execution = {"mode": mode}
        if mode == "scheduled":
            execution["schedule"] = "0 9 * * *"
        elif mode == "event":
            execution["event_type"] = "run_failed"
        self.write("config/production-tasks/research.json", {
            "schema_version": "1.0.0", "production_task_id": production_id,
            "description": "Test production research", "enabled": True,
            "task_type": "research", "profiles": [],
            "settings": {"question": "Test question", "scope": "Test scope"},
            "inputs": [], "publication_targets": [],
            "instruction": "docs/production-tasks/research.md",
            "execution": execution, "execution_policy": production_policy,
        })
        return production_id

    def assert_schema_valid(self, value, schema_relative):
        schema_path = ROOT / "schemas" / schema_relative
        errors = validate_data(value, schema_path, self.catalog, schema_relative)
        self.assertEqual(errors, [])

    def test_manual_production_request_creates_v2_task_in_main_and_consumes_once(self):
        production_id = self.add_production_configuration()
        request_id = "11111111-1111-4111-8111-111111111111"
        request = {
            "schema_version": "1.0.0", "request_id": request_id,
            "production_task_id": production_id, "requester_id": "human-operator",
            "requested_at": NOW, "reason": "User requested a new research run",
        }
        request_path = self.write(f"data/production-requests/{request_id}.json", request)
        queued_request_id = "22222222-2222-4222-8222-222222222222"
        self.write(f"data/production-requests/{queued_request_id}.json", {
            **request, "request_id": queued_request_id,
        })
        archive = self.root / "archive"
        archive.mkdir(exist_ok=True)
        result = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, archive_root=archive,
        )
        self.assertEqual(result["task_class"], "production")
        task_path = self.root / "data/producer/tehtava.json"
        task = json.loads(task_path.read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["request_id"], request_id)
        self.assertEqual(task["production_task_id"], production_id)
        self.assertTrue((self.root / "data/producer/tehtava.json").exists())
        self.assert_schema_valid(task, "task/task-request-v2.schema.json")
        finalized = finalize_v2_main(self.root, "c" * 40, "test/instance")
        self.assertEqual(finalized, [result["run_id"]])
        run_path = self.root / "data/producer/runs" / result["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(run["task_request"]["revision"], "c" * 40)
        self.assertEqual(run["task_request"]["path"], "data/producer/tehtava.json")
        self.assertEqual(run["trigger"]["request_id"], request_id)
        self.assertTrue((self.root / "data/producer/tehtava.json").is_file())
        self.assertFalse((self.root / "data/producer/active-task.json").exists())
        self.assertEqual(run["producer_status"], "not_started")
        queued_files = list((self.root / "data/producer/tehtavajono").glob("*.json"))
        self.assertEqual(len(queued_files), 1)
        queued = json.loads(queued_files[0].read_text(encoding="utf-8"))
        self.assertEqual(queued["payload"]["trigger"]["request_id"], queued_request_id)
        self.assertEqual(finalize_v2_main(self.root, "c" * 40, "test/instance"), [])
        self.assert_schema_valid(run, "receiver/run-v2.schema.json")
        for line in (run_path.parent / "events.jsonl").read_text(encoding="utf-8").splitlines():
            self.assert_schema_valid(json.loads(line), "receiver/event-v2.schema.json")
        self.assertTrue(request_path.exists())
        second = self.process(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
            archive_root=archive,
        )
        self.assertEqual(second["status"], "active_task_exists")
        self.assertEqual(len(list((self.root / "data/producer/tehtavajono").glob("*.json"))), 1)

    def test_scheduled_production_task_uses_cron_occurrence(self):
        self.add_production_configuration(mode="scheduled")
        archive = self.root / "archive"
        archive.mkdir(exist_ok=True)
        result = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, archive_root=archive,
        )
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        self.assertEqual(result["task_class"], "production")
        self.assertEqual(task["trigger"]["scheduled_at"], "2026-12-01T09:00:00+02:00")

    def test_event_production_task_uses_unconsumed_archive_event(self):
        self.add_production_configuration(mode="event")
        archive = self.root / "archive"
        source_run_id = "20261201-080000-p0200-production-source"
        source_dir = archive / "runs" / source_run_id
        source_dir.mkdir(parents=True)
        (source_dir / "run.json").write_text(json.dumps({
            "schema_version": "2.0.0", "run_id": source_run_id,
            "task_lifecycle": "completed", "issued_at": "2026-12-01T08:00:00+02:00",
        }), encoding="utf-8")
        (source_dir / "events.jsonl").write_text(json.dumps({
            "event_id": "22222222-2222-4222-8222-222222222222",
            "run_id": source_run_id, "event_type": "run_failed",
            "occurred_at": "2026-12-01T08:30:00+02:00",
        }) + "\n", encoding="utf-8")
        result = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, archive_root=archive,
        )
        self.assertEqual(result.get("status"), "task_created", result)
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        self.assertEqual(result["task_class"], "production")
        self.assertEqual(task["trigger"]["event_id"], "22222222-2222-4222-8222-222222222222")

    def test_queue_check_history_is_separate_and_detects_a_missed_interval(self):
        first = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, trigger_type="scheduled",
        )
        self.assertEqual(first["status"], "empty_queue")
        second = self.process(
            self.root, now="2026-12-01T12:16:00+02:00", software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, trigger_type="scheduled",
        )
        self.assertEqual(second["status"], "empty_queue")
        lines = (self.root / "data/queue-checks.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        first_check, second_check = (json.loads(line) for line in lines)
        self.assert_schema_valid(first_check, "receiver/queue-check.schema.json")
        self.assert_schema_valid(second_check, "receiver/queue-check.schema.json")
        self.assertFalse(first_check["gap_detected"])
        self.assertTrue(second_check["gap_detected"])
        self.assertEqual(second_check["last_successful_check_at"], first_check["observed_at"])

    def test_failed_queue_check_is_recorded_separately(self):
        record = append_queue_check(
            self.root, observed_at=NOW, trigger_type="manual", status="failed",
            result="validation_failed", software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, check_interval_minutes=15,
            workflow_run_id="123456789", error="Invalid instance configuration",
        )
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["error"], "Invalid instance configuration")
        lines = (self.root / "data/queue-checks.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assert_schema_valid(json.loads(lines[0]), "receiver/queue-check.schema.json")

    def test_tracking_task_and_run_are_created_as_one_consistent_pair(self):
        self.add_tracking_configuration()
        result = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["status"], "task_created")
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "data/producer/runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["scheduled_at"], "2026-12-01T09:00:00+02:00")
        self.assertEqual(run["task_ref"]["tracking_id"], task["tracking_id"])
        self.assert_schema_valid(task, "task/task-request-v2.schema.json")
        self.assert_schema_valid(run, "receiver/run-v2.schema.json")
        for line in (run_path.parent / "events.jsonl").read_text(encoding="utf-8").splitlines():
            self.assert_schema_valid(json.loads(line), "receiver/event-v2.schema.json")

    def test_next_tracking_period_starts_at_previous_accepted_report_end(self):
        self.add_tracking_configuration()
        first = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA,
        )
        first_task_path = self.root / "data/producer/tehtava.json"
        first_task = json.loads(first_task_path.read_text(encoding="utf-8"))
        self.assertEqual(first_task["period"], {
            "from": "2026-12-01T09:00:00+02:00", "to": None,
        })
        first_run_path = self.root / "data/producer/runs" / first["run_id"] / "run.json"
        first_run = json.loads(first_run_path.read_text(encoding="utf-8"))
        delivery_id = "11111111-1111-4111-8111-111111111111"
        first_run["task_lifecycle"] = "completed"
        first_run["outcome"] = "success"
        first_run["accepted_delivery_id"] = delivery_id
        self.write(first_run_path.relative_to(self.root).as_posix(), first_run)

        archived_run_dir = self.archive / "runs" / first["run_id"]
        archived_run_dir.mkdir(parents=True)
        self.write(f"archive/runs/{first['run_id']}/run.json", first_run)
        (archived_run_dir / "events.jsonl").write_text("", encoding="utf-8")
        delivery = {
            "schema_version": "2.3.0",
            "task_class": "tracking",
            "run_id": first["run_id"],
            "delivery_id": delivery_id,
            "instance_revision": first_run["instance_revision"],
            "task_ref": first_run["task_ref"],
            "class_result": {
                "result_status": "success",
                "period": {
                    "from": "2026-12-01T09:00:00+02:00",
                    "to": "2026-12-08T09:00:00+02:00",
                },
            },
        }
        self.write(f"archive/deliveries/{first['run_id']}/{delivery_id}/delivery.json", delivery)
        first_task_path.unlink()
        for item in (first_run_path, first_run_path.parent / "events.jsonl"):
            if item.exists():
                item.unlink()
        if first_run_path.parent.exists():
            first_run_path.parent.rmdir()

        second = self.process(
            self.root, now="2026-12-08T12:00:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(second["task_class"], "tracking")
        next_task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        self.assertEqual(next_task["period"]["from"], "2026-12-08T09:00:00+02:00")
        self.assertIsNone(next_task["period"]["to"])

    def test_invalid_topic_candidate_is_skipped_and_recorded_without_blocking_valid_topic(self):
        self.add_tracking_configuration()
        valid_path = self.root / "config/topics/test-topic.json"
        invalid_topic = json.loads(valid_path.read_text(encoding="utf-8"))
        invalid_topic["topic_id"] = "invalid-topic"
        invalid_topic["tracking_id"] = "22222222-2222-4222-8222-222222222222"
        invalid_topic["interval"] = {"value": 0, "unit": "century"}
        self.write("config/topics/invalid-topic.json", invalid_topic)

        result = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["status"], "task_created")
        self.assertEqual(result["task_class"], "tracking")
        self.assertEqual(
            result["rejected_candidates"][0]["source_path"],
            "config/topics/invalid-topic.json",
        )
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        self.assertEqual(task["topic_id"], "test-topic")
        checks = (self.root / "data/queue-checks.jsonl").read_text(encoding="utf-8").splitlines()
        check = json.loads(checks[-1])
        self.assert_schema_valid(check, "receiver/queue-check.schema.json")
        self.assertEqual(check["rejected_candidates"][0]["candidate_id"], "invalid-topic")

    def test_retry_schedule_and_start_are_persisted_in_run_and_event_contracts(self):
        self.add_tracking_configuration()
        self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA,
        )
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "data/producer/runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        scheduled = schedule_retry(
            run, task, phase="task", now=NOW, attempt_number=1,
            attempt_id="attempt-1", next_attempt_id="attempt-2",
            error_class="transient", idempotent=True,
            sequence=3, event_id="11111111-1111-4111-8111-111111111111",
        )
        self.assertTrue(scheduled["decision"]["retry"])
        self.assertEqual(scheduled["run"]["retry_state"]["status"], "scheduled")
        self.assert_schema_valid(scheduled["run"], "receiver/run-v2.schema.json")
        self.assert_schema_valid(scheduled["event"], "receiver/event-v2.schema.json")

        started = start_scheduled_retry(
            scheduled["run"], now=scheduled["decision"]["next_attempt_at"],
            sequence=4, event_id="22222222-2222-4222-8222-222222222222",
        )
        self.assertEqual(started["status"], "started")
        self.assertEqual(started["run"]["retry_state"]["status"], "running")
        self.assert_schema_valid(started["run"], "receiver/run-v2.schema.json")
        self.assert_schema_valid(started["event"], "receiver/event-v2.schema.json")

        timed_out = start_scheduled_retry(
            scheduled["run"], now="2026-12-01T13:00:00+02:00",
            sequence=4, event_id="33333333-3333-4333-8333-333333333333",
        )
        self.assertEqual(timed_out["status"], "timed_out")
        self.assertEqual(timed_out["run"]["task_lifecycle"], "expired")
        self.assertEqual(timed_out["event"]["event_type"], "task_expired")
        self.assert_schema_valid(timed_out["run"], "receiver/run-v2.schema.json")
        self.assert_schema_valid(timed_out["event"], "receiver/event-v2.schema.json")

    def test_pending_task_blocks_second_selection(self):
        self.add_tracking_configuration()
        self.process(self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA)
        result = self.process(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["status"], "active_task_exists")

    def test_completed_task_waits_for_terminal_archive_before_queue_release(self):
        self.add_tracking_configuration()
        self.process(self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA)
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "data/producer/runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        run["task_lifecycle"] = "completed"
        self.write(run_path.relative_to(self.root).as_posix(), run)
        result = self.process(
            self.root, now="2026-12-01T12:30:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["status"], "terminal_archive_pending")
        self.assertTrue((self.root / "data/producer/tehtava.json").exists())
        check_lines = (self.root / "data/queue-checks.jsonl").read_text(encoding="utf-8").splitlines()
        self.assert_schema_valid(json.loads(check_lines[-1]), "receiver/queue-check.schema.json")

    def test_scheduled_maintenance_trigger_uses_local_cron_slot_once(self):
        maintenance_id = "daily-review"
        self.write("config/maintenance-tasks/daily-review.json", {
            "schema_version": "1.0.0", "maintenance_task_id": maintenance_id, "maintenance_type_id": "daily-review",
            "enabled": True, "description": "Scheduled test",
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "scheduled", "schedule": "0 9 * * *"},
            "settings": {"activity_level": "advisory", "allowed_actions": []},
            "execution_policy": POLICY, "instruction": "docs/maintenance/integrity-review.md",
        })
        (self.root / "docs/maintenance/integrity-review.md").write_text("# Ylläpito\n", encoding="utf-8")
        result = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["task_class"], "maintenance")
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["scheduled_at"], "2026-12-01T09:00:00+02:00")
        run_path = self.root / "data/producer/runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(run["trigger"]["schedule"], "0 9 * * *")
        self.assert_schema_valid(task, "task/task-request-v2.schema.json")
        self.assert_schema_valid(run, "receiver/run-v2.schema.json")
        run["task_lifecycle"] = "completed"
        self.write(f"data/producer/runs/{task['run_id']}/run.json", run)
        second = self.process(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(second["status"], "terminal_archive_pending")

    def test_event_trigger_uses_one_matching_unconsumed_event(self):
        source_run_id = "20261201-080000-p0200-example-topic-news-report"
        source_run = {
            "schema_version": "2.0.0", "run_id": source_run_id, "task_class": "tracking",
            "issued_at": "2026-12-01T08:00:00+02:00",
        }
        source_dir = self.root / "data/producer/runs" / source_run_id
        self.write(f"data/producer/runs/{source_run_id}/run.json", source_run)
        source_event = {
            "event_id": "44444444-4444-4444-8444-444444444444", "run_id": source_run_id, "sequence": 1,
            "event_type": "run_failed", "occurred_at": "2026-12-01T08:30:00+02:00",
            "actor": {"type": "system"}, "references": {}, "details": {},
        }
        (source_dir / "events.jsonl").write_text(json.dumps(source_event) + "\n", encoding="utf-8")
        maintenance_id = "integrity-review"
        self.write("config/maintenance-tasks/failure-review.json", {
            "schema_version": "1.0.0", "maintenance_task_id": maintenance_id, "maintenance_type_id": "failure-review",
            "enabled": True, "description": "Event test",
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "event", "event_type": "run_failed"},
            "settings": {"activity_level": "advisory", "allowed_actions": []},
            "execution_policy": POLICY, "instruction": "docs/maintenance/integrity-review.md",
        })
        (self.root / "docs/maintenance/integrity-review.md").write_text("# Ylläpito\n", encoding="utf-8")
        result = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["task_class"], "maintenance")
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "data/producer/runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["event_id"], "44444444-4444-4444-8444-444444444444")
        self.assertEqual(run["trigger"]["event_id"], "44444444-4444-4444-8444-444444444444")
        self.assert_schema_valid(task, "task/task-request-v2.schema.json")
        self.assert_schema_valid(run, "receiver/run-v2.schema.json")
        run["task_lifecycle"] = "completed"
        self.write(f"data/producer/runs/{task['run_id']}/run.json", run)
        second = self.process(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(second["status"], "terminal_archive_pending")

    def test_expired_task_waits_for_terminal_archive_before_queue_release(self):
        self.add_tracking_configuration()
        self.process(self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA)
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "data/producer/runs" / task["run_id"] / "run.json"
        result = self.process(
            self.root, now="2026-12-01T13:00:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "terminal_archive_pending")
        self.assertEqual(run["task_lifecycle"], "expired")
        self.assertEqual(run["outcome"], "timed_out")
        self.assertEqual(run["receiver_status"], "timed_out")
        self.assertTrue((self.root / "data/producer/tehtava.json").exists())
        event_lines = (run_path.parent / "events.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(event_lines[-1])["event_type"], "task_expired")

    def test_manual_request_is_consumed_and_preserved(self):
        maintenance_id = "integrity-review"
        request_id = "11111111-1111-4111-8111-111111111111"
        self.write("config/maintenance-tasks/integrity-review.json", {
            "schema_version": "1.0.0", "maintenance_task_id": maintenance_id, "maintenance_type_id": "integrity-review",
            "enabled": True, "description": "Manual test",
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "manual"},
            "settings": {"activity_level": "advisory", "allowed_actions": []},
            "execution_policy": POLICY, "instruction": "docs/maintenance/integrity-review.md",
        })
        (self.root / "docs/maintenance/integrity-review.md").write_text("# Ylläpito\n", encoding="utf-8")
        request = {
            "schema_version": "1.0.0", "request_id": request_id,
            "maintenance_task_id": maintenance_id, "requester_id": "maintainer",
            "requested_at": NOW, "reason": "Pyydetty tarkistus",
        }
        request_path = self.write(f"data/maintenance-requests/{request_id}.json", request)
        result = self.process(
            self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["task_class"], "maintenance")
        task = json.loads((self.root / "data/producer/tehtava.json").read_text(encoding="utf-8"))
        run = json.loads((self.root / "data/producer/runs" / task["run_id"] / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["request_id"], request_id)
        self.assertEqual(run["trigger"]["request_id"], request_id)
        self.assertTrue(request_path.exists())
        self.assert_schema_valid(task, "task/task-request-v2.schema.json")
        self.assert_schema_valid(run, "receiver/run-v2.schema.json")
        run["task_lifecycle"] = "completed"
        self.write(f"data/producer/runs/{task['run_id']}/run.json", run)
        second = self.process(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(second["status"], "terminal_archive_pending")
        self.assertTrue(request_path.exists())


if __name__ == "__main__":
    unittest.main()
