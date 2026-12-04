from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.v2_operational_store import OperationalStoreError, persist_main_run_state


class V2OperationalStoreTests(unittest.TestCase):
    def test_run_and_events_are_updated_only_for_the_active_task_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id = "producer-run-1"
            task_path = root / "data/producer/tehtava.json"
            task_path.parent.mkdir(parents=True)
            task_path.write_text(json.dumps({"schema_version": "2.0.0", "run_id": run_id}), encoding="utf-8")
            run = {"run_id": run_id, "updated_at": "2026-12-03T20:10:00+02:00", "last_event_sequence": 1}
            events = [{
                "event_id": "11111111-1111-4111-8111-111111111111",
                "run_id": run_id,
                "sequence": 1,
                "event_type": "delivery_received",
                "occurred_at": "2026-12-03T20:10:00+02:00",
            }]
            persist_main_run_state(root, run, events)
            run_path = root / "data/producer/runs" / run_id / "run.json"
            events_path = root / "data/producer/runs" / run_id / "events.jsonl"
            self.assertEqual(json.loads(run_path.read_text())["updated_at"], run["updated_at"])
            self.assertEqual(len(events_path.read_text(encoding="utf-8").splitlines()), 1)
            self.assertFalse((root / "data/producer/active-task.json").exists())

    def test_mismatched_active_task_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            task_path = root / "data/producer/tehtava.json"
            task_path.parent.mkdir(parents=True)
            task_path.write_text(json.dumps({"run_id": "other-run"}), encoding="utf-8")
            run = {"run_id": "producer-run-1", "updated_at": "2026-12-03T20:10:00+02:00", "last_event_sequence": 0}
            with self.assertRaises(OperationalStoreError):
                persist_main_run_state(root, run, [])

    def test_missing_active_task_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run = {"run_id": "producer-run-1", "updated_at": "2026-12-03T20:10:00+02:00", "last_event_sequence": 0}
            with self.assertRaises(OperationalStoreError):
                persist_main_run_state(root, run, [])


if __name__ == "__main__":
    unittest.main()
