"""Integration-style recovery tests for archive-first publication and Pages verification."""
from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from pathlib import Path
from unittest.mock import patch

from scripts.build_pages import build_pages
from scripts.record_pages_result import record_result
from scripts.verify_pages import verify_pages


class FakeResponse:
    status = 200

    def __init__(self, content: bytes):
        self.content = content

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.content


class PublicationRecoveryTests(unittest.TestCase):
    def fixture(self, root: Path):
        archive = root / "archive"
        public = root / "public"
        output = root / "pages-site"
        private_manifest = root / "private-publication-manifest.json"
        pages_manifest = root / "private-pages-manifest.json"
        run_dir = archive / "runs" / "run-1"
        run_dir.mkdir(parents=True)
        public_file = public / "publications" / "p1" / "index.html"
        public_file.parent.mkdir(parents=True)
        content = b"<!doctype html><html lang='fi'><title>Approved</title></html>"
        public_file.write_bytes(content)
        (public / "deliveries").mkdir()
        (public / "deliveries" / "raw.json").write_text('{"private":true}', encoding="utf-8")
        publication_id = "11111111-1111-4111-8111-111111111111"
        delivery_id = "22222222-2222-4222-8222-222222222222"
        run = {
            "run_id": "run-1",
            "last_event_sequence": 1,
            "updated_at": "2026-12-02T09:00:00+02:00",
            "publications": [{
                "publication_id": publication_id,
                "publication_request_id": "request-1",
                "delivery_id": delivery_id,
                "target_id": "html-target",
                "artifact_ids": ["artifact-1"],
                "status": "pending",
                "published_path": "publications/p1/index.html",
                "verification_status": "not_run",
            }],
        }
        (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
        started = {
            "event_id": "33333333-3333-4333-8333-333333333333",
            "run_id": "run-1",
            "sequence": 1,
            "event_type": "publication_started",
            "occurred_at": "2026-12-02T09:00:00+02:00",
            "actor": {"type": "system"},
            "references": {
                "publication_id": publication_id,
                "publication_request_id": "request-1",
                "delivery_id": delivery_id,
                "target_id": "html-target",
            },
            "details": {
                "path": "publications/p1/index.html",
                "content_digest": "a" * 64,
            },
        }
        (run_dir / "events.jsonl").write_text(json.dumps(started) + "\n", encoding="utf-8")
        private_manifest.write_text(json.dumps([{
            "run_id": "run-1",
            "publication_id": publication_id,
            "publication_request_id": "request-1",
            "delivery_id": delivery_id,
            "target_id": "html-target",
            "path": "publications/p1/index.html",
            "content_digest": "a" * 64,
        }]), encoding="utf-8")
        return archive, public, output, private_manifest, pages_manifest, run_dir, content

    def record(self, archive, manifest, result, revision="a" * 40, reason=None):
        with patch("scripts.record_pages_result.load_schema_catalog", return_value=({}, [])), \
             patch("scripts.record_pages_result.validate_data", return_value=[]), \
             patch("scripts.record_pages_result.validate_run_references", return_value=[]), \
             patch("scripts.record_pages_result.validate_event_stream", return_value=[]), \
             patch("scripts.record_pages_result.utc_now", return_value="2026-12-02T09:30:00+02:00"):
            return record_result(
                archive, manifest, result=result,
                public_base_url="https://mikknikk.github.io/aiheseuranta/",
                main_revision=revision, reason=reason,
            )

    def test_partial_success_and_pages_retry_keep_one_immutable_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, output, private_manifest, pages_manifest, run_dir, content = self.fixture(Path(temp))

            # A public commit exists, but the canonical commit event has not yet been recorded.
            self.record(archive, private_manifest, "committed")
            self.record(archive, private_manifest, "committed")
            events = [json.loads(line) for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(sum(event["event_type"] == "publication_committed" for event in events), 1)

            # A Pages failure is recorded as retryable; it does not mint a new publication ID.
            self.record(archive, private_manifest, "failed", reason="CDN delay")
            failed_run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(failed_run["publications"][0]["status"], "pending")
            self.assertEqual(failed_run["publications"][0]["verification_status"], "failed")

            # A later Pages attempt verifies the same bytes and publication identity.
            manifest = build_pages(public, archive, output, pages_manifest)
            self.assertTrue((output / "publications/p1/index.html").exists())
            self.assertFalse((output / "deliveries/raw.json").exists())
            deployed = {
                "publications/p1/index.html": content,
                "index.html": (output / "index.html").read_bytes(),
            }
            def fetch(request, timeout=20):
                path = urlsplit(request.full_url).path.split("/aiheseuranta/", 1)[-1]
                return FakeResponse(deployed[path])
            with patch("scripts.verify_pages.urllib.request.urlopen", side_effect=fetch):
                self.assertEqual(
                    verify_pages(
                        "https://mikknikk.github.io/aiheseuranta/",
                        pages_manifest,
                        attempts=1,
                    ),
                    ["publications/p1/index.html", "index.html"],
                )
            self.record(archive, private_manifest, "passed")
            final_run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
            final_events = [json.loads(line) for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(final_run["publications"][0]["status"], "published")
            self.assertEqual(final_run["publications"][0]["verification_status"], "passed")
            self.assertEqual(len({item["publication_id"] for item in final_run["publications"]}), 1)
            self.assertEqual(
                [event["event_type"] for event in final_events],
                ["publication_started", "publication_committed", "publication_failed", "publication_verified"],
            )


if __name__ == "__main__":
    unittest.main()
