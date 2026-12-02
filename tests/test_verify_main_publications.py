"""Tests for remote-main publication readback verification."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts.verify_main_publications import (
    MainPublicationVerificationError,
    verify_main_publications,
)


class VerifyMainPublicationsTests(unittest.TestCase):
    def fixture(self, root: Path, entries):
        manifest = root / "manifest.json"
        manifest.write_text(json.dumps(entries), encoding="utf-8")
        return manifest

    def test_verifies_remote_bytes_for_final_payload_per_path(self):
        old = b"older aggregate"
        current = b"latest aggregate"
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.fixture(Path(temp), [
                {"path": "feeds/topic.xml", "payload_sha256": hashlib.sha256(old).hexdigest()},
                {"path": "feeds/topic.xml", "payload_sha256": hashlib.sha256(current).hexdigest()},
            ])
            with patch(
                "scripts.verify_main_publications.subprocess.run",
                return_value=SimpleNamespace(stdout=current),
            ) as show:
                result = verify_main_publications(Path(temp), manifest, "a" * 40)
            self.assertEqual(result, ["feeds/topic.xml"])
            self.assertEqual(show.call_count, 1)
            self.assertEqual(show.call_args.args[0][-1], f"{'a' * 40}:feeds/topic.xml")

    def test_rejects_remote_digest_mismatch(self):
        expected = b"expected"
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.fixture(Path(temp), [{
                "path": "publications/p1/index.html",
                "payload_sha256": hashlib.sha256(expected).hexdigest(),
            }])
            with patch(
                "scripts.verify_main_publications.subprocess.run",
                return_value=SimpleNamespace(stdout=b"different"),
            ):
                with self.assertRaises(MainPublicationVerificationError):
                    verify_main_publications(Path(temp), manifest, "a" * 40)

    def test_rejects_missing_remote_file(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.fixture(Path(temp), [{
                "path": "publications/p1/index.html",
                "payload_sha256": "a" * 64,
            }])
            with patch(
                "scripts.verify_main_publications.subprocess.run",
                side_effect=__import__("subprocess").CalledProcessError(128, "git show"),
            ):
                with self.assertRaises(MainPublicationVerificationError):
                    verify_main_publications(Path(temp), manifest, "a" * 40)

    def test_rejects_unsafe_path_and_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.fixture(Path(temp), [{
                "path": "../private.html",
                "payload_sha256": "a" * 64,
            }])
            with self.assertRaises(MainPublicationVerificationError):
                verify_main_publications(Path(temp), manifest, "a" * 40)
            safe_manifest = self.fixture(Path(temp), [{
                "path": "publications/p1/index.html",
                "payload_sha256": "a" * 64,
            }])
            with self.assertRaises(MainPublicationVerificationError):
                verify_main_publications(Path(temp), safe_manifest, "main")


if __name__ == "__main__":
    unittest.main()
