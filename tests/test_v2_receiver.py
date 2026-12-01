"""V2-vastaanoton, eheysportin ja arkistoinnin testit."""
from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.v2_receiver import (
    ReceiverError, archive_verified, cleanup_inbox_after_archive,
    receive_delivery, safe_path, verify_artifacts,
)


class V2ReceiverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas = Path(__file__).resolve().parents[1] / "schemas"

    def load_example(self, name):
        return json.loads((self.schemas / "examples" / name).read_text(encoding="utf-8"))

    def fixture(self, root: Path):
        delivery = self.load_example("delivery-tracking-v2-example.json")
        task = self.load_example("task-tracking-v2-example.json")
        run = self.load_example("run-tracking-v2-example.json")
        task["run_id"] = delivery["run_id"]
        task["instance_revision"] = run["instance_revision"]
        run["task_request"]["revision"] = run["instance_revision"]
        run["task_lifecycle"] = "running"
        run["receiver_status"] = "pending"
        run["producer_status"] = "running"
        run["validation"] = {"status": "not_run", "checks": [], "errors": []}
        run["deliveries"] = []
        run["artifacts"] = []
        run["publications"] = []
        run["last_event_sequence"] = 0
        run.pop("accepted_delivery_id", None)
        run.pop("completed_at", None)
        run.pop("outcome", None)
        run.pop("retry_state", None)
        for artifact in delivery["artifacts"]:
            target = root / artifact["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            data = (b'{"records":[{"title":"Example"}]}' if artifact["media_type"] == "application/json"
                    else b"<html><body>Example report</body></html>")
            target.write_bytes(data)
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
        return delivery, task, run

    def test_valid_delivery_is_accepted_and_event_sequence_is_contiguous(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            result = receive_delivery(
                delivery, task, run, delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            self.assertEqual(result["status"], "accepted")
            self.assertEqual(result["run"]["receiver_status"], "accepted")
            self.assertEqual(result["run"]["accepted_delivery_id"], delivery["delivery_id"])
            self.assertEqual([event["sequence"] for event in result["events"]], [1, 2, 3, 4])
            self.assertEqual(result["run"]["last_event_sequence"], 4)

    def test_duplicate_delivery_is_idempotent_and_conflicting_reuse_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            first = receive_delivery(
                delivery, task, run, delivery_path="deliveries/x/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            duplicate = receive_delivery(
                delivery, task, first["run"], delivery_path="deliveries/x/delivery.json",
                delivery_revision="b" * 40, instance_root=root, prior_events=first["events"],
                received_at="2026-12-02T10:01:00+02:00",
            )
            self.assertEqual(duplicate["status"], "duplicate")
            self.assertEqual(duplicate["events"], [])
            altered = copy.deepcopy(delivery)
            altered["result"]["summary"] = "Changed content"
            conflict = receive_delivery(
                altered, task, first["run"], delivery_path="deliveries/x/delivery.json",
                delivery_revision="c" * 40, instance_root=root, prior_events=first["events"],
                received_at="2026-12-02T10:02:00+02:00",
            )
            self.assertEqual(conflict["status"], "conflict")
            self.assertEqual(conflict["events"][0]["event_type"], "delivery_conflict_detected")

    def test_artifact_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            artifact = root / delivery["artifacts"][0]["path"]
            artifact.write_text("tampered", encoding="utf-8")
            result = receive_delivery(
                delivery, task, run, delivery_path="deliveries/x/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            self.assertEqual(result["status"], "rejected")
            self.assertEqual(result["run"]["receiver_status"], "rejected")
            self.assertTrue(any("size_mismatch" in error or "sha256_mismatch" in error
                                for error in result["validation"]["errors"]))

    def test_traversal_and_symlink_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(ReceiverError):
                safe_path(root, "../outside")
            target = root / "outside.txt"
            target.write_text("x", encoding="utf-8")
            (root / "link.txt").symlink_to(target)
            with self.assertRaises(ReceiverError):
                safe_path(root, "link.txt")

    def test_secret_in_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            artifact = delivery["artifacts"][0]
            target = root / artifact["path"]
            data = b"ghp_abcdefghijklmnopqrstuvwxyz0123456789"
            target.write_bytes(data)
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
            checks, errors = verify_artifacts(delivery, root)
            self.assertFalse(checks)
            self.assertTrue(any("github_token" in error for error in errors))

    def test_archive_is_read_back_before_inbox_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            source = inbox / "deliveries" / "id" / "delivery.json"
            source.parent.mkdir(parents=True)
            source.write_text('{"safe":true}', encoding="utf-8")
            paths = archive_verified(inbox, archive, ["deliveries/id/delivery.json"])
            self.assertTrue(source.exists())
            self.assertEqual(paths, ["deliveries/id/delivery.json"])
            cleanup_inbox_after_archive(inbox, paths)
            self.assertFalse(source.exists())

    def test_archive_conflict_prevents_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            source = inbox / "delivery.json"
            source.parent.mkdir(parents=True)
            source.write_text("original", encoding="utf-8")
            target = archive / "delivery.json"
            target.parent.mkdir(parents=True)
            target.write_text("different", encoding="utf-8")
            with self.assertRaises(ReceiverError):
                archive_verified(inbox, archive, ["delivery.json"])
            self.assertTrue(source.exists())


if __name__ == "__main__":
    unittest.main()
