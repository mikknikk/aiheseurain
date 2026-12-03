from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path

from scripts.process_v2_claim_request import process_request
from scripts.process_v2_inbox import process_delivery_with_retry
from scripts.v2_producer_claim import apply_operation
from scripts.v2_receiver import receive_delivery


ROOT = Path(__file__).resolve().parents[1]


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)
    return result.stdout.strip()


class ProducerHandoffTests(unittest.TestCase):
    def make_main(self, root: Path):
        run_id = "20261202-091500-p0200-production-example-research"
        task = json.loads((ROOT / "schemas/examples/task-production-v2-example.json").read_text())
        run = json.loads((ROOT / "schemas/examples/run-production-v2-example.json").read_text())
        task.update({
            "run_id": run_id,
            "software_revision": "a" * 40,
            "instance_revision": "c" * 40,
            "issued_at": "2026-12-03T19:00:00+02:00",
            "deadline_at": "2026-12-03T23:00:00+02:00",
        })
        task["resolved_config"]["execution_policy"]["task"].update({
            "claim_lease_seconds": 1800,
            "heartbeat_interval_seconds": 300,
            "max_claim_attempts": 3,
        })
        task["trigger"]["observed_at"] = "2026-12-03T19:00:00+02:00"
        run.update({
            "run_id": run_id,
            "software_revision": "a" * 40,
            "instance_revision": "c" * 40,
            "task_lifecycle": "pending",
            "producer_status": "not_started",
            "receiver_status": "pending",
            "last_event_sequence": 0,
            "deadline_at": "2026-12-03T23:00:00+02:00",
            "deliveries": [],
            "artifacts": [],
            "approval": [],
            "changes": [],
            "publications": [],
            "validation": {"status": "not_run", "checks": [], "errors": []},
        })
        run.pop("completed_at", None)
        run.pop("outcome", None)
        run.pop("accepted_delivery_id", None)
        run["task_request"]["path"] = f"data/producer/tasks/{run_id}/task.json"
        run["task_request"]["revision"] = "d" * 40
        task_bytes = (json.dumps(task, ensure_ascii=False, indent=2) + "\n").encode()
        run_bytes = (json.dumps(run, ensure_ascii=False, indent=2) + "\n").encode()
        task_path = root / "data/producer/tasks" / run_id / "task.json"
        run_path = root / "data/producer/runs" / run_id / "run.json"
        events_path = root / "data/producer/runs" / run_id / "events.jsonl"
        task_path.parent.mkdir(parents=True)
        run_path.parent.mkdir(parents=True)
        task_path.write_bytes(task_bytes)
        run_path.write_bytes(run_bytes)
        events_path.write_bytes(b"")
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
                "revision": "d" * 40, "sha256": hashlib.sha256(task_bytes).hexdigest(),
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
        return run_id, task, run

    def make_inbox(self, root: Path, run_id: str):
        git(root, "init", "-b", "raportit-inbox")
        git(root, "config", "user.name", "Test")
        git(root, "config", "user.email", "test@example.invalid")
        delivery = json.loads((ROOT / "schemas/examples/delivery-production-v2-example.json").read_text())
        delivery_id = delivery["delivery_id"]
        delivery["run_id"] = run_id
        delivery["software_revision"] = "a" * 40
        delivery["instance_revision"] = "c" * 40
        delivery["class_result"]["result_status"] = "success"
        delivery["producer"]["version"] = "2.0.7"
        delivery["result"]["started_at"] = "2026-12-03T19:10:00+02:00"
        delivery["result"]["completed_at"] = "2026-12-03T19:50:00+02:00"
        base = root / "deliveries" / delivery_id
        (base / "artifacts").mkdir(parents=True)
        json_prefix, json_suffix = b'{"payload":"', b'"}'
        json_payload = json_prefix + (b"A" * (128 - len(json_prefix) - len(json_suffix))) + json_suffix
        html_prefix = b"<!doctype html><html><head><title>Report</title></head><body><p>"
        html_suffix = b"</p></body></html>"
        html_payload = html_prefix + (b"A" * (256 - len(html_prefix) - len(html_suffix))) + html_suffix
        for artifact, payload in zip(delivery["artifacts"], (json_payload, html_payload)):
            artifact["sha256"] = hashlib.sha256(payload).hexdigest()
            artifact["size_bytes"] = len(payload)
            (root / artifact["path"]).write_bytes(payload)
        (base / "delivery.json").write_text(json.dumps(delivery, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        git(root, "add", "deliveries")
        git(root, "commit", "-m", "test: producer delivery handoff")
        revision = git(root, "rev-parse", "HEAD")
        digest = hashlib.sha256(json.dumps(delivery, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return delivery, revision, digest

    def test_handoff_verifies_inbox_commit_and_records_run_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            main_root = root / "main"
            inbox_root = root / "inbox"
            main_root.mkdir()
            inbox_root.mkdir()
            run_id, task, run = self.make_main(main_root)
            delivery, revision, digest = self.make_inbox(inbox_root, run_id)
            claim_id = str(uuid.uuid4())
            claim = apply_operation(
                main_root, operation="claim", owner_id="chatgpt-producer",
                claim_id=claim_id, now="2026-12-03T20:00:00+02:00",
            )
            self.assertEqual(claim["status"], "claimed")
            request_id = str(uuid.uuid4())
            request = {
                "schema_version": "1.0.0",
                "request_id": request_id,
                "operation": "handoff",
                "run_id": run_id,
                "owner_id": "chatgpt-producer",
                "claim_id": claim_id,
                "requested_at": "2026-12-03T20:10:00+02:00",
                "producer_result": "success",
                "delivery_id": delivery["delivery_id"],
                "inbox_revision": revision,
                "delivery_path": f"deliveries/{delivery['delivery_id']}/delivery.json",
                "delivery_sha256": digest,
            }
            requests = main_root / "data/producer/claim-requests"
            requests.mkdir(parents=True)
            (requests / f"{request_id}.json").write_text(json.dumps(request), encoding="utf-8")
            response = process_request(
                main_root, request_id, "2026-12-03T20:10:00+02:00", inbox_root
            )
            self.assertEqual(response["status"], "handed_off", response)
            self.assertEqual(response["delivery_id"], delivery["delivery_id"])
            self.assertEqual(response["delivery_sha256"], digest)
            saved_run = json.loads((main_root / "data/producer/runs" / run_id / "run.json").read_text())
            self.assertEqual(saved_run["producer_status"], "success")
            self.assertEqual(saved_run["task_lifecycle"], "running")
            self.assertEqual(saved_run["producer_claim"]["status"], "completed")
            self.assertEqual(saved_run["deliveries"][0]["status"], "received")
            events = (main_root / "data/producer/runs" / run_id / "events.jsonl").read_text().splitlines()
            self.assertEqual(json.loads(events[-1])["event_type"], "producer_delivery_handoff")

    def test_main_run_delivery_waits_until_producer_handoff_is_committed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            main_root = root / "main"
            inbox_root = root / "inbox"
            archive_root = root / "archive"
            main_root.mkdir()
            inbox_root.mkdir()
            archive_root.mkdir()
            run_id, task, run = self.make_main(main_root)
            delivery, revision, _ = self.make_inbox(inbox_root, run_id)
            result = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision=revision, instance_root=inbox_root,
                prior_events=[], require_handoff=True,
                received_at="2026-12-03T20:10:00+02:00",
            )
            self.assertEqual(result["status"], "handoff_pending")
            self.assertEqual(result["events"], [])
            self.assertEqual(result["run"], run)
            processed, verified, full_events = process_delivery_with_retry(
                delivery, task, run,
                inbox_root=inbox_root, archive_root=archive_root,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                inbox_revision=revision, prior_events=[], all_runs=[],
                limits={}, persist_run=False, include_full_events=True,
                require_handoff=True,
            )
            self.assertEqual(processed["status"], "handoff_pending")
            self.assertEqual(verified, [])
            self.assertEqual(full_events, [])
            self.assertEqual(list(archive_root.iterdir()), [])

    def test_receiver_updates_existing_handoff_receipt_instead_of_adding_duplicate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            main_root = root / "main"
            inbox_root = root / "inbox"
            main_root.mkdir()
            inbox_root.mkdir()
            run_id, task, _ = self.make_main(main_root)
            delivery, revision, digest = self.make_inbox(inbox_root, run_id)
            claim_id = str(uuid.uuid4())
            apply_operation(
                main_root, operation="claim", owner_id="chatgpt-producer",
                claim_id=claim_id, now="2026-12-03T20:00:00+02:00",
            )
            request_id = str(uuid.uuid4())
            request = {
                "schema_version": "1.0.0", "request_id": request_id, "operation": "handoff",
                "run_id": run_id, "owner_id": "chatgpt-producer", "claim_id": claim_id,
                "requested_at": "2026-12-03T20:10:00+02:00", "producer_result": "success",
                "delivery_id": delivery["delivery_id"], "inbox_revision": revision,
                "delivery_path": f"deliveries/{delivery['delivery_id']}/delivery.json",
                "delivery_sha256": digest,
            }
            requests = main_root / "data/producer/claim-requests"
            requests.mkdir(parents=True)
            (requests / f"{request_id}.json").write_text(json.dumps(request), encoding="utf-8")
            process_request(main_root, request_id, "2026-12-03T20:10:00+02:00", inbox_root)
            saved_run = json.loads((main_root / "data/producer/runs" / run_id / "run.json").read_text())
            events = [json.loads(line) for line in (main_root / "data/producer/runs" / run_id / "events.jsonl").read_text().splitlines()]
            received = receive_delivery(
                delivery, task, saved_run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision=revision, instance_root=inbox_root,
                prior_events=events, require_handoff=True,
                received_at="2026-12-03T20:11:00+02:00",
            )
            self.assertEqual(received["status"], "accepted")
            self.assertEqual(len(received["run"]["deliveries"]), 1)
            receipt = received["run"]["deliveries"][0]
            self.assertEqual(receipt["path"], f"deliveries/{run_id}/{delivery['delivery_id']}/delivery.json")
            self.assertEqual(receipt["status"], "accepted")
            self.assertEqual(receipt["received_at"], "2026-12-03T20:10:00+02:00")
            self.assertIn("delivery_received", [event["event_type"] for event in received["events"]])

    def test_handoff_retry_with_same_delivery_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            main_root = root / "main"
            inbox_root = root / "inbox"
            main_root.mkdir()
            inbox_root.mkdir()
            run_id, _, _ = self.make_main(main_root)
            delivery, revision, digest = self.make_inbox(inbox_root, run_id)
            claim_id = str(uuid.uuid4())
            apply_operation(
                main_root, operation="claim", owner_id="chatgpt-producer",
                claim_id=claim_id, now="2026-12-03T20:00:00+02:00",
            )
            requests = main_root / "data/producer/claim-requests"
            requests.mkdir(parents=True)
            def submit(request_id):
                request = {
                    "schema_version": "1.0.0", "request_id": request_id, "operation": "handoff",
                    "run_id": run_id, "owner_id": "chatgpt-producer", "claim_id": claim_id,
                    "requested_at": "2026-12-03T20:10:00+02:00", "producer_result": "success",
                    "delivery_id": delivery["delivery_id"], "inbox_revision": revision,
                    "delivery_path": f"deliveries/{delivery['delivery_id']}/delivery.json",
                    "delivery_sha256": digest,
                }
                (requests / f"{request_id}.json").write_text(json.dumps(request), encoding="utf-8")
                return process_request(main_root, request_id, "2026-12-03T20:10:00+02:00", inbox_root)
            first = submit(str(uuid.uuid4()))
            second = submit(str(uuid.uuid4()))
            self.assertEqual(first["status"], "handed_off", first)
            self.assertEqual(second["status"], "already_handed_off")
            saved_run = json.loads((main_root / "data/producer/runs" / run_id / "run.json").read_text())
            self.assertEqual(len(saved_run["deliveries"]), 1)


if __name__ == "__main__":
    unittest.main()
