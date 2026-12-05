"""Tests for the archive-first V2 publication preparation workflow."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

from scripts.prepare_v2_publications import apply_payloads, persist_publication_intent, prepare_all
from scripts.v2_publication import PublicationPayload


@dataclass
class FakePlan:
    publication_id: str = "11111111-1111-4111-8111-111111111111"
    publication_request_id: str = "request-1"
    delivery_id: str = "22222222-2222-4222-8222-222222222222"
    target_id: str = "html-target"
    format: str = "html"
    payload: PublicationPayload = PublicationPayload(
        path="publications/p1/index.html",
        content=b"<html>safe</html>",
        media_type="text/html",
    )
    content_digest: str = "a" * 64
    payload_digest: str = "b" * 64
    already_published: bool = False


class PrepareV2PublicationsTests(unittest.TestCase):
    def test_cli_imports_when_started_outside_repository_root(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "prepare_v2_publications.py"
        with tempfile.TemporaryDirectory() as working_directory:
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=working_directory,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--archive-root", result.stdout)

    def fixture(self, root: Path):
        archive = root / "archive"
        public = root / "public"
        payloads = root / "payloads"
        manifest = root / "manifest.json"
        run_id = "run-1"
        delivery_id = "22222222-2222-4222-8222-222222222222"
        run_dir = archive / "runs" / run_id
        run_dir.mkdir(parents=True)
        (archive / "deliveries" / run_id / delivery_id).mkdir(parents=True)
        (archive / "tasks" / run_id).mkdir(parents=True)
        run = {
            "run_id": run_id,
            "accepted_delivery_id": delivery_id,
            "task_request": {
                "repository": "instance",
                "path": "data/producer/tehtava.json",
            },
            "deliveries": [{"delivery_id": delivery_id, "status": "accepted"}],
            "publications": [],
            "last_event_sequence": 0,
        }
        delivery = {
            "run_id": run_id,
            "delivery_id": delivery_id,
            "publication_requests": [{"publication_request_id": "request-1"}],
            "artifacts": [],
        }
        task = {
            "run_id": run_id,
            "resolved_config": {"publication_targets": [{"id": "html-target", "format": "html"}]},
        }
        (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
        (run_dir / "events.jsonl").write_text("", encoding="utf-8")
        (archive / "deliveries" / run_id / delivery_id / "delivery.json").write_text(
            json.dumps(delivery), encoding="utf-8"
        )
        (archive / "tasks" / run_id / "task.json").write_text(json.dumps(task), encoding="utf-8")
        public.mkdir()
        return archive, public, payloads, manifest, run_dir

    def test_partial_result_is_not_filtered_before_publication_preparation(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, payloads, manifest, run_dir = self.fixture(Path(temp))
            run_path = run_dir / "run.json"
            run = json.loads(run_path.read_text(encoding="utf-8"))
            run["producer_status"] = "partial"
            run_path.write_text(json.dumps(run), encoding="utf-8")
            fake_result = {"run": run, "events": [], "plans": [FakePlan()]}

            with patch("scripts.prepare_v2_publications.prepare_publications", return_value=fake_result) as prepare:
                result = prepare_all(archive, public, payloads, manifest)

            self.assertEqual(len(result), 1)
            prepare.assert_called_once()
            self.assertTrue((payloads / "11111111-1111-4111-8111-111111111111.payload").exists())

    def test_prepare_persists_intent_and_stages_payload(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, payloads, manifest, run_dir = self.fixture(Path(temp))
            event = {
                "event_id": "33333333-3333-4333-8333-333333333333",
                "run_id": "run-1",
                "sequence": 1,
                "event_type": "publication_started",
                "occurred_at": "2026-12-02T09:00:00+02:00",
                "actor": {"type": "system"},
                "references": {
                    "publication_id": "11111111-1111-4111-8111-111111111111",
                    "publication_request_id": "request-1",
                    "delivery_id": "22222222-2222-4222-8222-222222222222",
                    "target_id": "html-target",
                },
                "details": {"path": "publications/p1/index.html"},
            }
            updated = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
            updated["last_event_sequence"] = 1
            updated["publications"] = [{
                "publication_id": "11111111-1111-4111-8111-111111111111",
                "publication_request_id": "request-1",
                "delivery_id": "22222222-2222-4222-8222-222222222222",
                "target_id": "html-target",
                "artifact_ids": ["artifact-1"],
                "status": "pending",
                "published_path": "publications/p1/index.html",
                "verification_status": "not_run",
            }]
            fake_result = {"run": updated, "events": [event], "plans": [FakePlan()]}
            with patch("scripts.prepare_v2_publications.prepare_publications", return_value=fake_result):
                result = prepare_all(archive, public, payloads, manifest)
            self.assertEqual(len(result), 1)
            self.assertTrue((payloads / "11111111-1111-4111-8111-111111111111.payload").exists())
            saved_run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(saved_run["last_event_sequence"], 1)
            saved_events = (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(json.loads(saved_events[0])["event_type"], "publication_started")
            self.assertEqual(json.loads(manifest.read_text(encoding="utf-8"))[0]["path"], "publications/p1/index.html")
            intent_path = archive / "publication-intents" / "11111111-1111-4111-8111-111111111111.json"
            self.assertTrue(intent_path.is_file())
            self.assertEqual(json.loads(intent_path.read_text(encoding="utf-8"))["payload_sha256"],
                             result[0]["payload_sha256"])

    def test_main_active_run_is_updated_without_archiving_run_history(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, payloads, manifest, archive_run_dir = self.fixture(Path(temp))
            run_id = "run-1"
            archived_run = archive_run_dir / "run.json"
            archived_run.unlink()
            (archive_run_dir / "events.jsonl").unlink()
            (archive / "tasks" / "run-1" / "task.json").unlink()
            main_run_dir = public / "data/producer/runs" / run_id
            main_task_dir = public / "data/producer"
            main_run_dir.mkdir(parents=True)
            main_task_dir.mkdir(parents=True, exist_ok=True)
            run = {
                "run_id": run_id,
                "accepted_delivery_id": "22222222-2222-4222-8222-222222222222",
                "task_request": {
                    "repository": "instance",
                    "path": "data/producer/tehtava.json",
                },
                "deliveries": [{"delivery_id": "22222222-2222-4222-8222-222222222222", "status": "accepted"}],
                "publications": [],
                "last_event_sequence": 0,
            }
            task = {
                "run_id": run_id,
                "resolved_config": {"publication_targets": [{"id": "html-target", "format": "html"}]},
            }
            run_path = main_run_dir / "run.json"
            events_path = main_run_dir / "events.jsonl"
            task_path = main_task_dir / "tehtava.json"
            run_path.write_text(json.dumps(run), encoding="utf-8")
            events_path.write_text("", encoding="utf-8")
            task_path.write_text(json.dumps(task), encoding="utf-8")
            (public / "data/producer").mkdir(parents=True, exist_ok=True)
            event = {
                "event_id": "33333333-3333-4333-8333-333333333333",
                "run_id": run_id,
                "sequence": 1,
                "event_type": "publication_started",
                "occurred_at": "2026-12-02T09:00:00+02:00",
                "actor": {"type": "system"},
                "references": {
                    "publication_id": "11111111-1111-4111-8111-111111111111",
                    "publication_request_id": "request-1",
                    "delivery_id": "22222222-2222-4222-8222-222222222222",
                    "target_id": "html-target",
                },
                "details": {"path": "publications/p1/index.html"},
            }
            updated = dict(run)
            updated["last_event_sequence"] = 1
            updated["publications"] = [{
                "publication_id": "11111111-1111-4111-8111-111111111111",
                "publication_request_id": "request-1",
                "delivery_id": "22222222-2222-4222-8222-222222222222",
                "target_id": "html-target",
                "artifact_ids": ["artifact-1"],
                "status": "pending",
                "published_path": "publications/p1/index.html",
                "verification_status": "not_run",
            }]
            with patch("scripts.prepare_v2_publications.prepare_publications",
                       return_value={"run": updated, "events": [event], "plans": [FakePlan()]}):
                result = prepare_all(archive, public, payloads, manifest, main_root=public)
            self.assertEqual(len(result), 1)
            self.assertTrue((main_run_dir / "run.json").is_file())
            self.assertFalse((archive / "runs" / run_id / "run.json").exists())
            self.assertTrue((archive / "publication-intents" / "11111111-1111-4111-8111-111111111111.json").is_file())

    def test_rss_intent_allows_aggregate_feed_digest_to_change(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp)
            base = {
                "run_id": "run-1",
                "publication_id": "rss-item-1",
                "publication_request_id": "request-1",
                "delivery_id": "delivery-1",
                "target_id": "rss-target",
                "format": "rss",
                "path": "feeds/topic/news.xml",
                "payload_sha256": "a" * 64,
                "payload_digest": "a" * 64,
                "content_digest": "c" * 64,
            }
            persist_publication_intent(archive, base)
            original = (archive / "publication-intents/rss-item-1.json").read_bytes()
            appended_feed = {**base, "payload_sha256": "b" * 64, "payload_digest": "b" * 64}
            persist_publication_intent(archive, appended_feed)
            self.assertEqual(
                (archive / "publication-intents/rss-item-1.json").read_bytes(),
                original,
            )

    def test_rss_intent_still_rejects_changed_logical_item(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp)
            base = {
                "run_id": "run-1",
                "publication_id": "rss-item-1",
                "publication_request_id": "request-1",
                "delivery_id": "delivery-1",
                "target_id": "rss-target",
                "format": "rss",
                "path": "feeds/topic/news.xml",
                "payload_sha256": "a" * 64,
                "payload_digest": "a" * 64,
                "content_digest": "c" * 64,
            }
            persist_publication_intent(archive, base)
            changed_item = {**base, "content_digest": "d" * 64}
            with self.assertRaisesRegex(ValueError, "publication_intent_immutable_conflict"):
                persist_publication_intent(archive, changed_item)

    def test_html_intent_still_rejects_changed_payload_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp)
            base = {
                "run_id": "run-1",
                "publication_id": "html-item-1",
                "publication_request_id": "request-1",
                "delivery_id": "delivery-1",
                "target_id": "html-target",
                "format": "html",
                "path": "publications/topic/item/index.html",
                "payload_sha256": "a" * 64,
                "payload_digest": "a" * 64,
                "content_digest": "c" * 64,
            }
            persist_publication_intent(archive, base)
            changed_payload = {**base, "payload_sha256": "b" * 64, "payload_digest": "b" * 64}
            with self.assertRaisesRegex(ValueError, "publication_intent_immutable_conflict"):
                persist_publication_intent(archive, changed_payload)

    def test_apply_payloads_is_idempotent_and_writes_only_manifest_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            public = root / "public"
            payloads = root / "payloads"
            public.mkdir()
            payloads.mkdir()
            payload = b"<html>safe</html>"
            payload_file = payloads / "one.payload"
            payload_file.write_bytes(payload)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([{
                "path": "publications/p1/index.html",
                "payload_file": str(payload_file),
                "payload_sha256": __import__("hashlib").sha256(payload).hexdigest(),
            }]), encoding="utf-8")
            self.assertEqual(apply_payloads(manifest, payloads, public), ["publications/p1/index.html"])
            self.assertEqual(apply_payloads(manifest, payloads, public), [])
            self.assertEqual((public / "publications/p1/index.html").read_bytes(), payload)
            self.assertEqual(sorted(path.name for path in public.iterdir()), ["publications"])

    def test_apply_payloads_rejects_payload_outside_staging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            public = root / "public"
            payloads = root / "payloads"
            payloads.mkdir()
            public.mkdir()
            outside = root / "outside.payload"
            outside.write_bytes(b"bad")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([{
                "path": "publications/p1/index.html",
                "payload_file": str(outside),
                "payload_sha256": "0" * 64,
            }]), encoding="utf-8")
            with self.assertRaises(ValueError):
                apply_payloads(manifest, payloads, public)


if __name__ == "__main__":
    unittest.main()
