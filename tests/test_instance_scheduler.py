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

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def add_tracking_configuration(self):
        self.write("config/task-types/news-report.json", {
            "schema_version": "1.0.0", "id": "news-report",
            "description": "Test task type",
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/news-report.schema.json"},
            "defaults": {"source_discovery": {"mode": "disabled"}, "source_registry_addition": {"mode": "disabled"}},
            "overridable_paths": ["/search_terms", "/content_scope"],
            "processing": {"purpose": "test", "period_required": True},
            "reporting": {"language": "fi", "delivery_format": "rss_item"},
            "default_sources": [], "required_sources": [],
            "execution_policy": POLICY, "instruction": "docs/task-types/news-report.md",
        })
        self.write("config/profiles/general-news.json", {
            "schema_version": "1.0.0", "id": "general-news",
            "task_type": "news-report", "description": "Test profile", "settings": {},
            "instruction": "docs/profiles/general-news.md",
        })
        self.write("config/topics/test-topic.json", {
            "schema_version": "1.0.0", "topic_id": "test-topic", "tracking_id": "9c9b8b2e-8a11-4e31-bbf5-9d8b43ed16b7",
            "task_type": "news-report", "enabled": True, "profiles": ["general-news"],
            "interval": {"value": 7, "unit": "day"},
            "initial_due_at": "2026-12-01T09:00:00+02:00",
            "settings": {"search_terms": ["example"]},
            "source_registry": {"repository": "instance", "path": "data/sources/registry.json"},
            "source_selection": {"mode": "inherit", "entries": []},
            "instruction": "docs/topics/test-topic.md",
        })
        for path in (
            "docs/task-types/news-report.md", "docs/profiles/general-news.md",
            "docs/topics/test-topic.md",
        ):
            (self.root / path).write_text("# Test instruction\n", encoding="utf-8")

    def add_production_configuration(self, mode="manual"):
        production_id = "lichen-nutrition-research"
        production_policy = {
            "task": {
                **POLICY["task"],
                "claim_lease_seconds": 300,
                "heartbeat_interval_seconds": 60,
                "max_claim_attempts": 2,
            },
            "receiver": POLICY["receiver"],
        }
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
        archive = self.root / "archive"
        archive.mkdir()
        result = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, archive_root=archive,
        )
        self.assertEqual(result["task_class"], "production")
        task_path = self.root / "data/producer/tasks" / result["run_id"] / "task.json"
        task = json.loads(task_path.read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["request_id"], request_id)
        self.assertEqual(task["production_task_id"], production_id)
        self.assertFalse((self.root / "data/tehtava.json").exists())
        self.assert_schema_valid(task, "task/task-request-v2.schema.json")
        finalized = finalize_v2_main(self.root, "c" * 40, "test/instance")
        self.assertEqual(finalized, [result["run_id"]])
        run_path = self.root / "data/producer/runs" / result["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(run["task_request"]["revision"], "c" * 40)
        self.assertEqual(run["task_request"]["path"], "data/producer/tasks/" + result["run_id"] + "/task.json")
        self.assertEqual(run["trigger"]["request_id"], request_id)
        manifest = json.loads((self.root / "data/producer/active-task.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["run_id"], result["run_id"])
        self.assertEqual(manifest["readiness"], "ready")
        self.assertEqual(manifest["task_snapshot"]["revision"], "c" * 40)
        self.assertEqual(manifest["producer_prompt"]["version"], "2.0.7")
        self.assertEqual(finalize_v2_main(self.root, "c" * 40, "test/instance"), [])
        self.assert_schema_valid(run, "receiver/run-v2.schema.json")
        for line in (run_path.parent / "events.jsonl").read_text(encoding="utf-8").splitlines():
            self.assert_schema_valid(json.loads(line), "receiver/event-v2.schema.json")
        self.assertTrue(request_path.exists())
        second = process_instance(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
            archive_root=archive,
        )
        self.assertEqual(second["status"], "active_task_exists")

    def test_expired_v2_production_run_blocks_next_task_until_archive(self):
        production_id = self.add_production_configuration()
        archive = self.root / "archive"
        archive.mkdir()
        first_id = "11111111-1111-4111-8111-111111111111"
        self.write(f"data/production-requests/{first_id}.json", {
            "schema_version": "1.0.0", "request_id": first_id,
            "production_task_id": production_id, "requester_id": "human-operator",
            "requested_at": NOW, "reason": "First queued run",
        })
        first = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, archive_root=archive,
        )
        finalize_v2_main(self.root, "c" * 40, "test/instance")
        from scripts.v2_producer_claim import apply_operation
        apply_operation(
            self.root, operation="claim", owner_id="chatgpt-producer",
            claim_id="33333333-3333-4333-8333-333333333333", now="2026-12-01T12:59:30+02:00",
        )
        second_id = "22222222-2222-4222-8222-222222222222"
        self.write(f"data/production-requests/{second_id}.json", {
            "schema_version": "1.0.0", "request_id": second_id,
            "production_task_id": production_id, "requester_id": "human-operator",
            "requested_at": "2026-12-01T13:00:01+02:00", "reason": "Second queued run",
        })
        second = process_instance(
            self.root, now="2026-12-01T13:00:01+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
            archive_root=archive,
        )
        self.assertEqual(second["status"], "terminal_archive_pending")
        self.assertFalse(second["created"])
        first_run_path = self.root / "data/producer/runs" / first["run_id"] / "run.json"
        first_run = json.loads(first_run_path.read_text(encoding="utf-8"))
        self.assertEqual(first_run["task_lifecycle"], "expired")
        self.assertEqual(first_run["outcome"], "timed_out")
        self.assertEqual(first_run["producer_status"], "failed")
        self.assertEqual(first_run["producer_claim"]["status"], "expired")
        events = [json.loads(line) for line in (first_run_path.parent / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([event["event_type"] for event in events[-2:]], ["producer_lease_expired", "task_expired"])
        self.assertEqual(first_run["last_event_sequence"], events[-1]["sequence"])
        from scripts.archive_terminal_v2_run import terminal_blocker
        self.assertIsNone(terminal_blocker(first_run))

    def test_scheduled_production_task_uses_cron_occurrence(self):
        self.add_production_configuration(mode="scheduled")
        archive = self.root / "archive"
        archive.mkdir()
        result = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, archive_root=archive,
        )
        task = json.loads((self.root / "data/producer/tasks" / result["run_id"] / "task.json").read_text(encoding="utf-8"))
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
        result = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, archive_root=archive,
        )
        self.assertEqual(result.get("status"), "task_created", result)
        task = json.loads((self.root / "data/producer/tasks" / result["run_id"] / "task.json").read_text(encoding="utf-8"))
        self.assertEqual(result["task_class"], "production")
        self.assertEqual(task["trigger"]["event_id"], "22222222-2222-4222-8222-222222222222")

    def test_queue_check_history_is_separate_and_detects_a_missed_interval(self):
        first = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA, trigger_type="scheduled",
        )
        self.assertEqual(first["status"], "empty_queue")
        second = process_instance(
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
        result = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["status"], "task_created")
        task = json.loads((self.root / "data/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(task["scheduled_due_at"], "2026-12-01T09:00:00+02:00")
        self.assertEqual(run["task"]["tracking_id"], task["tracking_id"])
        self.assert_schema_valid(task, "task/task-request.schema.json")
        self.assert_schema_valid(run, "receiver/run.schema.json")
        for line in (run_path.parent / "events.jsonl").read_text(encoding="utf-8").splitlines():
            self.assert_schema_valid(json.loads(line), "receiver/event.schema.json")

    def test_invalid_topic_candidate_is_skipped_and_recorded_without_blocking_valid_topic(self):
        self.add_tracking_configuration()
        valid_path = self.root / "config/topics/test-topic.json"
        invalid_topic = json.loads(valid_path.read_text(encoding="utf-8"))
        invalid_topic["topic_id"] = "invalid-topic"
        invalid_topic["tracking_id"] = "22222222-2222-4222-8222-222222222222"
        invalid_topic["interval"] = {"value": 0, "unit": "century"}
        self.write("config/topics/invalid-topic.json", invalid_topic)

        result = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["status"], "task_created")
        self.assertEqual(result["task_class"], "tracking")
        self.assertEqual(
            result["rejected_candidates"][0]["source_path"],
            "config/topics/invalid-topic.json",
        )
        task = json.loads((self.root / "data/tehtava.json").read_text(encoding="utf-8"))
        self.assertEqual(task["topic_id"], "test-topic")
        checks = (self.root / "data/queue-checks.jsonl").read_text(encoding="utf-8").splitlines()
        check = json.loads(checks[-1])
        self.assert_schema_valid(check, "receiver/queue-check.schema.json")
        self.assertEqual(check["rejected_candidates"][0]["candidate_id"], "invalid-topic")

    def test_retry_schedule_and_start_are_persisted_in_run_and_event_contracts(self):
        self.add_tracking_configuration()
        process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA,
            instance_revision=INSTANCE_SHA,
        )
        task = json.loads((self.root / "data/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        scheduled = schedule_retry(
            run, task, phase="task", now=NOW, attempt_number=1,
            attempt_id="attempt-1", next_attempt_id="attempt-2",
            error_class="transient", idempotent=True,
            sequence=3, event_id="retry-scheduled-1",
        )
        self.assertTrue(scheduled["decision"]["retry"])
        self.assertEqual(scheduled["run"]["retry_state"]["status"], "scheduled")
        self.assert_schema_valid(scheduled["run"], "receiver/run.schema.json")
        self.assert_schema_valid(scheduled["event"], "receiver/event.schema.json")

        started = start_scheduled_retry(
            scheduled["run"], now=scheduled["decision"]["next_attempt_at"],
            sequence=4, event_id="retry-started-1",
        )
        self.assertEqual(started["status"], "started")
        self.assertEqual(started["run"]["retry_state"]["status"], "running")
        self.assert_schema_valid(started["run"], "receiver/run.schema.json")
        self.assert_schema_valid(started["event"], "receiver/event.schema.json")

        timed_out = start_scheduled_retry(
            scheduled["run"], now="2026-12-01T13:00:00+02:00",
            sequence=4, event_id="retry-expired-1",
        )
        self.assertEqual(timed_out["status"], "timed_out")
        self.assertEqual(timed_out["run"]["task_lifecycle"], "expired")
        self.assertEqual(timed_out["event"]["event_type"], "task_expired")
        self.assert_schema_valid(timed_out["run"], "receiver/run.schema.json")
        self.assert_schema_valid(timed_out["event"], "receiver/event.schema.json")

    def test_pending_task_blocks_second_selection(self):
        self.add_tracking_configuration()
        process_instance(self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA)
        result = process_instance(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["status"], "active_task_exists")

    def test_completed_slot_is_not_queued_twice_and_active_file_is_released(self):
        self.add_tracking_configuration()
        process_instance(self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA)
        task = json.loads((self.root / "data/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        run["task_lifecycle"] = "completed"
        self.write(run_path.relative_to(self.root).as_posix(), run)
        result = process_instance(
            self.root, now="2026-12-01T12:30:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["status"], "empty_queue")
        self.assertFalse((self.root / "data/tehtava.json").exists())

    def test_scheduled_maintenance_trigger_uses_local_cron_slot_once(self):
        maintenance_id = "daily-review"
        legacy_id = "debd8b95-6f9c-4c39-8f20-8c4f4e3e3a9d"
        self.write("config/maintenance-tasks/daily-review.json", {
            "schema_version": "1.0.0", "maintenance_task_id": maintenance_id, "legacy_ids": [legacy_id], "maintenance_type_id": "daily-review",
            "enabled": True, "description": "Scheduled test",
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "scheduled", "schedule": "0 9 * * *"},
            "settings": {"activity_level": "advisory", "allowed_actions": []},
            "execution_policy": POLICY, "instruction": "docs/maintenance/integrity-review.md",
        })
        (self.root / "docs/maintenance/integrity-review.md").write_text("# Ylläpito\n", encoding="utf-8")
        result = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["task_class"], "maintenance")
        task = json.loads((self.root / "data/tehtava.json").read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["scheduled_at"], "2026-12-01T09:00:00+02:00")
        run_path = self.root / "runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(run["trigger_consumption"]["schedule"], "0 9 * * *")
        self.assert_schema_valid(task, "task/task-request.schema.json")
        self.assert_schema_valid(run, "receiver/run.schema.json")
        run["task_lifecycle"] = "completed"
        self.write(f"runs/{task['run_id']}/run.json", run)
        second = process_instance(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(second["status"], "empty_queue")

    def test_event_trigger_uses_one_matching_unconsumed_event(self):
        source_run_id = "20261201-080000-p0200-example-topic-news-report"
        source_run = {
            "run_id": source_run_id, "task_class": "tracking",
            "issued_at": "2026-12-01T08:00:00+02:00",
        }
        source_dir = self.root / "runs" / source_run_id
        self.write(f"runs/{source_run_id}/run.json", source_run)
        source_event = {
            "event_id": "source-event-1", "run_id": source_run_id, "sequence": 1,
            "event_type": "run_failed", "occurred_at": "2026-12-01T08:30:00+02:00",
            "actor": {"type": "system"}, "references": {}, "details": {},
        }
        (source_dir / "events.jsonl").write_text(json.dumps(source_event) + "\n", encoding="utf-8")
        maintenance_id = "integrity-review"
        legacy_id = "debd8b95-6f9c-4c39-8f20-8c4f4e3e3a9d"
        self.write("config/maintenance-tasks/failure-review.json", {
            "schema_version": "1.0.0", "maintenance_task_id": maintenance_id, "legacy_ids": [legacy_id], "maintenance_type_id": "failure-review",
            "enabled": True, "description": "Event test",
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "event", "event_type": "run_failed"},
            "settings": {"activity_level": "advisory", "allowed_actions": []},
            "execution_policy": POLICY, "instruction": "docs/maintenance/integrity-review.md",
        })
        (self.root / "docs/maintenance/integrity-review.md").write_text("# Ylläpito\n", encoding="utf-8")
        result = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["task_class"], "maintenance")
        task = json.loads((self.root / "data/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "runs" / task["run_id"] / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["event_id"], "source-event-1")
        self.assertEqual(run["trigger_consumption"]["event_id"], "source-event-1")
        self.assert_schema_valid(task, "task/task-request.schema.json")
        self.assert_schema_valid(run, "receiver/run.schema.json")
        run["task_lifecycle"] = "completed"
        self.write(f"runs/{task['run_id']}/run.json", run)
        second = process_instance(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(second["status"], "empty_queue")

    def test_expired_active_task_is_closed_and_releases_queue_slot(self):
        self.add_tracking_configuration()
        process_instance(self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA)
        task = json.loads((self.root / "data/tehtava.json").read_text(encoding="utf-8"))
        run_path = self.root / "runs" / task["run_id"] / "run.json"
        result = process_instance(
            self.root, now="2026-12-01T13:00:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "empty_queue")
        self.assertEqual(run["task_lifecycle"], "expired")
        self.assertEqual(run["outcome"], "timed_out")
        self.assertEqual(run["receiver_status"], "timed_out")
        self.assertFalse((self.root / "data/tehtava.json").exists())
        event_lines = (run_path.parent / "events.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(event_lines[-1])["event_type"], "task_expired")

    def test_manual_request_is_consumed_and_preserved(self):
        maintenance_id = "integrity-review"
        legacy_id = "debd8b95-6f9c-4c39-8f20-8c4f4e3e3a9d"
        request_id = "11111111-1111-4111-8111-111111111111"
        self.write("config/maintenance-tasks/integrity-review.json", {
            "schema_version": "1.0.0", "maintenance_task_id": maintenance_id, "legacy_ids": [legacy_id], "maintenance_type_id": "integrity-review",
            "enabled": True, "description": "Manual test",
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "manual"},
            "settings": {"activity_level": "advisory", "allowed_actions": []},
            "execution_policy": POLICY, "instruction": "docs/maintenance/integrity-review.md",
        })
        (self.root / "docs/maintenance/integrity-review.md").write_text("# Ylläpito\n", encoding="utf-8")
        request = {
            "schema_version": "1.0.0", "request_id": request_id,
            "maintenance_task_id": legacy_id, "requester_id": "maintainer",
            "requested_at": NOW, "reason": "Pyydetty tarkistus",
        }
        request_path = self.write(f"data/maintenance-requests/{request_id}.json", request)
        result = process_instance(
            self.root, now=NOW, software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(result["task_class"], "maintenance")
        task = json.loads((self.root / "data/tehtava.json").read_text(encoding="utf-8"))
        run = json.loads((self.root / "runs" / task["run_id"] / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(task["trigger"]["request_id"], request_id)
        self.assertEqual(run["trigger_consumption"]["request_id"], request_id)
        self.assertTrue(request_path.exists())
        self.assert_schema_valid(task, "task/task-request.schema.json")
        self.assert_schema_valid(run, "receiver/run.schema.json")
        run["task_lifecycle"] = "completed"
        self.write(f"runs/{task['run_id']}/run.json", run)
        second = process_instance(
            self.root, now="2026-12-01T12:15:00+02:00",
            software_revision=SOFTWARE_SHA, instance_revision=INSTANCE_SHA,
        )
        self.assertEqual(second["status"], "empty_queue")
        self.assertTrue(request_path.exists())


if __name__ == "__main__":
    unittest.main()
