"""Tests for exact staged publication and Pages artifact security scans."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.scan_publication_artifacts import (
    PublicationArtifactScanError,
    scan_pages_directory,
    scan_payload_manifest,
)


class PublicationArtifactScanTests(unittest.TestCase):
    def test_cli_imports_when_invoked_outside_repository_root(self):
        with tempfile.TemporaryDirectory() as temp:
            script = Path(__file__).resolve().parents[1] / "scripts" / "scan_publication_artifacts.py"
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=temp, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_scans_exact_payload_bytes_and_binds_manifest_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            payload_root = root / "payloads"
            payload_root.mkdir()
            content = b"<!doctype html><html lang='fi'><body>Public article</body></html>"
            payload = payload_root / "one.payload"
            payload.write_bytes(content)
            manifest = root / "publication-manifest.json"
            manifest.write_text(json.dumps([{
                "publication_id": "11111111-1111-4111-8111-111111111111",
                "path": "publications/one/index.html",
                "payload_file": str(payload),
                "payload_sha256": hashlib.sha256(content).hexdigest(),
            }]), encoding="utf-8")
            report = scan_payload_manifest(manifest, payload_root)
            self.assertTrue(report["passed"])
            self.assertEqual(report["artifact_count"], 1)
            self.assertEqual(report["manifest_sha256"], hashlib.sha256(manifest.read_bytes()).hexdigest())

    def test_blocks_synthetic_github_secret_in_final_payload(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            payload_root = root / "payloads"
            payload_root.mkdir()
            content = ("<p>token ghp_" + ("A" * 36) + "</p>").encode()
            payload = payload_root / "one.payload"
            payload.write_bytes(content)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([{
                "publication_id": "11111111-1111-4111-8111-111111111111",
                "path": "publications/one/index.html",
                "payload_file": str(payload),
                "payload_sha256": hashlib.sha256(content).hexdigest(),
            }]), encoding="utf-8")
            report = scan_payload_manifest(manifest, payload_root)
            self.assertFalse(report["passed"])
            self.assertTrue(any(item["code"] == "github_token" for item in report["findings"]))

    def test_blocks_synthetic_personal_phone_number(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            payload_root = root / "payloads"
            payload_root.mkdir()
            content = b"<p>Call +358 40 1234567</p>"
            payload = payload_root / "one.payload"
            payload.write_bytes(content)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([{
                "publication_id": "11111111-1111-4111-8111-111111111111",
                "path": "publications/one/index.html",
                "payload_file": str(payload),
                "payload_sha256": hashlib.sha256(content).hexdigest(),
            }]), encoding="utf-8")
            report = scan_payload_manifest(manifest, payload_root)
            self.assertFalse(report["passed"])
            self.assertEqual(report["blocking_findings"], 1)

    def test_blocks_payload_digest_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            payload_root = root / "payloads"
            payload_root.mkdir()
            payload = payload_root / "one.payload"
            payload.write_bytes(b"<p>Public</p>")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([{
                "publication_id": "11111111-1111-4111-8111-111111111111",
                "path": "publications/one/index.html",
                "payload_file": str(payload),
                "payload_sha256": "0" * 64,
            }]), encoding="utf-8")
            with self.assertRaisesRegex(PublicationArtifactScanError, "digest_mismatch"):
                scan_payload_manifest(manifest, payload_root)

    def test_pages_scan_blocks_manifest_digest_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pages = root / "pages"
            pages.mkdir()
            (pages / "index.html").write_text("<p>Published</p>", encoding="utf-8")
            manifest = root / "pages-manifest.json"
            manifest.write_text(json.dumps([{
                "path": "index.html",
                "sha256": "0" * 64,
                "size_bytes": str(len(b"<p>Published</p>")),
            }]), encoding="utf-8")
            with self.assertRaisesRegex(PublicationArtifactScanError, "digest_mismatch"):
                scan_pages_directory(manifest, pages)

    def test_pages_scan_requires_exact_manifest_file_set_and_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pages = root / "pages"
            pages.mkdir()
            content = b"<!doctype html><html lang='fi'><body>Published</body></html>"
            (pages / "index.html").write_bytes(content)
            manifest = root / "pages-manifest.json"
            manifest.write_text(json.dumps([{
                "path": "index.html",
                "sha256": hashlib.sha256(content).hexdigest(),
                "size_bytes": str(len(content)),
            }]), encoding="utf-8")
            report = scan_pages_directory(manifest, pages)
            self.assertTrue(report["passed"])
            (pages / "unlisted.html").write_text("not in manifest", encoding="utf-8")
            with self.assertRaisesRegex(PublicationArtifactScanError, "file_set_mismatch"):
                scan_pages_directory(manifest, pages)


if __name__ == "__main__":
    unittest.main()
