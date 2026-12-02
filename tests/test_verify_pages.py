"""Tests for Pages deployment verification without real network access."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from scripts.verify_pages import PagesVerificationError, verify_pages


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


class PagesVerificationTests(unittest.TestCase):
    def manifest(self, root: Path, content: bytes, path: str = "publications/p1/index.html") -> Path:
        target = root / "manifest.json"
        target.write_text(json.dumps([{
            "path": path,
            "sha256": hashlib.sha256(content).hexdigest(),
        }]), encoding="utf-8")
        return target

    def test_verifies_exact_published_bytes(self):
        content = b"<html>published</html>"
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.manifest(Path(temp), content)
            with patch("scripts.verify_pages.urllib.request.urlopen", return_value=FakeResponse(content)) as fetch:
                result = verify_pages("https://example.github.io/site/", manifest)
            self.assertEqual(result, ["publications/p1/index.html"])
            self.assertIn("publications/p1/index.html", fetch.call_args.args[0].full_url)

    def test_retries_temporary_unavailability(self):
        content = b"published"
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.manifest(Path(temp), content)
            with patch(
                "scripts.verify_pages.urllib.request.urlopen",
                side_effect=[URLError("not ready"), FakeResponse(content)],
            ) as fetch, patch("scripts.verify_pages.time.sleep"):
                result = verify_pages("https://example.github.io/site/", manifest, attempts=2)
            self.assertEqual(result, ["publications/p1/index.html"])
            self.assertEqual(fetch.call_count, 2)

    def test_rejects_mismatched_deployed_bytes_without_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.manifest(Path(temp), b"expected")
            with patch("scripts.verify_pages.urllib.request.urlopen", return_value=FakeResponse(b"different")) as fetch:
                with self.assertRaises(PagesVerificationError):
                    verify_pages("https://example.github.io/site/", manifest, attempts=3)
            self.assertEqual(fetch.call_count, 1)

    def test_rejects_invalid_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / "manifest.json"
            manifest.write_text("{}", encoding="utf-8")
            with self.assertRaises(PagesVerificationError):
                verify_pages("https://example.github.io/site/", manifest)

    def test_rejects_unsafe_manifest_path(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.manifest(Path(temp), b"x", "../private.html")
            with self.assertRaises(PagesVerificationError):
                verify_pages("https://example.github.io/site/", manifest)

    def test_rejects_non_https_base_url(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = self.manifest(Path(temp), b"x")
            with self.assertRaises(PagesVerificationError):
                verify_pages("http://example.github.io/site/", manifest)


if __name__ == "__main__":
    unittest.main()
