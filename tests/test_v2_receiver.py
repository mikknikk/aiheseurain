"""V2-vastaanoton, eheysportin ja arkistoinnin testit."""
from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from scripts.delivery_envelope import create_delivery_envelope
from scripts.process_v2_inbox import cleanup_from_manifest, process_inbox, process_delivery_with_retry, resolved_receiver_limits
from scripts.v2_receiver import (
    ReceiverError, archive_delivery, archive_verified, cleanup_inbox_after_archive,
    receive_delivery, safe_path, verify_artifacts, verify_delivery_package,
    schedule_receiver_retry, start_receiver_retry, decide_warning_review,
    validate_delivery_packet,
)


def advancing_test_clock():
    current = datetime.fromisoformat("2026-12-02T09:30:00+02:00")

    def tick():
        nonlocal current
        value = current
        current += timedelta(seconds=30)
        return value.isoformat(timespec="seconds")

    return tick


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
        metadata = root / "deliveries" / delivery["delivery_id"] / "delivery.json"
        metadata.parent.mkdir(parents=True, exist_ok=True)
        metadata.write_text(json.dumps(delivery), encoding="utf-8")
        return delivery, task, run

    def test_main_active_task_accepts_atomic_inbox_delivery_without_producer_handoff(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            main = root / "main"
            main.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=main, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Aiheseurain tests"], cwd=main, check=True)
            subprocess.run(["git", "config", "user.email", "tests@example.invalid"], cwd=main, check=True)

            delivery = self.load_example("delivery-production-v2-example.json")
            task = self.load_example("task-production-v2-example.json")
            run = self.load_example("run-production-v2-example.json")
            run_id = delivery["run_id"]
            task["run_id"] = run_id
            run["run_id"] = run_id
            task["instance_revision"] = run["instance_revision"]
            deadline = (datetime.now().astimezone() + timedelta(hours=1)).isoformat(timespec="seconds")
            task["deadline_at"] = deadline
            run["deadline_at"] = deadline
            run["task_request"]["path"] = "data/producer/tehtava.json"
            run["task_lifecycle"] = "running"
            run["receiver_status"] = "pending"
            run["producer_status"] = "not_started"
            run["deliveries"] = []
            run["artifacts"] = []
            run["publications"] = []
            run["approval"] = []
            run["changes"] = []
            run["last_event_sequence"] = 0
            run["validation"] = {"status": "not_run", "checks": [], "errors": []}
            for key in ("accepted_delivery_id", "completed_at", "outcome", "retry_state"):
                run.pop(key, None)

            task_path = main / "data/producer/tehtava.json"
            task_path.parent.mkdir(parents=True)
            task_path.write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            subprocess.run(["git", "add", "data/producer/tehtava.json"], cwd=main, check=True)
            subprocess.run(["git", "commit", "-m", "add active task"], cwd=main, check=True, capture_output=True)
            task_revision = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=main, check=True, capture_output=True, text=True
            ).stdout.strip()
            run["task_request"]["revision"] = task_revision
            run_dir = main / "data/producer/runs" / run_id
            run_dir.mkdir(parents=True)
            (run_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            (run_dir / "events.jsonl").write_text("", encoding="utf-8")

            for artifact in delivery["artifacts"]:
                artifact_path = inbox / artifact["path"]
                artifact_path.parent.mkdir(parents=True, exist_ok=True)
                payload = (b'{"records":[{"title":"Production result"}]}'
                           if artifact["media_type"] == "application/json"
                           else b"<html><body>Production report</body></html>")
                artifact_path.write_bytes(payload)
                artifact["size_bytes"] = len(payload)
                artifact["sha256"] = hashlib.sha256(payload).hexdigest()
            metadata = inbox / "deliveries" / delivery["delivery_id"] / "delivery.json"
            metadata.parent.mkdir(parents=True, exist_ok=True)
            metadata.write_text(json.dumps(delivery, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            result = process_inbox(inbox, archive, "b" * 40, main_root=main)
            self.assertEqual(result["outcomes"][0]["status"], "accepted")
            updated_run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(updated_run["receiver_status"], "accepted")
            self.assertEqual(updated_run["producer_status"], "success")
            self.assertEqual(updated_run["task_lifecycle"], "completed")
            events = [json.loads(line) for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(events[-1]["event_type"], "delivery_accepted")
            self.assertNotIn("producer_delivery_handoff", [event["event_type"] for event in events])
            self.assertTrue((archive / "deliveries" / run_id / delivery["delivery_id"] / "delivery.json").is_file())

    def test_partial_tracking_result_is_accepted_as_publishable_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            delivery["class_result"]["result_status"] = "partial"
            metadata = root / "deliveries" / delivery["delivery_id"] / "delivery.json"
            metadata.write_text(json.dumps(delivery), encoding="utf-8")

            result = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )

            self.assertEqual(result["status"], "accepted", result.get("validation"))
            self.assertEqual(result["run"]["receiver_status"], "accepted")
            self.assertEqual(result["run"]["producer_status"], "partial")
            self.assertEqual(result["run"]["outcome"], "partial")
            self.assertEqual(result["run"]["task_lifecycle"], "completed")
            self.assertEqual(result["run"]["accepted_delivery_id"], delivery["delivery_id"])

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
            self.assertEqual(result["run"]["deliveries"][0]["path"], f"deliveries/{run['run_id']}/{delivery['delivery_id']}/delivery.json")

    def test_superseding_delivery_marks_previous_delivery_and_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            first = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            previous_id = delivery["delivery_id"]
            intermediate_id = "aabbccdd-eeff-4a11-8b22-334455667788"
            first["run"]["deliveries"].append({
                "delivery_id": intermediate_id,
                "path": f"deliveries/{run['run_id']}/{intermediate_id}/delivery.json",
                "revision": "d" * 40,
                "received_at": "2026-12-02T10:02:00+02:00",
                "status": "accepted",
                "validation_status": "passed",
            })
            first_artifact_id = delivery["artifacts"][0]["artifact_id"]
            first["run"]["publications"] = [{
                "publication_id": "223e4567-e89b-42d3-a456-426614174000",
                "publication_request_id": "prior-publication",
                "delivery_id": previous_id,
                "target_id": "example-html",
                "artifact_ids": [first_artifact_id],
                "status": "pending",
                "published_path": "publications/prior/index.html",
            }]
            corrected = copy.deepcopy(delivery)
            corrected_id = "9a2c4e6f-8b10-4d2a-9c4e-6f8b10d2a9c4"
            corrected["delivery_id"] = corrected_id
            corrected["supersedes_delivery_id"] = previous_id
            for artifact in corrected["artifacts"]:
                old_path = artifact["path"]
                artifact["path"] = old_path.replace(previous_id, corrected_id)
                source = root / old_path
                target = root / artifact["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
            metadata = root / "deliveries" / corrected_id / "delivery.json"
            metadata.parent.mkdir(parents=True, exist_ok=True)
            metadata.write_text(json.dumps(corrected), encoding="utf-8")
            result = receive_delivery(
                corrected, task, first["run"],
                delivery_path=f"deliveries/{corrected_id}/delivery.json",
                delivery_revision="c" * 40, instance_root=root,
                prior_events=first["events"],
                received_at="2026-12-02T10:05:00+02:00",
            )
            self.assertEqual(result["status"], "accepted")
            receipts = {item["delivery_id"]: item for item in result["run"]["deliveries"]}
            self.assertEqual(receipts[previous_id]["status"], "superseded")
            self.assertEqual(receipts[intermediate_id]["status"], "superseded")
            self.assertEqual(receipts[corrected_id]["supersedes_delivery_id"], previous_id)
            self.assertEqual(result["run"]["publications"][0]["status"], "superseded")
            self.assertEqual(result["run"]["accepted_delivery_id"], corrected_id)
            from scripts.validate_run import validate_run_references
            self.assertEqual(validate_run_references(result["run"]), [])

    def test_historical_task_revisions_are_valid_on_newer_receiver_software(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            # Nämä ovat tehtävän alkuperäiset SHA:t, eivät vastaanottimen nykyinen revisio.
            for record in (delivery, task, run):
                record["software_revision"] = "a" * 40
                record["instance_revision"] = "b" * 40
            result = validate_delivery_packet(delivery, task, run, root)
            self.assertEqual(result["status"], "passed", result["errors"])

    def test_software_revision_difference_does_not_block_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            # Ohjelmistorevisio on metatietoa, ei tehtävän yhteensopivuusraja.
            task["software_revision"] = "a" * 40
            delivery["software_revision"] = "d" * 40
            run["software_revision"] = "d" * 40
            result = validate_delivery_packet(delivery, task, run, root)
            self.assertEqual(result["status"], "passed", result["errors"])

    def test_duplicate_delivery_is_idempotent_and_conflicting_reuse_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            first = receive_delivery(
                delivery, task, run, delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            duplicate = receive_delivery(
                delivery, task, first["run"], delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root, prior_events=first["events"],
                received_at="2026-12-02T10:01:00+02:00",
            )
            self.assertEqual(duplicate["status"], "duplicate")
            self.assertEqual(duplicate["events"], [])
            altered = copy.deepcopy(delivery)
            altered["result"]["summary"] = "Changed content"
            conflict = receive_delivery(
                altered, task, first["run"], delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="c" * 40, instance_root=root, prior_events=first["events"],
                received_at="2026-12-02T10:02:00+02:00",
            )
            self.assertEqual(conflict["status"], "conflict")
            self.assertEqual(conflict["events"][0]["event_type"], "delivery_conflict_detected")
            repeated_conflict = receive_delivery(
                altered, task, conflict["run"],
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="c" * 40, instance_root=root,
                prior_events=first["events"] + conflict["events"],
                received_at="2026-12-02T10:03:00+02:00",
            )
            self.assertEqual(repeated_conflict["status"], "conflict_duplicate")
            self.assertEqual(repeated_conflict["events"], [])
            self.assertEqual(conflict["run"]["validation"]["status"], "failed")
            archive = root / "archive"
            metadata = root / "deliveries" / delivery["delivery_id"] / "delivery.json"
            metadata.write_text(json.dumps(altered), encoding="utf-8")
            archive_delivery(
                root, archive, delivery=altered,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                run=conflict["run"], events=first["events"] + conflict["events"],
                conflict_revision="c" * 40,
            )
            conflict_path = archive / "delivery-conflicts" / run["run_id"] / delivery["delivery_id"] / ("c" * 40) / "delivery.json"
            self.assertTrue(conflict_path.exists())
            self.assertEqual(json.loads(conflict_path.read_text(encoding="utf-8"))["result"]["summary"], "Changed content")

    def test_artifact_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            artifact = root / delivery["artifacts"][0]["path"]
            artifact.write_text("tampered", encoding="utf-8")
            result = receive_delivery(
                delivery, task, run, delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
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
            for unsafe in ("deliveries//x", "deliveries/./x", "deliveries/x/../y"):
                with self.assertRaises(ReceiverError):
                    safe_path(root, unsafe)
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
            checked_ids = {item["artifact_id"] for item in checks}
            self.assertNotIn(artifact["artifact_id"], checked_ids)
            self.assertTrue(any("github_token" in error for error in errors))
            credential = b'API_KEY="this-is-a-synthetic-secret-value"'
            target.write_bytes(credential)
            artifact["size_bytes"] = len(credential)
            artifact["sha256"] = hashlib.sha256(credential).hexdigest()
            _, credential_errors = verify_artifacts(delivery, root)
            self.assertTrue(any("credential_assignment" in error for error in credential_errors))


    def test_unsafe_url_schemes_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            artifact = delivery["artifacts"][0]
            data = b'<html><a href="javascript:alert(1)">Example</a></html>'
            target = root / artifact["path"]
            target.write_bytes(data)
            artifact["media_type"] = "text/html"
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
            _, errors = verify_artifacts(delivery, root)
            self.assertTrue(any("unsafe_url_scheme" in error for error in errors))

    def test_xml_artifacts_are_parsed_before_acceptance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            artifact = delivery["artifacts"][0]
            data = b"<root>"
            target = root / artifact["path"]
            target.write_bytes(data)
            artifact["media_type"] = "application/xml"
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
            _, errors = verify_artifacts(delivery, root)
            self.assertTrue(any("invalid_xml" in error for error in errors))

    def test_delivery_package_rejects_unmanifested_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            self.assertEqual(
                verify_delivery_package(delivery, root,
                    f"deliveries/{delivery['delivery_id']}/delivery.json"), []
            )
            extra = root / "deliveries" / delivery["delivery_id"] / "unexpected.txt"
            extra.write_text("unmanifested", encoding="utf-8")
            self.assertIn(
                "delivery_package_manifest_mismatch",
                verify_delivery_package(delivery, root,
                    f"deliveries/{delivery['delivery_id']}/delivery.json"),
            )

    def test_archive_delivery_copies_nested_artifacts_and_state_before_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            delivery, task, run = self.fixture(inbox)
            git_metadata = inbox / ".git"
            git_metadata.mkdir()
            (git_metadata / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            (git_metadata / "objects").mkdir()
            result = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=inbox,
                received_at="2026-12-02T10:00:00+02:00",
            )
            full_events = result["events"]
            paths = archive_delivery(
                inbox, archive, delivery=delivery,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                run=result["run"], events=full_events,
            )
            archived_artifact = archive / "deliveries" / run["run_id"] / delivery["delivery_id"] / "artifacts" / "findings.json"
            self.assertTrue(archived_artifact.exists())
            self.assertTrue((archive / "runs" / run["run_id"] / "run.json").exists())
            self.assertTrue((archive / "runs" / run["run_id"] / "events.jsonl").exists())
            archived_run = json.loads((archive / "runs" / run["run_id"] / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(archived_run["run_id"], run["run_id"])
            archived_events = (archive / "runs" / run["run_id"] / "events.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(archived_events), 4)
            self.assertEqual(json.loads(archived_events[-1])["event_type"], "delivery_accepted")
            cleanup_inbox_after_archive(inbox, paths)
            self.assertFalse((inbox / "deliveries" / delivery["delivery_id"]).exists())
            self.assertTrue((inbox / ".git" / "HEAD").is_file())
            self.assertTrue((inbox / ".git" / "objects").is_dir())

    def test_main_storage_archives_delivery_without_archiving_operational_run(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            delivery, task, run = self.fixture(inbox)
            result = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=inbox,
                received_at="2026-12-02T10:00:00+02:00",
            )
            paths = archive_delivery(
                inbox, archive, delivery=delivery,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                run=result["run"], events=result["events"], persist_run=False,
            )
            self.assertTrue((archive / "deliveries" / run["run_id"] / delivery["delivery_id"] / "delivery.json").is_file())
            self.assertFalse((archive / "runs" / run["run_id"] / "run.json").exists())
            self.assertFalse((archive / "runs" / run["run_id"] / "events.jsonl").exists())
            self.assertTrue(paths)


    def test_delivery_instance_revision_is_optional_nonblocking_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            delivery["instance_revision"] = "f" * 39
            validation = validate_delivery_packet(delivery, task, run, root)
            self.assertEqual(validation["status"], "passed", validation["errors"])

    def test_corrected_delivery_after_rejection_is_accepted_with_same_run_id(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            original_id = delivery["delivery_id"]
            # Toimituksen valinnainen revisiometatieto voi poiketa tehtävän snapshotista.
            # Sen ei pidä estää vastaanottoa; tehtävän snapshot sidotaan run.task_request.revision-kentällä.
            delivery["instance_revision"] = "f" * 39
            delivery["artifacts"][0]["sha256"] = "0" * 64
            rejected = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{original_id}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            self.assertEqual(rejected["status"], "rejected")

            corrected = copy.deepcopy(delivery)
            corrected_id = "9a2c4e6f-8b10-4d2a-9c4e-6f8b10d2a9c4"
            corrected["delivery_id"] = corrected_id
            corrected["artifacts"][0]["sha256"] = hashlib.sha256(
                (root / corrected["artifacts"][0]["path"]).read_bytes()
            ).hexdigest()
            corrected.pop("supersedes_delivery_id", None)
            for artifact in corrected["artifacts"]:
                old_path = artifact["path"]
                artifact["path"] = old_path.replace(original_id, corrected_id)
                source = root / old_path
                target = root / artifact["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
            corrected_metadata = root / "deliveries" / corrected_id / "delivery.json"
            corrected_metadata.parent.mkdir(parents=True, exist_ok=True)
            corrected_metadata.write_text(json.dumps(corrected), encoding="utf-8")

            accepted = receive_delivery(
                corrected, task, rejected["run"],
                delivery_path=f"deliveries/{corrected_id}/delivery.json",
                delivery_revision="c" * 40, instance_root=root,
                prior_events=rejected["events"],
                received_at="2026-12-02T10:05:00+02:00",
            )
            self.assertEqual(accepted["status"], "accepted", accepted["validation"]["errors"])
            self.assertEqual(accepted["run"]["run_id"], run["run_id"])
            receipts = {item["delivery_id"]: item for item in accepted["run"]["deliveries"]}
            self.assertEqual(receipts[original_id]["status"], "rejected")
            self.assertEqual(receipts[corrected_id]["status"], "accepted")
            self.assertNotIn("supersedes_delivery_id", receipts[corrected_id])
            self.assertEqual(accepted["run"]["accepted_delivery_id"], corrected_id)

    def test_rejected_delivery_is_archived_with_full_validation_history(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            delivery, task, run = self.fixture(inbox)
            artifact = inbox / delivery["artifacts"][0]["path"]
            artifact.write_text("tampered", encoding="utf-8")
            result = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=inbox,
                received_at="2026-12-02T10:00:00+02:00",
            )
            self.assertEqual(result["status"], "rejected")
            archived = archive_delivery(
                inbox, archive, delivery=delivery,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                run=result["run"], events=result["events"],
            )
            self.assertTrue(archived)
            archived_run = json.loads(
                (archive / "runs" / run["run_id"] / "run.json").read_text(encoding="utf-8")
            )
            archived_events = [
                json.loads(line)
                for line in (archive / "runs" / run["run_id"] / "events.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(archived_run["receiver_status"], "rejected")
            self.assertEqual(archived_run["deliveries"][0]["status"], "rejected")
            self.assertEqual(archived_events[-1]["event_type"], "delivery_rejected")
            self.assertTrue(inbox.joinpath("deliveries", delivery["delivery_id"], "delivery.json").exists())

    def test_partial_archive_write_failure_preserves_inbox_package(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            delivery, task, run = self.fixture(inbox)
            result = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=inbox,
                received_at="2026-12-02T10:00:00+02:00",
            )
            with patch.object(Path, "replace", side_effect=OSError("simulated atomic replace failure")):
                with self.assertRaises(OSError):
                    archive_delivery(
                        inbox, archive, delivery=delivery,
                        delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                        run=result["run"], events=result["events"],
                    )
            self.assertTrue(
                (inbox / "deliveries" / delivery["delivery_id"] / "delivery.json").is_file()
            )
            self.assertFalse(
                (archive / "deliveries" / run["run_id"] / delivery["delivery_id"] / "delivery.json").exists()
            )

    def test_archive_readback_failure_preserves_inbox_package(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            delivery, task, run = self.fixture(inbox)
            result = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=inbox,
                received_at="2026-12-02T10:00:00+02:00",
            )
            with patch("scripts.v2_receiver._atomic_write", side_effect=lambda path, payload: path.write_bytes(b"corrupt")):
                with self.assertRaises(ReceiverError):
                    archive_delivery(
                        inbox, archive, delivery=delivery,
                        delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                        run=result["run"], events=result["events"],
                    )
            self.assertTrue(
                (inbox / "deliveries" / delivery["delivery_id"] / "delivery.json").is_file()
            )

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


    def test_warning_finding_requires_manual_approval_before_acceptance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            artifact = delivery["artifacts"][0]
            target = root / artifact["path"]
            data = b'{"source":"http://example.invalid/report"}'
            target.write_bytes(data)
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
            metadata = root / "deliveries" / delivery["delivery_id"] / "delivery.json"
            metadata.write_text(json.dumps(delivery), encoding="utf-8")

            received = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            self.assertEqual(received["status"], "review_required")
            self.assertEqual(received["run"]["receiver_status"], "received")
            self.assertEqual(received["run"]["task_lifecycle"], "waiting_approval")
            self.assertNotIn("accepted_delivery_id", received["run"])
            self.assertTrue(received["run"]["validation"]["warnings"])
            self.assertEqual(received["events"][-1]["event_type"], "approval_requested")
            self.assertEqual(received["run"]["approval"][0]["status"], "pending")

            decision = decide_warning_review(
                received["run"], delivery, received["events"],
                decision="approve", actor_id="test-maintainer",
                archive_revision="c" * 40,
                decided_at="2026-12-02T10:05:00+02:00",
            )
            self.assertEqual(decision["status"], "accepted")
            self.assertEqual(decision["run"]["receiver_status"], "accepted")
            self.assertEqual(decision["run"]["accepted_delivery_id"], delivery["delivery_id"])
            self.assertEqual(decision["run"]["approval"][0]["status"], "approved")
            self.assertEqual([event["event_type"] for event in decision["events"]],
                             ["approval_granted", "delivery_accepted"])

    def test_warning_approval_cli_updates_canonical_archive_state(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            delivery, task, run = self.fixture(inbox)
            artifact = delivery["artifacts"][0]
            target = inbox / artifact["path"]
            data = b'{"source":"http://example.invalid/report"}'
            target.write_bytes(data)
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
            (inbox / "deliveries" / delivery["delivery_id"] / "delivery.json").write_text(
                json.dumps(delivery), encoding="utf-8"
            )
            received = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=inbox,
                received_at="2026-12-02T10:00:00+02:00",
            )
            run_path = archive / "runs" / run["run_id"] / "run.json"
            events_path = run_path.parent / "events.jsonl"
            delivery_path = archive / "deliveries" / run["run_id"] / delivery["delivery_id"] / "delivery.json"
            run_path.parent.mkdir(parents=True)
            events_path.write_text(
                "".join(json.dumps(event) + "\n" for event in received["events"]),
                encoding="utf-8",
            )
            run_path.write_text(json.dumps(received["run"]), encoding="utf-8")
            delivery_path.parent.mkdir(parents=True)
            delivery_path.write_text(json.dumps(delivery), encoding="utf-8")

            script = Path(__file__).resolve().parents[1] / "scripts" / "approve_v2_warning.py"
            completed = subprocess.run(
                [
                    sys.executable, str(script),
                    "--archive-root", str(archive),
                    "--run-id", run["run_id"],
                    "--delivery-id", delivery["delivery_id"],
                    "--decision", "approve",
                    "--actor-id", "test-maintainer",
                    "--archive-revision", "c" * 40,
                    "--now", "2026-12-02T10:05:00+02:00",
                ],
                cwd=Path(__file__).resolve().parents[1],
                check=False, capture_output=True, text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn('"status": "accepted"', completed.stdout)
            updated = json.loads(run_path.read_text(encoding="utf-8"))
            self.assertEqual(updated["receiver_status"], "accepted")
            self.assertEqual(updated["approval"][0]["status"], "approved")
            self.assertEqual(len(events_path.read_text(encoding="utf-8").splitlines()), 6)

    def test_warning_review_rejection_keeps_delivery_unaccepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            artifact = delivery["artifacts"][0]
            target = root / artifact["path"]
            data = b'{"source":"http://example.invalid/report"}'
            target.write_bytes(data)
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
            (root / "deliveries" / delivery["delivery_id"] / "delivery.json").write_text(
                json.dumps(delivery), encoding="utf-8"
            )
            received = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            rejected = decide_warning_review(
                received["run"], delivery, received["events"],
                decision="reject", actor_id="test-maintainer",
                archive_revision="c" * 40,
                decided_at="2026-12-02T10:05:00+02:00",
            )
            self.assertEqual(rejected["status"], "rejected")
            self.assertEqual(rejected["run"]["receiver_status"], "rejected")
            self.assertNotIn("accepted_delivery_id", rejected["run"])
            self.assertEqual(rejected["run"]["approval"][0]["status"], "rejected")
            self.assertEqual(rejected["events"][-1]["event_type"], "delivery_rejected")

    def test_xml_namespace_http_uri_is_not_reported_as_insecure_link(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, _, _ = self.fixture(root)
            artifact = delivery["artifacts"][0]
            artifact["media_type"] = "application/xml"
            target = root / artifact["path"]

            namespace_only = (
                b'<rss xmlns:content="http://purl.org/rss/1.0/modules/content/">'
                b'<channel><title>Example</title></channel></rss>'
            )
            target.write_bytes(namespace_only)
            artifact["size_bytes"] = len(namespace_only)
            artifact["sha256"] = hashlib.sha256(namespace_only).hexdigest()
            _, errors = verify_artifacts(delivery, root)
            self.assertFalse(any("insecure_http_url" in error for error in errors), errors)

            actual_http_link = (
                b'<rss xmlns:content="http://purl.org/rss/1.0/modules/content/">'
                b'<channel><content:encoded>&lt;a href="http://example.invalid"&gt;source'
                b'&lt;/a&gt;</content:encoded></channel></rss>'
            )
            target.write_bytes(actual_http_link)
            artifact["size_bytes"] = len(actual_http_link)
            artifact["sha256"] = hashlib.sha256(actual_http_link).hexdigest()
            _, errors = verify_artifacts(delivery, root)
            self.assertTrue(any("insecure_http_url" in error for error in errors), errors)

    def test_note_finding_is_recorded_without_human_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            artifact = delivery["artifacts"][0]
            target = root / artifact["path"]
            data = b'{"comment":"TODO verify this detail"}'
            target.write_bytes(data)
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
            (root / "deliveries" / delivery["delivery_id"] / "delivery.json").write_text(
                json.dumps(delivery), encoding="utf-8"
            )
            result = receive_delivery(
                delivery, task, run,
                delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                received_at="2026-12-02T10:00:00+02:00",
            )
            self.assertEqual(result["status"], "accepted")
            self.assertTrue(result["run"]["validation"]["notes"])
            self.assertEqual(result["run"]["receiver_status"], "accepted")
            self.assertFalse(result["run"]["approval"])

    def test_receiver_retry_uses_snapshot_and_same_run_id(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            task["resolved_config"]["execution_policy"]["receiver"]["retry"]["max_attempts"] = 2
            task["resolved_config"]["execution_policy"]["receiver"]["retry"]["initial_delay_seconds"] = 30
            scheduled = schedule_receiver_retry(
                run, task, now="2026-12-02T09:10:00+02:00", attempt_number=1,
                attempt_id="first-attempt", next_attempt_id="second-attempt",
                error_class="transient", idempotent=True,
            )
            self.assertTrue(scheduled["decision"]["retry"])
            self.assertEqual(scheduled["run"]["run_id"], run["run_id"])
            self.assertEqual(scheduled["run"]["retry_state"]["status"], "scheduled")
            started = start_receiver_retry(
                scheduled["run"], now=scheduled["run"]["retry_state"]["next_attempt_at"],
                prior_events=[scheduled["event"]],
            )
            self.assertEqual(started["status"], "started")
            self.assertEqual(started["run"]["run_id"], run["run_id"])
            self.assertEqual(started["event"]["event_type"], "retry_started")

    def test_late_delivery_is_not_attached_after_a_newer_run_starts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            run["deadline_at"] = "2026-12-02T09:04:00+02:00"
            run["task_lifecycle"] = "expired"
            run["receiver_status"] = "timed_out"
            run["outcome"] = "timed_out"
            newer = copy.deepcopy(run)
            newer["run_id"] = "20261202-100003-newer-run"
            newer["issued_at"] = "2026-12-02T10:00:03+02:00"
            rejected = receive_delivery(
                delivery, task, run, delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                all_runs=[run, newer], received_at="2026-12-02T10:05:00+02:00",
            )
            self.assertEqual(rejected["status"], "rejected")
            self.assertIn("late_delivery_after_newer_run", rejected["validation"]["errors"])

    def test_late_delivery_without_newer_run_preserves_timeout_outcome(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run = self.fixture(root)
            run["deadline_at"] = "2026-12-02T09:04:00+02:00"
            run["task_lifecycle"] = "expired"
            run["receiver_status"] = "timed_out"
            run["outcome"] = "timed_out"
            accepted = receive_delivery(
                delivery, task, run, delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                delivery_revision="b" * 40, instance_root=root,
                all_runs=[run], received_at="2026-12-02T10:05:00+02:00",
            )
            self.assertEqual(accepted["status"], "accepted")
            self.assertEqual(accepted["run"]["task_lifecycle"], "expired")
            self.assertEqual(accepted["run"]["outcome"], "timed_out")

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


class V2ReceiverWorkflowTests(V2ReceiverTests):
    def test_receiver_limits_are_configurable_and_fail_closed(self):
        limits = resolved_receiver_limits({"resolved_config": {"receiver_limits": {"max_files": 3, "max_file_bytes": 2048}}})
        self.assertEqual(limits["max_files"], 3)
        self.assertEqual(limits["max_file_bytes"], 2048)
        self.assertEqual(limits["max_total_bytes"], 50_000_000)
        with self.assertRaises(ReceiverError):
            resolved_receiver_limits({"resolved_config": {"receiver_limits": {"max_files": 0}}})
        with self.assertRaises(ReceiverError):
            resolved_receiver_limits({"resolved_config": {"receiver_limits": {"unknown_limit": 1}}})


    def git(self, repository: Path, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(repository), *args],
            check=True, capture_output=True, text=True,
        )
        return result.stdout.strip()

    def test_inbox_processing_normalizes_relative_checkout_roots(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            (inbox / "deliveries" / "missing-manifest").mkdir(parents=True)
            archive.mkdir()
            previous = Path.cwd()
            try:
                import os
                os.chdir(root)
                manifest = process_inbox(Path("inbox"), Path("archive"), "d" * 40)
                self.assertEqual(manifest["outcomes"][0]["status"], "quarantined")
                self.assertTrue(
                    (archive / "quarantine" / "missing-manifest" / ("d" * 40) / "quarantine.json").is_file()
                )
            finally:
                os.chdir(previous)

    def test_inbox_processing_quarantines_unreadable_and_unlinked_deliveries(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            inbox.mkdir()
            archive.mkdir()

            unreadable = inbox / "deliveries" / "unreadable" / "delivery.json"
            unreadable.parent.mkdir(parents=True)
            unreadable.write_text("{not-json", encoding="utf-8")
            unlinked = inbox / "deliveries" / "missing-run" / "delivery.json"
            unlinked.parent.mkdir(parents=True)
            unlinked.write_text(json.dumps({
                "delivery_id": "missing-run",
                "run_id": None,
            }), encoding="utf-8")
            missing_manifest = inbox / "deliveries" / "no-manifest"
            missing_manifest.mkdir(parents=True)

            revision = "d" * 40
            manifest = process_inbox(inbox, archive, revision)
            self.assertEqual(
                [item["status"] for item in manifest["outcomes"]],
                ["quarantined", "quarantined", "quarantined"],
            )
            for delivery_id in ("unreadable", "missing-run", "no-manifest"):
                quarantine = archive / "quarantine" / delivery_id / revision
                if delivery_id != "no-manifest":
                    self.assertTrue((quarantine / "delivery.json").is_file())
                record = json.loads((quarantine / "quarantine.json").read_text(encoding="utf-8"))
                self.assertEqual(record["status"], "quarantined")
                self.assertTrue(record["reason"])
            self.assertTrue(unreadable.exists())
            self.assertTrue(unlinked.exists())
            self.assertTrue(missing_manifest.is_dir())

            manifest_path = root / "cleanup-manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            cleanup_from_manifest(inbox, manifest_path)
            self.assertFalse(unreadable.exists())
            self.assertFalse(unlinked.exists())
            self.assertFalse(missing_manifest.exists())

    def test_inbox_processing_executes_configured_retry_after_transient_archive_io(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            inbox.mkdir()
            archive.mkdir()
            delivery, task, run = self.fixture(inbox)
            retry = task["resolved_config"]["execution_policy"]["receiver"]["retry"]
            retry["max_attempts"] = 2
            retry["initial_delay_seconds"] = 1
            retry["multiplier"] = 1
            retry["max_delay_seconds"] = 1
            retry["jitter_percent"] = 0

            self.git(archive, "init", "-b", "main")
            self.git(archive, "config", "user.name", "Aiheseurain tests")
            self.git(archive, "config", "user.email", "tests@example.invalid")
            task_path = Path("tasks") / run["run_id"] / "task.json"
            task_file = archive / task_path
            task_file.parent.mkdir(parents=True)
            task_file.write_text(json.dumps(task), encoding="utf-8")
            self.git(archive, "add", "-A")
            self.git(archive, "commit", "-m", "Create immutable task snapshot")
            task_revision = self.git(archive, "rev-parse", "HEAD")
            run["task_request"]["path"] = "data/producer/tehtava.json"
            run["task_request"]["revision"] = task_revision
            run_file = archive / "runs" / run["run_id"] / "run.json"
            run_file.parent.mkdir(parents=True)
            run_file.write_text(json.dumps(run), encoding="utf-8")
            (run_file.parent / "events.jsonl").write_text("", encoding="utf-8")
            self.git(archive, "add", "-A")
            self.git(archive, "commit", "-m", "Create initial run state")

            from scripts.v2_receiver import archive_delivery as real_archive_delivery
            attempts = {"count": 0}

            def flaky_archive(*args, **kwargs):
                attempts["count"] += 1
                if attempts["count"] == 1:
                    raise OSError("temporary archive I/O failure")
                return real_archive_delivery(*args, **kwargs)

            clock = advancing_test_clock()
            with patch(
                "scripts.process_v2_inbox.utc_now", side_effect=clock,
            ), patch(
                "scripts.v2_receiver.utc_now", side_effect=clock,
            ), patch(
                "scripts.process_v2_inbox.time.sleep",
            ), patch(
                "scripts.process_v2_inbox.archive_delivery",
                side_effect=flaky_archive,
            ) as archive_mock:
                manifest = process_inbox(inbox, archive, "e" * 40)

            self.assertEqual(archive_mock.call_count, 2)
            self.assertEqual(manifest["outcomes"][0]["status"], "accepted")
            updated_run = json.loads(run_file.read_text(encoding="utf-8"))
            self.assertEqual(updated_run["run_id"], run["run_id"])
            self.assertNotIn("retry_state", updated_run)
            events = [
                json.loads(line)
                for line in (run_file.parent / "events.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(
                [event["event_type"] for event in events[:2]],
                ["retry_scheduled", "retry_started"],
            )
            self.assertEqual(events[-1]["event_type"], "delivery_accepted")
            self.assertEqual(updated_run["last_event_sequence"], len(events))

    def test_permanent_receiver_error_does_not_start_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            delivery, task, run = self.fixture(inbox)
            with patch(
                "scripts.process_v2_inbox.archive_delivery",
                side_effect=ReceiverError("permanent archive validation failure"),
            ) as archive_mock:
                with self.assertRaises(ReceiverError):
                    process_delivery_with_retry(
                        delivery, task, run,
                        inbox_root=inbox, archive_root=root / "archive",
                        delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                        inbox_revision="a" * 40, prior_events=[], all_runs=[],
                        limits=resolved_receiver_limits(task),
                    )
            self.assertEqual(archive_mock.call_count, 1)
            self.assertTrue(
                (inbox / "deliveries" / delivery["delivery_id"] / "delivery.json").exists()
            )

    def test_receiver_retry_deadline_marks_run_timed_out_without_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            delivery, task, run = self.fixture(inbox)
            run["deadline_at"] = "2026-12-01T10:00:00+02:00"
            retry = task["resolved_config"]["execution_policy"]["receiver"]["retry"]
            retry["max_attempts"] = 2
            retry["initial_delay_seconds"] = 1
            retry["multiplier"] = 1
            retry["max_delay_seconds"] = 1
            retry["jitter_percent"] = 0

            from scripts.v2_receiver import archive_delivery as real_archive_delivery
            attempts = {"count": 0}

            def flaky_archive(*args, **kwargs):
                attempts["count"] += 1
                if attempts["count"] == 1:
                    raise OSError("temporary archive I/O failure")
                return real_archive_delivery(*args, **kwargs)

            with patch("scripts.process_v2_inbox.archive_delivery", side_effect=flaky_archive):
                result, verified = process_delivery_with_retry(
                    delivery, task, run,
                    inbox_root=inbox, archive_root=archive,
                    delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
                    inbox_revision="a" * 40, prior_events=[], all_runs=[],
                    limits=resolved_receiver_limits(task),
                )

            self.assertEqual(result["status"], "timed_out")
            self.assertEqual(result["run"]["task_lifecycle"], "expired")
            self.assertEqual(result["run"]["receiver_status"], "timed_out")
            self.assertEqual(result["events"][-1]["event_type"], "task_expired")
            self.assertFalse(verified)
            self.assertTrue(
                (inbox / "deliveries" / delivery["delivery_id"] / "delivery.json").exists()
            )

    def test_receiver_retry_exhaustion_is_archived_without_inbox_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            inbox.mkdir()
            archive.mkdir()
            delivery, task, run = self.fixture(inbox)
            retry = task["resolved_config"]["execution_policy"]["receiver"]["retry"]
            retry["max_attempts"] = 2
            retry["initial_delay_seconds"] = 1
            retry["multiplier"] = 1
            retry["max_delay_seconds"] = 1
            retry["jitter_percent"] = 0

            self.git(archive, "init", "-b", "main")
            self.git(archive, "config", "user.name", "Aiheseurain tests")
            self.git(archive, "config", "user.email", "tests@example.invalid")
            task_path = Path("tasks") / run["run_id"] / "task.json"
            task_file = archive / task_path
            task_file.parent.mkdir(parents=True)
            task_file.write_text(json.dumps(task), encoding="utf-8")
            self.git(archive, "add", "-A")
            self.git(archive, "commit", "-m", "Create immutable task snapshot")
            task_revision = self.git(archive, "rev-parse", "HEAD")
            run["task_request"]["path"] = "data/producer/tehtava.json"
            run["task_request"]["revision"] = task_revision
            run_file = archive / "runs" / run["run_id"] / "run.json"
            run_file.parent.mkdir(parents=True)
            run_file.write_text(json.dumps(run), encoding="utf-8")
            (run_file.parent / "events.jsonl").write_text("", encoding="utf-8")
            self.git(archive, "add", "-A")
            self.git(archive, "commit", "-m", "Create initial run state")

            from scripts.v2_receiver import archive_delivery as real_archive_delivery
            attempts = {"count": 0}

            def flaky_archive(*args, **kwargs):
                attempts["count"] += 1
                if attempts["count"] <= 2:
                    raise OSError("temporary archive I/O failure")
                return real_archive_delivery(*args, **kwargs)

            clock = advancing_test_clock()
            with patch(
                "scripts.process_v2_inbox.utc_now", side_effect=clock,
            ), patch(
                "scripts.v2_receiver.utc_now", side_effect=clock,
            ), patch(
                "scripts.process_v2_inbox.time.sleep",
            ), patch("scripts.process_v2_inbox.archive_delivery", side_effect=flaky_archive) as archive_mock:
                manifest = process_inbox(inbox, archive, "f" * 40)

            self.assertEqual(archive_mock.call_count, 3)
            self.assertEqual(manifest["outcomes"][0]["status"], "retry_exhausted")
            updated_run = json.loads(run_file.read_text(encoding="utf-8"))
            self.assertEqual(updated_run["receiver_status"], "failed")
            self.assertEqual(updated_run["retry_state"]["status"], "failed")
            self.assertTrue((inbox / "deliveries" / delivery["delivery_id"] / "delivery.json").exists())
            events = [
                json.loads(line)
                for line in (run_file.parent / "events.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(
                [event["event_type"] for event in events],
                ["retry_scheduled", "retry_started", "run_failed"],
            )

    def test_inbox_processing_archives_before_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "inbox"
            archive = root / "archive"
            inbox.mkdir()
            archive.mkdir()
            delivery, task, run = self.fixture(inbox)

            # Vastaanottimen hyväksymistesti käyttää uutta yhden tiedoston käärettä.
            artifact_contents = {}
            for artifact in delivery["artifacts"]:
                artifact_path = inbox / artifact["path"]
                data = (b'{"records":[{"title":"Example"}]}' if artifact["media_type"] == "application/json"
                        else b"<html><body>Example report</body></html>")
                artifact_path.parent.mkdir(parents=True, exist_ok=True)
                artifact_path.write_bytes(data)
                artifact["size_bytes"] = len(data)
                artifact["sha256"] = hashlib.sha256(data).hexdigest()
                artifact_contents[artifact["artifact_id"]] = data
            for artifact in delivery["artifacts"]:
                (inbox / artifact["path"]).unlink()
            envelope = create_delivery_envelope(delivery, artifact_contents)
            metadata_path = inbox / "deliveries" / delivery["delivery_id"] / "delivery.json"
            metadata_path.write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            self.git(archive, "init", "-b", "main")
            self.git(archive, "config", "user.name", "Aiheseurain tests")
            self.git(archive, "config", "user.email", "tests@example.invalid")
            task_path = Path("tasks") / run["run_id"] / "task.json"
            task_file = archive / task_path
            task_file.parent.mkdir(parents=True)
            task_file.write_text(json.dumps(task), encoding="utf-8")
            self.git(archive, "add", "-A")
            self.git(archive, "commit", "-m", "Create immutable task snapshot")
            task_revision = self.git(archive, "rev-parse", "HEAD")
            run["task_request"]["path"] = "data/producer/tehtava.json"
            run["task_request"]["revision"] = task_revision
            run_file = archive / "runs" / run["run_id"] / "run.json"
            run_file.parent.mkdir(parents=True)
            run_file.write_text(json.dumps(run), encoding="utf-8")
            (run_file.parent / "events.jsonl").write_text("", encoding="utf-8")
            self.git(archive, "add", "-A")
            self.git(archive, "commit", "-m", "Create initial run state")

            self.git(inbox, "init", "-b", "main")
            self.git(inbox, "config", "user.name", "Aiheseurain tests")
            self.git(inbox, "config", "user.email", "tests@example.invalid")
            self.git(inbox, "add", "-A")
            self.git(inbox, "commit", "-m", "Deliver v2 package")
            inbox_revision = self.git(inbox, "rev-parse", "HEAD")

            manifest = process_inbox(inbox, archive, inbox_revision)
            self.assertEqual(manifest["outcomes"][0]["status"], "accepted")
            self.assertTrue((archive / "deliveries" / run["run_id"] / delivery["delivery_id"] / "delivery.json").exists())
            self.assertTrue((inbox / "deliveries" / delivery["delivery_id"] / "delivery.json").exists())

            manifest_path = root / "cleanup-manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            cleanup_from_manifest(inbox, manifest_path)
            self.assertFalse((inbox / "deliveries" / delivery["delivery_id"]).exists())


if __name__ == "__main__":
    unittest.main()
