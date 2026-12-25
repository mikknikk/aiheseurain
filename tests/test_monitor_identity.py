"""Regression tests for independent monitor identities."""
import os
import sys
import unittest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
os.environ.setdefault("GITHUB_WORKSPACE", str(Path(__file__).resolve().parents[1]))
import update_task_queue as queue
import process_inbox_delivery as delivery


class MonitorIdentityTests(unittest.TestCase):
    def task(self, monitor, profile):
        return {"monitor_id": monitor, "topic_id": "uutiset",
                "task_type_id": "news-report", "profiles": [profile],
                "period_start": "2026-12-25T12:00:00+02:00"}

    def test_persistent_monitor_registry_matches_live_queue(self):
        import json
        registry_path = Path(__file__).resolve().parents[1] / "tasks" / "monitors.json"
        with registry_path.open(encoding="utf-8") as handle:
            registry = queue.validate_monitor_registry(json.load(handle))

        current_path = registry_path.parent / "current-task.json"
        queue_path = registry_path.parent / "task-queue.json"
        with current_path.open(encoding="utf-8") as handle:
            current = json.load(handle)
        with queue_path.open(encoding="utf-8") as handle:
            queued = json.load(handle)

        queue.validate_task_against_registry(current, registry)
        for task in queued:
            queue.validate_task_against_registry(task, registry)

    def test_monitor_registry_rejects_duplicate_or_invalid_definitions(self):
        definition = {
            "monitor_id": "uutiset-aasia", "topic_id": "uutiset",
            "task_type_id": "news-report", "display_name": "Uutiset – Aasia",
            "profiles": ["aasia"], "active": True,
        }
        registry = {"schema_version": 1, "monitors": [definition, dict(definition)]}
        with self.assertRaisesRegex(ValueError, "Duplicate monitor_id"):
            queue.validate_monitor_registry(registry)

        registry = {"schema_version": 1, "monitors": [dict(definition, active="yes")]}
        with self.assertRaisesRegex(ValueError, "boolean active"):
            queue.validate_monitor_registry(registry)

    def test_task_must_match_registered_monitor_definition(self):
        definition = {
            "monitor_id": "uutiset-aasia", "topic_id": "uutiset",
            "task_type_id": "news-report", "display_name": "Uutiset – Aasia",
            "profiles": ["aasia"], "active": True,
        }
        registry = queue.validate_monitor_registry({
            "schema_version": 1, "monitors": [definition]
        })
        task = self.task("uutiset-aasia", "aasia")
        queue.validate_task_against_registry(task, registry)

        wrong_profile = dict(task, profiles=["eurooppa"])
        with self.assertRaisesRegex(ValueError, "profiles"):
            queue.validate_task_against_registry(wrong_profile, registry)

        inactive = queue.validate_monitor_registry({
            "schema_version": 1, "monitors": [dict(definition, active=False)]
        })
        with self.assertRaisesRegex(ValueError, "inactive monitor"):
            queue.validate_task_against_registry(task, inactive)

    def test_reconcile_queue_preserves_running_snapshot_and_periods(self):
        current = queue.activate_task(queue.validate_task(self.task("uutiset-aasia", "old")))
        queued = dict(self.task("uutiset-eurooppa", "old"), period_start="2026-12-24T12:00:00+02:00")
        def definition(mid, profile, active=True):
            return {"monitor_id": mid, "topic_id": "uutiset", "task_type_id": "news-report",
                    "display_name": mid, "profiles": [profile], "active": active}
        registry = queue.validate_monitor_registry({"schema_version": 1, "monitors": [
            definition("uutiset-aasia", "new", False),
            definition("uutiset-eurooppa", "new"),
            definition("uutiset-afrikka", "afrikka"),
        ]})
        result = queue.reconcile_monitor_queue(current, [queued], registry)
        self.assertEqual(current["profiles"], ["old"])
        self.assertEqual(result[0]["profiles"], ["new"])
        self.assertEqual(result[0]["period_start"], queued["period_start"])
        self.assertEqual(result[1]["monitor_id"], "uutiset-afrikka")
        self.assertIsNone(result[1]["period_start"])
        self.assertEqual(queued["profiles"], ["old"])

    def test_reconcile_removes_inactive_queued_monitor(self):
        current = queue.activate_task(queue.validate_task(self.task("uutiset-aasia", "aasia")))
        queued = self.task("uutiset-eurooppa", "eurooppa")
        registry = queue.validate_monitor_registry({"schema_version": 1, "monitors": [
            dict(current, display_name="Aasia", active=True),
            dict(queued, display_name="Eurooppa", active=False),
        ]})
        self.assertEqual(queue.reconcile_monitor_queue(current, [queued], registry), [])

    def test_paused_monitor_resumes_its_own_period(self):
        current = queue.activate_task(queue.validate_task(self.task("uutiset-aasia", "aasia")))
        paused = dict(self.task("uutiset-eurooppa", "eurooppa"), period_start="2026-12-24T12:00:00+02:00")
        registry = queue.validate_monitor_registry({"schema_version": 1, "monitors": [
            dict(current, display_name="Aasia", active=True),
            dict(paused, display_name="Eurooppa", active=False),
        ]})
        self.assertEqual(queue.reconcile_monitor_queue(current, [paused], registry), [])
        registry["uutiset-eurooppa"]["active"] = True
        resumed = queue.reconcile_monitor_queue(current, [], registry)
        self.assertEqual(resumed[0]["period_start"], paused["period_start"])

    def test_running_snapshot_keeps_old_profiles_until_next_cycle(self):
        current = queue.activate_task(queue.validate_task(self.task("uutiset-aasia", "old")))
        registry = queue.validate_monitor_registry({"schema_version": 1, "monitors": [
            dict(current, profiles=["new"], display_name="Aasia", active=True),
        ]})
        self.assertEqual(queue.reconcile_monitor_queue(current, [], registry), [])
        self.assertEqual(current["profiles"], ["old"])
        publication_time = datetime.fromisoformat("2026-12-25T18:00:00+02:00")
        next_task = queue.prepare_next_monitor_task(current, {}, publication_time)
        next_task["profiles"] = list(registry[current["monitor_id"]]["profiles"])
        self.assertEqual(next_task["profiles"], ["new"])
        self.assertEqual(next_task["monitor_id"], current["monitor_id"])
        self.assertEqual(current["profiles"], ["old"])

    def test_independent_monitors(self):
        a = queue.validate_task(self.task("uutiset-aasia", "aasia"))
        b = queue.validate_task(self.task("uutiset-eurooppa", "eurooppa"))
        self.assertNotEqual(a["monitor_id"], b["monitor_id"])
        self.assertEqual(a["topic_id"], b["topic_id"])
        a["profiles"] = ["uusi-profiili"]
        self.assertEqual(a["monitor_id"], "uutiset-aasia")

    def test_archived_identity_checks_both_monitor_fields(self):
        current = queue.validate_task(self.task("uutiset-aasia", "aasia"))
        publication = {"monitor_id": "uutiset-aasia", "topic_id": "uutiset",
                       "task_type_id": "news-report"}
        metadata = {"monitor_id": "uutiset-aasia", "topic_id": "uutiset",
                    "task_type_id": "news-report"}

        queue.validate_archived_identity(current, publication, metadata)

        wrong_publication = dict(publication, monitor_id="uutiset-eurooppa")
        with self.assertRaisesRegex(ValueError, "Publication monitor_id"):
            queue.validate_archived_identity(current, wrong_publication, metadata)

        wrong_metadata = dict(metadata, monitor_id="uutiset-eurooppa")
        with self.assertRaisesRegex(ValueError, "Task metadata monitor_id"):
            queue.validate_archived_identity(current, publication, wrong_metadata)

    def test_active_delivery_must_match_monitor_identity(self):
        active = queue.activate_task(queue.validate_task(self.task("uutiset-aasia", "aasia")))
        snapshot = dict(active)
        delivery.validate_active_task_snapshot(active, snapshot)

        wrong_monitor = dict(snapshot, monitor_id="uutiset-eurooppa")
        with self.assertRaisesRegex(ValueError, "monitor_id"):
            delivery.validate_active_task_snapshot(active, wrong_monitor)

        wrong_period = dict(snapshot, period_start="2026-12-24T12:00:00+02:00")
        with self.assertRaisesRegex(ValueError, "period_start"):
            delivery.validate_active_task_snapshot(active, wrong_period)

        wrong_profiles = dict(snapshot, profiles=["toinen-profiili"])
        with self.assertRaisesRegex(ValueError, "profiles"):
            delivery.validate_active_task_snapshot(active, wrong_profiles)

    def test_legacy_task(self):
        task = self.task("unused", "aasia")
        del task["monitor_id"]
        self.assertEqual(queue.validate_task(task)["monitor_id"], "uutiset_news-report_aasia")

    def test_invalid_monitor(self):
        for value in ("Aasia", "a--b", "a b", "../a"):
            with self.assertRaises(ValueError):
                queue.validate_task(self.task(value, "aasia"))

    def test_monitor_periods_advance_independently(self):
        publication_time = datetime.fromisoformat("2026-12-25T18:00:00+02:00")
        asia = queue.validate_task(self.task("uutiset-aasia", "aasia"))
        europe = queue.validate_task(self.task("uutiset-eurooppa", "eurooppa"))

        next_asia = queue.prepare_next_monitor_task(
            asia, {"period_end": "2026-12-25T16:00:00+02:00"}, publication_time
        )
        next_europe = queue.prepare_next_monitor_task(
            europe, {"period_end": "2026-12-25T17:30:00+02:00"}, publication_time
        )

        self.assertEqual(next_asia["monitor_id"], "uutiset-aasia")
        self.assertEqual(next_europe["monitor_id"], "uutiset-eurooppa")
        self.assertEqual(next_asia["period_start"], "2026-12-25T16:00:00+02:00")
        self.assertEqual(next_europe["period_start"], "2026-12-25T17:30:00+02:00")
        self.assertNotEqual(next_asia["period_start"], next_europe["period_start"])

    def test_legacy_completed_history_is_backfilled_without_guessing(self):
        history = [
            {"task_id": "uutiset_news-report_old", "topic_id": "uutiset",
             "task_type_id": "news-report"},
            {"task_id": "legacy-incomplete"},
            {"task_id": "already-set", "topic_id": "uutiset",
             "task_type_id": "news-report", "monitor_id": "uutiset-eurooppa"},
        ]

        normalized = queue.normalize_completed_history(history)

        self.assertEqual(normalized[0]["monitor_id"], "uutiset_news-report")
        self.assertNotIn("monitor_id", normalized[1])
        self.assertEqual(normalized[2]["monitor_id"], "uutiset-eurooppa")

    def test_outstanding_monitors_must_be_unique(self):
        current = queue.activate_task(queue.validate_task(self.task("uutiset-aasia", "aasia")))
        queued = self.task("uutiset-eurooppa", "eurooppa")
        queue.validate_monitor_set(current, [queued])

        with self.assertRaisesRegex(ValueError, "Duplicate outstanding monitor_id"):
            queue.validate_monitor_set(current, [self.task("uutiset-aasia", "toinen")])

        with self.assertRaisesRegex(ValueError, "Duplicate outstanding monitor_id"):
            queue.validate_monitor_set(current, [
                self.task("uutiset-eurooppa", "eurooppa"),
                self.task("uutiset-eurooppa", "toinen"),
            ])

    def test_legacy_monitor_ids_are_checked_for_duplicates(self):
        current = queue.activate_task(queue.validate_task(self.task("unused", "aasia")))
        current["monitor_id"] = "uutiset_news-report_eurooppa"
        legacy = self.task("unused", "eurooppa")
        del legacy["monitor_id"]
        with self.assertRaisesRegex(ValueError, "Duplicate outstanding monitor_id"):
            queue.validate_monitor_set(current, [legacy])

    def test_task_ids_use_helsinki_time_and_are_unique(self):
        task = queue.validate_task(self.task("uutiset-aasia", "aasia"))
        first = queue.activate_task(task)
        second = queue.activate_task(task)
        self.assertTrue(first["task_id"].startswith("uutiset-aasia--"))
        self.assertNotEqual(first["task_id"], second["task_id"])
        self.assertIn(first["activated_at"][-6:].replace(":", ""), first["task_id"])


if __name__ == "__main__":
    unittest.main()
