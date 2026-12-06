"""Tests for archive + exact main commit gated inbox cleanup."""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.cleanup_published_inbox import cleanup_published_inbox
from scripts.delivery_envelope import create_delivery_envelope
from scripts.v2_receiver import ReceiverError


class PublishedInboxCleanupTests(unittest.TestCase):
    def fixture(self, root: Path):
        archive = root / "archive"
        public = root / "public"
        inbox = root / "inbox"
        archive.mkdir()
        public.mkdir()
        inbox.mkdir()
        delivery_id = "123e4567-e89b-42d3-a456-426614174000"
        run_id = "run-1"
        publication_id = "223e4567-e89b-42d3-a456-426614174000"
        artifact = b"<p>report</p>"
        delivery = {
            "delivery_id": delivery_id,
            "run_id": run_id,
            "artifacts": [{
                "artifact_id": "report",
                "path": f"deliveries/{delivery_id}/artifacts/report.html",
                "size_bytes": len(artifact),
                "sha256": hashlib.sha256(artifact).hexdigest(),
            }],
        }
        archived_package = archive / "deliveries" / run_id / delivery_id
        archived_package.mkdir(parents=True)
        (archived_package / "delivery.json").write_text(
            json.dumps(delivery, indent=2) + "\n", encoding="utf-8"
        )
        artifact_path = archived_package / "artifacts" / "report.html"
        artifact_path.parent.mkdir()
        artifact_path.write_bytes(artifact)

        # Inboxissa on vain nykyisen sopimuksen mukainen JSON-kääre.
        inbox_package = inbox / "deliveries" / delivery_id
        inbox_package.mkdir(parents=True)
        envelope = create_delivery_envelope(delivery, {"report": artifact})
        (inbox_package / "delivery.json").write_text(
            json.dumps(envelope, indent=2) + "\n", encoding="utf-8"
        )

        superseded_id = "aabbccdd-eeff-4a11-8b22-334455667788"
        superseded_delivery = {"delivery_id": superseded_id, "run_id": run_id, "artifacts": []}
        superseded_archive = archive / "deliveries" / run_id / superseded_id
        superseded_archive.mkdir(parents=True)
        (superseded_archive / "delivery.json").write_text(
            json.dumps(superseded_delivery, indent=2) + "\n", encoding="utf-8"
        )
        superseded_inbox = inbox / "deliveries" / superseded_id
        superseded_inbox.mkdir(parents=True)
        superseded_envelope = create_delivery_envelope(superseded_delivery, {})
        (superseded_inbox / "delivery.json").write_text(
            json.dumps(superseded_envelope, indent=2) + "\n", encoding="utf-8"
        )

        public_path = "publications/topic-a/research/" + publication_id + "/index.html"
        public_file = public / public_path
        public_file.parent.mkdir(parents=True, exist_ok=True)
        payload = b"<!doctype html><p>report</p>"
        public_file.write_bytes(payload)
        subprocess.run(["git", "-C", str(public), "init"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(public), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(public), "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", str(public), "add", "."], check=True)
        subprocess.run(["git", "-C", str(public), "commit", "-m", "publish"], check=True, capture_output=True)
        main_revision = subprocess.run(
            ["git", "-C", str(public), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()

        run = {
            "run_id": run_id,
            "deliveries": [
                {"delivery_id": delivery_id, "status": "accepted"},
                {"delivery_id": superseded_id, "status": "superseded"},
            ],
            "publications": [{
                "publication_id": publication_id,
                "delivery_id": delivery_id,
                "status": "pending",
                "revision": main_revision,
                "published_path": public_path,
                "verification_status": "not_run",
            }],
        }
        run_path = archive / "runs" / run_id / "run.json"
        run_path.parent.mkdir(parents=True, exist_ok=True)
        run_path.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
        manifest = [{
            "run_id": run_id,
            "delivery_id": delivery_id,
            "publication_id": publication_id,
            "path": public_path,
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
        }]
        manifest_path = root / "publication-manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return archive, public, inbox, manifest_path, main_revision, delivery_id

    def test_removes_json_envelopes_only_after_archive_and_main_match(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, revision, delivery_id = self.fixture(Path(temp))
            removed = cleanup_published_inbox(archive, public, inbox, manifest, revision)
            self.assertEqual(len(removed), 3)
            self.assertFalse((inbox / "deliveries" / delivery_id).exists())
            self.assertFalse((inbox / "deliveries" / "aabbccdd-eeff-4a11-8b22-334455667788").exists())

    def test_wrong_main_revision_preserves_inbox(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, revision, delivery_id = self.fixture(Path(temp))
            with self.assertRaisesRegex(ReceiverError, "main_revision_not_checked_out"):
                cleanup_published_inbox(archive, public, inbox, manifest, "0" * 40)
            self.assertTrue((inbox / "deliveries" / delivery_id / "delivery.json").is_file())

    def test_later_main_commit_keeps_publication_ancestor_and_allows_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, original_revision, delivery_id = self.fixture(Path(temp))
            (public / "unrelated.txt").write_text("later harmless commit", encoding="utf-8")
            subprocess.run(["git", "-C", str(public), "add", "."], check=True)
            subprocess.run(["git", "-C", str(public), "commit", "-m", "unrelated later change"], check=True, capture_output=True)
            later_revision = subprocess.run(
                ["git", "-C", str(public), "rev-parse", "HEAD"],
                check=True, capture_output=True, text=True,
            ).stdout.strip()
            self.assertNotEqual(original_revision, later_revision)
            removed = cleanup_published_inbox(archive, public, inbox, manifest, later_revision)
            self.assertEqual(len(removed), 3)
            self.assertFalse((inbox / "deliveries" / delivery_id).exists())

    def test_non_ancestor_archive_revision_preserves_inbox(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, revision, delivery_id = self.fixture(Path(temp))
            run_path = archive / "runs" / "run-1" / "run.json"
            run = json.loads(run_path.read_text(encoding="utf-8"))
            run["publications"][0]["revision"] = "f" * 40
            run_path.write_text(json.dumps(run), encoding="utf-8")
            with self.assertRaisesRegex(ReceiverError, "archive_main_revision_mismatch"):
                cleanup_published_inbox(archive, public, inbox, manifest, revision)
            self.assertTrue((inbox / "deliveries" / delivery_id / "delivery.json").is_file())

    def test_main_digest_mismatch_preserves_inbox(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, revision, delivery_id = self.fixture(Path(temp))
            public_file = next((public / "publications").rglob("index.html"))
            public_file.write_text("tampered", encoding="utf-8")
            with self.assertRaisesRegex(ReceiverError, "main_publication_digest_mismatch"):
                cleanup_published_inbox(archive, public, inbox, manifest, revision)
            self.assertTrue((inbox / "deliveries" / delivery_id / "delivery.json").is_file())

    def test_archive_inbox_payload_mismatch_preserves_envelope(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, revision, delivery_id = self.fixture(Path(temp))
            archive_artifact = next((archive / "deliveries" / "run-1" / delivery_id).rglob("report.html"))
            archive_artifact.write_text("tampered archive", encoding="utf-8")
            with self.assertRaisesRegex(ReceiverError, "inbox_archive_content_mismatch"):
                cleanup_published_inbox(archive, public, inbox, manifest, revision)
            self.assertTrue((inbox / "deliveries" / delivery_id / "delivery.json").is_file())

    def test_invalid_inbox_envelope_preserves_inbox(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, revision, delivery_id = self.fixture(Path(temp))
            envelope_path = inbox / "deliveries" / delivery_id / "delivery.json"
            envelope_path.write_text('{"envelope_version":"1.0"}}', encoding="utf-8")
            with self.assertRaisesRegex(ReceiverError, "inbox_delivery_envelope_invalid"):
                cleanup_published_inbox(archive, public, inbox, manifest, revision)
            self.assertTrue(envelope_path.is_file())


    def test_removes_rejected_delivery_only_after_archive_and_receipt_match(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, revision, accepted_id = self.fixture(Path(temp))
            rejected_id = "323e4567-e89b-42d3-a456-426614174000"
            artifact = b"<p>rejected report</p>"
            delivery = {
                "delivery_id": rejected_id, "run_id": "run-1",
                "artifacts": [{
                    "artifact_id": "report",
                    "path": f"deliveries/{rejected_id}/artifacts/report.html",
                    "size_bytes": len(artifact),
                    "sha256": hashlib.sha256(artifact).hexdigest(),
                }],
            }
            inbox_package = inbox / "deliveries" / rejected_id
            inbox_package.mkdir(parents=True)
            (inbox_package / "delivery.json").write_text(
                json.dumps(create_delivery_envelope(delivery, {"report": artifact})),
                encoding="utf-8",
            )
            archived_package = archive / "deliveries" / "run-1" / rejected_id
            archived_package.mkdir(parents=True)
            (archived_package / "delivery.json").write_text(
                json.dumps(delivery, indent=2) + "\n", encoding="utf-8"
            )
            (archived_package / "artifacts").mkdir()
            (archived_package / "artifacts" / "report.html").write_bytes(artifact)
            run_path = archive / "runs" / "run-1" / "run.json"
            run = json.loads(run_path.read_text(encoding="utf-8"))
            run["deliveries"].append({"delivery_id": rejected_id, "status": "rejected"})
            run_path.write_text(json.dumps(run), encoding="utf-8")

            cleanup_published_inbox(archive, public, inbox, manifest, revision)
            self.assertFalse(inbox_package.exists())

    def test_removes_quarantine_only_after_record_and_original_bytes_match(self):
        with tempfile.TemporaryDirectory() as temp:
            archive, public, inbox, manifest, revision, accepted_id = self.fixture(Path(temp))
            quarantined_id = "423e4567-e89b-42d3-a456-426614174000"
            inbox_package = inbox / "deliveries" / quarantined_id
            inbox_package.mkdir(parents=True)
            original = b'{"envelope_version":"broken"'
            (inbox_package / "delivery.json").write_bytes(original)
            quarantine_dir = archive / "quarantine" / quarantined_id / ("a" * 40)
            quarantine_dir.mkdir(parents=True)
            (quarantine_dir / "delivery.json").write_bytes(original)
            (quarantine_dir / "quarantine.json").write_text(
                json.dumps({
                    "status": "quarantined", "delivery_id": quarantined_id,
                    "files": ["delivery.json"],
                }),
                encoding="utf-8",
            )

            cleanup_published_inbox(archive, public, inbox, manifest, revision)
            self.assertFalse(inbox_package.exists())


if __name__ == "__main__":
    unittest.main()
