"""Tests for the allowlisted Pages site builder."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.build_pages import PagesBuildError, build_pages, collect_publications


class PagesBuildTests(unittest.TestCase):
    def test_cli_imports_when_invoked_outside_repository_root(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "build_pages.py"
        with tempfile.TemporaryDirectory() as temp:
            environment = os.environ.copy()
            environment.pop("PYTHONPATH", None)
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=temp,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--archive-root", result.stdout)

    def fixture(self, root: Path):
        public = root / "public"
        archive = root / "archive"
        output = root / "site"
        manifest = root / "private" / "manifest.json"
        (public / "publications" / "p-1").mkdir(parents=True)
        (public / "feeds").mkdir()
        (public / "config").mkdir()
        (public / "publications" / "p-1" / "index.html").write_text(
            "<!doctype html><title>Approved</title>", encoding="utf-8"
        )
        (public / "feeds" / "topic.xml").write_text(
            "<rss><channel /></rss>", encoding="utf-8"
        )
        (public / "config" / "secret.json").write_text('{"secret":"not-public"}', encoding="utf-8")
        run_dir = archive / "runs" / "run-1"
        run_dir.mkdir(parents=True)
        run = {
            "run_id": "run-1",
            "publications": [{
                "publication_id": "pub-1",
                "publication_request_id": "request-1",
                "delivery_id": "delivery-1",
                "target_id": "target-1",
                "artifact_ids": ["artifact-1"],
                "status": "pending",
                "published_path": "publications/p-1/index.html",
                "verification_status": "not_run",
                "revision": "a" * 40,
            }, {
                "publication_id": "pub-2",
                "publication_request_id": "request-2",
                "delivery_id": "delivery-1",
                "target_id": "target-2",
                "artifact_ids": ["artifact-1"],
                "status": "failed",
                "published_path": "feeds/topic.xml",
                "verification_status": "failed",
            }]
        }
        (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
        event = {
            "event_type": "publication_started",
            "references": {"publication_id": "pub-1"},
            "details": {"path": "publications/p-1/index.html"},
        }
        committed = {
            "event_type": "publication_committed",
            "references": {"publication_id": "pub-1"},
            "details": {"path": "publications/p-1/index.html", "head_sha": "a" * 40},
        }
        (run_dir / "events.jsonl").write_text(
            json.dumps(event) + "\n" + json.dumps(committed) + "\n",
            encoding="utf-8",
        )
        return public, archive, output, manifest

    def test_build_copies_only_pending_or_published_registered_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            public, archive, output, manifest_path = self.fixture(Path(temp))
            manifest = build_pages(public, archive, output, manifest_path)
            self.assertEqual(
                [item["path"] for item in manifest],
                ["publications/p-1/index.html", "index.html"],
            )
            self.assertTrue((output / "publications/p-1/index.html").exists())
            self.assertFalse((output / "config/secret.json").exists())
            self.assertFalse((output / "feeds/topic.xml").exists())
            self.assertTrue((output / "index.html").exists())
            self.assertFalse((output / "publication-manifest.json").exists())
            self.assertTrue(manifest_path.exists())
            private_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertNotIn("run_id", private_manifest[0])
            self.assertNotIn("publication_id", private_manifest[0])


    def test_intent_without_recorded_public_commit_is_not_published(self):
        with tempfile.TemporaryDirectory() as temp:
            public, archive, output, manifest_path = self.fixture(Path(temp))
            event_path = archive / "runs/run-1/events.jsonl"
            lines = event_path.read_text(encoding="utf-8").splitlines()
            event_path.write_text(lines[0] + "\n", encoding="utf-8")
            manifest = build_pages(public, archive, output, manifest_path)
            self.assertEqual([item["path"] for item in manifest], ["index.html"])
            self.assertFalse((output / "publications/p-1/index.html").exists())

    def test_internal_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            public, archive, output, manifest = self.fixture(Path(temp))
            run_path = archive / "runs/run-1/run.json"
            run = json.loads(run_path.read_text(encoding="utf-8"))
            run["publications"][0]["published_path"] = "runs/secret.html"
            run_path.write_text(json.dumps(run), encoding="utf-8")
            with self.assertRaises(PagesBuildError):
                collect_publications(archive)

    def test_missing_publication_intent_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            public, archive, output, manifest = self.fixture(Path(temp))
            (archive / "runs/run-1/events.jsonl").write_text("", encoding="utf-8")
            with self.assertRaises(PagesBuildError):
                build_pages(public, archive, output, manifest)

    def test_missing_public_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            public, archive, output, manifest = self.fixture(Path(temp))
            (public / "publications/p-1/index.html").unlink()
            with self.assertRaises(PagesBuildError):
                build_pages(public, archive, output, manifest)

    def test_high_severity_secret_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            public, archive, output, manifest = self.fixture(Path(temp))
            (public / "publications/p-1/index.html").write_text(
                "ghp_abcdefghijklmnopqrstuvwxyz123456", encoding="utf-8"
            )
            with self.assertRaises(PagesBuildError):
                build_pages(public, archive, output, manifest)

    def test_traversal_and_backslash_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            public, archive, output, manifest = self.fixture(Path(temp))
            run_path = archive / "runs/run-1/run.json"
            run = json.loads(run_path.read_text(encoding="utf-8"))
            run["publications"][0]["published_path"] = "../escape.html"
            run_path.write_text(json.dumps(run), encoding="utf-8")
            with self.assertRaises(PagesBuildError):
                collect_publications(archive)


if __name__ == "__main__":
    unittest.main()
