from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from scripts.v2_producer_claim import apply_operation


class ProducerClaimTests(unittest.TestCase):
    def fixture(self, root: Path):
        run_id = "producer-claim-run"
        task = {
            "run_id": run_id,
            "resolved_config": {
                "execution_policy": {
                    "task": {
                        "claim_lease_seconds": 900,
                        "heartbeat_interval_seconds": 300,
                        "max_claim_attempts": 3,
                    }
                }
            },
        }
        run = json.loads((Path(__file__).resolve().parents[1] / "schemas/examples/run-production-v2-example.json").read_text())
        run["run_id"] = run_id
        run["task_request"]["path"] = f"data/producer/tasks/{run_id}/task.json"
        run["task_request"]["revision"] = "a" * 40
        run["task_lifecycle"] = "pending"
        run.pop("completed_at", None)
        run.pop("outcome", None)
        run.pop("accepted_delivery_id", None)
        run["producer_status"] = "not_started"
        run["receiver_status"] = "pending"
        run["last_event_sequence"] = 0
        run["deliveries"] = []
        run["artifacts"] = []
        run["approval"] = []
        run["changes"] = []
        run["publications"] = []
        run["validation"] = {"status": "not_run", "checks": [], "errors": []}
        task_bytes = json.dumps(task, ensure_ascii=False, indent=2).encode()
        run_bytes = (json.dumps(run, ensure_ascii=False, indent=2) + "\n").encode()
        task_path = root / "data/producer/tasks" / run_id / "task.json"
        run_path = root / "data/producer/runs" / run_id / "run.json"
        events_path = root / "data/producer/runs" / run_id / "events.jsonl"
        task_path.parent.mkdir(parents=True)
        run_path.parent.mkdir(parents=True)
        task_path.write_bytes(task_bytes)
        run_path.write_bytes(run_bytes)
        events_path.write_bytes(b"")
        (root / "data/producer").mkdir(parents=True, exist_ok=True)
        manifest = {
            "schema_version": "1.0.0",
            "status": "active",
            "readiness": "ready",
            "blockers": [],
            "updated_at": run["updated_at"],
            "instance_repository": "mikknikk/aiheseuranta",
            "task_class": "production",
            "run_id": run_id,
            "task_snapshot": {
                "repository": "instance",
                "branch": "main",
                "path": f"data/producer/tasks/{run_id}/task.json",
                "revision": "a" * 40,
                "sha256": hashlib.sha256(task_bytes).hexdigest(),
            },
            "run": {
                "repository": "instance",
                "branch": "main",
                "path": f"data/producer/runs/{run_id}/run.json",
                "sha256": hashlib.sha256(run_bytes).hexdigest(),
            },
            "producer_prompt": {
                "prompt_id": "aiheseurain-general-producer",
                "version": "2.0.7",
                "repository": "software",
                "path": "prompts/producer/aiheseurain-general-producer/v2.0.7.txt",
                "revision": "b" * 40,
                "sha256": "c" * 64,
            },
        }
        (root / "data/producer/active-task.json").write_text(json.dumps(manifest), encoding="utf-8")
        return run_id

    def test_claim_busy_heartbeat_and_complete_update_manifest_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id = self.fixture(root)
            claim_id = str(uuid.uuid4())
            claimed = apply_operation(
                root, operation="claim", owner_id="chatgpt-producer",
                claim_id=claim_id, now="2026-12-03T20:00:00+02:00",
            )
            self.assertEqual(claimed["status"], "claimed")
            busy = apply_operation(
                root, operation="claim", owner_id="another-execution",
                claim_id=str(uuid.uuid4()), now="2026-12-03T20:01:00+02:00",
            )
            self.assertEqual(busy["status"], "busy")
            heartbeat = apply_operation(
                root, operation="heartbeat", owner_id="chatgpt-producer",
                claim_id=claim_id, now="2026-12-03T20:05:00+02:00",
            )
            self.assertEqual(heartbeat["status"], "heartbeat")
            completed = apply_operation(
                root, operation="complete", owner_id="chatgpt-producer",
                claim_id=claim_id, now="2026-12-03T20:06:00+02:00",
                producer_result="failed",
            )
            self.assertEqual(completed["status"], "failed")
            saved_run = json.loads((root / "data/producer/runs" / run_id / "run.json").read_text())
            manifest = json.loads((root / "data/producer/active-task.json").read_text())
            self.assertEqual(saved_run["producer_status"], "failed")
            self.assertEqual(saved_run["producer_claim"]["status"], "failed")
            self.assertEqual(saved_run["task_lifecycle"], "failed")
            self.assertEqual(saved_run["last_event_sequence"], 3)
            self.assertEqual(
                manifest["run"]["sha256"],
                hashlib.sha256((root / "data/producer/runs" / run_id / "run.json").read_bytes()).hexdigest(),
            )

    def test_expired_lease_can_be_reclaimed_with_new_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id = self.fixture(root)
            first_id = str(uuid.uuid4())
            apply_operation(
                root, operation="claim", owner_id="chatgpt-producer",
                claim_id=first_id, now="2026-12-03T20:00:00+02:00",
            )
            second_id = str(uuid.uuid4())
            recovered = apply_operation(
                root, operation="claim", owner_id="chatgpt-producer",
                claim_id=second_id, now="2026-12-03T20:20:00+02:00",
            )
            self.assertEqual(recovered["status"], "claimed")
            self.assertEqual(recovered["attempt"], 2)
            events = (root / "data/producer/runs" / run_id / "events.jsonl").read_text().splitlines()
            self.assertEqual(json.loads(events[1])["event_type"], "producer_lease_expired")
            self.assertEqual(json.loads(events[2])["event_type"], "producer_claim_recovered")

    def test_wrong_owner_cannot_heartbeat_and_expired_lease_is_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id = self.fixture(root)
            claim_id = str(uuid.uuid4())
            apply_operation(
                root, operation="claim", owner_id="chatgpt-producer",
                claim_id=claim_id, now="2026-12-03T20:00:00+02:00",
            )
            mismatch = apply_operation(
                root, operation="heartbeat", owner_id="other-owner",
                claim_id=claim_id, now="2026-12-03T20:01:00+02:00",
            )
            self.assertEqual(mismatch["status"], "claim_owner_mismatch")
            expired = apply_operation(
                root, operation="heartbeat", owner_id="chatgpt-producer",
                claim_id=claim_id, now="2026-12-03T20:16:00+02:00",
            )
            self.assertEqual(expired["status"], "lease_expired")
            saved_run = json.loads((root / "data/producer/runs" / run_id / "run.json").read_text())
            self.assertEqual(saved_run["producer_claim"]["status"], "expired")

    def test_terminal_task_cannot_be_claimed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id = self.fixture(root)
            run_path = root / "data/producer/runs" / run_id / "run.json"
            run = json.loads(run_path.read_text())
            run["task_lifecycle"] = "completed"
            run["last_event_sequence"] = 0
            run_path.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            manifest_path = root / "data/producer/active-task.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["run"]["sha256"] = hashlib.sha256(run_path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            result = apply_operation(
                root, operation="claim", owner_id="chatgpt-producer",
                now="2026-12-03T20:00:00+02:00",
            )
            self.assertEqual(result["status"], "task_terminal")


if __name__ == "__main__":
    unittest.main()
