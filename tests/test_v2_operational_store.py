from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.v2_operational_store import OperationalStoreError, persist_main_run_state


class V2OperationalStoreTests(unittest.TestCase):
    def manifest(self, run_id: str) -> dict:
        return {
            "schema_version": "1.0.0",
            "status": "active",
            "readiness": "ready",
            "blockers": [],
            "updated_at": "2026-12-03T20:00:00+02:00",
            "instance_repository": "mikknikk/aiheseuranta",
            "task_class": "production",
            "run_id": run_id,
            "task_snapshot": {
                "repository": "instance",
                "branch": "main",
                "path": f"data/producer/tasks/{run_id}/task.json",
                "revision": "a" * 40,
                "sha256": "b" * 64,
            },
            "run": {
                "repository": "instance",
                "branch": "main",
                "path": f"data/producer/runs/{run_id}/run.json",
                "sha256": "c" * 64,
            },
            "producer_prompt": {
                "prompt_id": "aiheseurain-general-producer",
                "version": "2.0.6",
                "repository": "software",
                "path": "prompts/producer/aiheseurain-general-producer/v2.0.6.txt",
                "revision": "d" * 40,
                "sha256": "e" * 64,
            },
        }

    def test_run_event_and_manifest_digest_are_updated_together(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id = "producer-run-1"
            (root / "data/producer").mkdir(parents=True)
            (root / "data/producer/active-task.json").write_text(
                json.dumps(self.manifest(run_id)), encoding="utf-8"
            )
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
            manifest_path = root / "data/producer/active-task.json"
            saved_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(saved_manifest["updated_at"], run["updated_at"])
            self.assertEqual(saved_manifest["run"]["sha256"], hashlib.sha256(run_path.read_bytes()).hexdigest())
            self.assertEqual(len(events_path.read_text(encoding="utf-8").splitlines()), 1)

    def test_mismatched_active_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "data/producer").mkdir(parents=True)
            (root / "data/producer/active-task.json").write_text(
                json.dumps(self.manifest("other-run")), encoding="utf-8"
            )
            run = {"run_id": "producer-run-1", "updated_at": "2026-12-03T20:10:00+02:00", "last_event_sequence": 0}
            with self.assertRaises(OperationalStoreError):
                persist_main_run_state(root, run, [])


if __name__ == "__main__":
    unittest.main()
