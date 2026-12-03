from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import uuid
from pathlib import Path

from scripts.process_v2_claim_request import process_pending_requests, process_request


class ProcessClaimRequestTests(unittest.TestCase):
    def fixture(self, root: Path):
        run_id = "claim-request-run"
        task = {
            "run_id": run_id,
            "resolved_config": {"execution_policy": {"task": {
                "claim_lease_seconds": 900,
                "heartbeat_interval_seconds": 300,
                "max_claim_attempts": 3,
            }}},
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
        task_bytes = (json.dumps(task, ensure_ascii=False, indent=2) + "\n").encode()
        run_bytes = (json.dumps(run, ensure_ascii=False, indent=2) + "\n").encode()
        task_path = root / "data/producer/tasks" / run_id / "task.json"
        run_path = root / "data/producer/runs" / run_id / "run.json"
        task_path.parent.mkdir(parents=True)
        run_path.parent.mkdir(parents=True)
        task_path.write_bytes(task_bytes)
        run_path.write_bytes(run_bytes)
        (root / "data/producer/runs" / run_id / "events.jsonl").write_text("", encoding="utf-8")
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
                "repository": "instance", "branch": "main",
                "path": f"data/producer/tasks/{run_id}/task.json",
                "revision": "a" * 40, "sha256": hashlib.sha256(task_bytes).hexdigest(),
            },
            "run": {
                "repository": "instance", "branch": "main",
                "path": f"data/producer/runs/{run_id}/run.json",
                "sha256": hashlib.sha256(run_bytes).hexdigest(),
            },
            "producer_prompt": {
                "prompt_id": "aiheseurain-general-producer", "version": "2.0.7",
                "repository": "software",
                "path": "prompts/producer/aiheseurain-general-producer/v2.0.7.txt",
                "revision": "b" * 40, "sha256": "c" * 64,
            },
        }
        (root / "data/producer/active-task.json").write_text(json.dumps(manifest), encoding="utf-8")
        requests = root / "data/producer/claim-requests"
        requests.mkdir(parents=True)
        return run_id, requests

    def request(self, request_id: str, run_id: str, claim_id: str, requested_at: str):
        return {
            "schema_version": "1.0.0",
            "request_id": request_id,
            "operation": "claim",
            "run_id": run_id,
            "owner_id": "chatgpt-producer",
            "claim_id": claim_id,
            "requested_at": requested_at,
        }

    def test_request_creates_claim_and_response_idempotently(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id, requests = self.fixture(root)
            request_id, claim_id = str(uuid.uuid4()), str(uuid.uuid4())
            (requests / f"{request_id}.json").write_text(
                json.dumps(self.request(request_id, run_id, claim_id, "2026-12-03T20:00:00+02:00")),
                encoding="utf-8",
            )
            first = process_request(root, request_id, "2026-12-03T20:00:01+02:00")
            second = process_request(root, request_id, "2026-12-03T20:00:02+02:00")
            self.assertEqual(first["status"], "claimed")
            self.assertEqual(second, first)
            self.assertTrue((root / "data/producer/claim-responses" / f"{request_id}.json").is_file())
            run = json.loads((root / "data/producer/runs" / run_id / "run.json").read_text())
            self.assertEqual(run["producer_claim"]["claim_id"], claim_id)

    def test_all_pending_requests_are_processed_in_timestamp_order(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id, requests = self.fixture(root)
            first_id, second_id = str(uuid.uuid4()), str(uuid.uuid4())
            claim_id = str(uuid.uuid4())
            for request_id, when in ((second_id, "2026-12-03T20:02:00+02:00"), (first_id, "2026-12-03T20:01:00+02:00")):
                (requests / f"{request_id}.json").write_text(
                    json.dumps(self.request(request_id, run_id, claim_id, when)), encoding="utf-8"
                )
            results = process_pending_requests(root, "2026-12-03T20:03:00+02:00")
            self.assertEqual([item["request_id"] for item in results], [first_id, second_id])
            self.assertEqual([item["status"] for item in results], ["claimed", "already_claimed"])

    def test_stale_run_request_is_blocked_without_claiming_active_run(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_id, requests = self.fixture(root)
            request_id, claim_id = str(uuid.uuid4()), str(uuid.uuid4())
            (requests / f"{request_id}.json").write_text(
                json.dumps(self.request(request_id, "different-run", claim_id, "2026-12-03T20:00:00+02:00")),
                encoding="utf-8",
            )
            result = process_request(root, request_id, "2026-12-03T20:00:01+02:00")
            self.assertEqual(result["status"], "blocked")
            run = json.loads((root / "data/producer/runs" / run_id / "run.json").read_text())
            self.assertNotIn("producer_claim", run)


if __name__ == "__main__":
    unittest.main()
