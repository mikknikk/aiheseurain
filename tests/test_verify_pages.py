"""Tests for Pages deployment verification without network access."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
    def test_verifies_exact_published_bytes(self):
        content = b"<html>published</html>"
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / "manifest.json"
            manifest.write_text(json.dumps([{
                "path": "publications/p1/index.html",
                "sha256": hashlib.sha256(content).hexdigest(),
            }]), encoding="utf-8")
            with patch("scripts.verify_pages.urllib.request.urlopen", return_value=FakeResponse(content)) as fetch:
                result = verify_pages("https://example.github.io/site/", manifest)
            self.assertEqual(result, ["publications/p1/index.html"])
            self.assertIn("publications/p1/index.html", fetch.call_args.args[0].full_url)

    def test_rejects_mismatched_deployed_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / "manifest.json"
            manifest.write_text(json.dumps([{
                "path": "index.html",
                "sha256": "0" * 64,
            }]), encoding="utf-8")
            with patch("scripts.verify_pages.urllib.request.urlopen", return_value=FakeResponse(b"different")):
                with self.assertRaises(PagesVerificationError):
                    verify_pages("https://example.github.io/site/", manifest)

    def test_rejects_invalid_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / "manifest.json"
            manifest.write_text("{}", encoding="utf-8")
            with self.assertRaises(PagesVerificationError):
                verify_pages("https://example.github.io/site/", manifest)


if __name__ == "__main__":
    unittest.main()
