"""Tests for recording Pages outcomes in canonical run history."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.record_pages_result import record_result


class RecordPagesResultTests(unittest.TestCase):
    def fixture(self, root: Path):
        archive = root / "archive"
        run_dir = archive / "runs" / "run-1"
        run_dir.mkdir(parents=True)
        run = {
            "run_id": "run-1",
            "last_event_sequence": 0,
            "updated_at": "2026-12-02T09:00:00+02:00",
            "publications": [{
                "publication_id": "11111111-1111-4111-8111-111111111111",
                "publication_request_id": "request-1",
                "delivery_id": "22222222-2222-4222-8222-222222222222",
                "target_id": "target-1",
                "artifact_ids": ["artifact-1"],
                "status": "pending",
                "published_path": "publications/p1/index.html",
                "verification_status": "not_run",
            }],
        }
        (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
        (run_dir / "events.jsonl").write_text("", encoding="utf-8")
        manifest = root / "manifest.json"
        manifest.write_text(json.dumps([{
            "run_id": "run-1",
            "publication_id": run["publications"][0]["publication_id"],
            "publication_request_id": "request-1",
            "delivery_id": run["publications"][0]["delivery_id"],
            "target_id": "target-1",
            "path": "publications/p1/index.html",
            "content_digest": "a" * 64,
        }]), encoding="utf-8")
        return archive, manifest, run_dir

    def call(self, archive, manifest, result, revision="a" * 40, **kwargs):
        with patch("scripts.record_pages_result.load_schema_catalog", return_value=({}, [])), \
             patch("scripts.record_pages_result.validate_data", return_value=[]), \
             patch("scripts.record_pages_result.validate_run_references", return_value=[]), \
             patch("scripts.record_pages_result.validate_event_stream", return_value=[]), \
             patch("scripts.record_pages_result.utc_now", return_value="2026-12-02T09:30:00+02:00"):
            return record_result(
                archive, manifest, result=result,
                public_base_url="https://mikknikk.github.io/aiheseuranta/",
                main_revision=revision, **kwargs,
            )

    def read_run(self, run_dir):
        return json.loads((run_dir / "run.json").read_text(encoding="utf-8"))

    def read_events(self, run_dir):
        return [json.loads(line) for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]

    def test_script_can_be_invoked_from_an_unrelated_working_directory(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "record_pages_result.py"
        with tempfile.TemporaryDirectory() as temp:
            environment = os.environ.copy()
            environment.pop("PYTHONPATH", None)
            completed = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=temp,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("--main-revision", completed.stdout)

    def test_commit_is_recorded_as_pending_not_verified(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, manifest, run_dir = self.fixture(Path(temp))
            self.call(archive, manifest, "committed")
            run = self.read_run(run_dir)
            self.assertEqual(run["publications"][0]["status"], "pending")
            self.assertEqual(run["publications"][0]["verification_status"], "not_run")
            events = self.read_events(run_dir)
            self.assertEqual(events[0]["event_type"], "publication_committed")
            self.assertEqual(events[0]["details"]["head_sha"], "a" * 40)

    def test_verification_marks_publication_published(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, manifest, run_dir = self.fixture(Path(temp))
            self.call(archive, manifest, "committed")
            self.call(archive, manifest, "passed")
            run = self.read_run(run_dir)
            self.assertEqual(run["publications"][0]["status"], "published")
            self.assertEqual(run["publications"][0]["verification_status"], "passed")
            self.assertEqual(self.read_events(run_dir)[-1]["event_type"], "publication_verified")

    def test_failed_verification_remains_retryable(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, manifest, run_dir = self.fixture(Path(temp))
            self.call(archive, manifest, "committed")
            self.call(archive, manifest, "failed", reason="Pages not yet available")
            run = self.read_run(run_dir)
            self.assertEqual(run["publications"][0]["status"], "pending")
            self.assertEqual(run["publications"][0]["verification_status"], "failed")
            self.assertEqual(self.read_events(run_dir)[-1]["event_type"], "publication_failed")


    def test_commit_retry_does_not_replace_original_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, manifest, run_dir = self.fixture(Path(temp))
            self.call(archive, manifest, "committed", revision="a" * 40)
            self.call(archive, manifest, "committed", revision="b" * 40)
            run = self.read_run(run_dir)
            events = self.read_events(run_dir)
            self.assertEqual(run["publications"][0]["revision"], "a" * 40)
            self.assertEqual(events[0]["details"]["head_sha"], "a" * 40)
            self.assertEqual(len(events), 1)

    def test_later_failed_deployment_does_not_revoke_verified_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, manifest, run_dir = self.fixture(Path(temp))
            self.call(archive, manifest, "committed")
            self.call(archive, manifest, "passed")
            self.call(archive, manifest, "failed", revision="b" * 40)
            run = self.read_run(run_dir)
            events = self.read_events(run_dir)
            self.assertEqual(run["publications"][0]["status"], "published")
            self.assertEqual(run["publications"][0]["verification_status"], "passed")
            self.assertEqual([event["event_type"] for event in events], [
                "publication_committed", "publication_verified"
            ])

    def test_repeated_commit_recording_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, manifest, run_dir = self.fixture(Path(temp))
            self.call(archive, manifest, "committed")
            self.call(archive, manifest, "committed")
            events = self.read_events(run_dir)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["event_type"], "publication_committed")


if __name__ == "__main__":
    unittest.main()
