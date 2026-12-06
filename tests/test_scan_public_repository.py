"""Tests for whole-history scanning and branch path allowlists."""
from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.scan_public_repository import ScanError, _scan_blob, scan_repository


class PublicRepositoryScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "instance"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Security test")
        self._git("config", "user.email", "security-test@example.invalid")
        self._write("README.md", "Public instance test repository\n")
        self._commit("initial")
        self._git("branch", "inbox")
        self._git("branch", "arkisto")
        self._git("remote", "add", "origin", str(self.root))
        self._git("update-ref", "refs/remotes/origin/main", "HEAD")
        self._git("update-ref", "refs/remotes/origin/inbox", "refs/heads/inbox")
        self._git("update-ref", "refs/remotes/origin/arkisto", "refs/heads/arkisto")
        self.policy = Path(self.temp.name) / "policy.json"
        self.policy.write_text(json.dumps({
            "schema_version": "1.0.0",
            "branches": {
                "main": ["README.md", ".gitkeep"],
                "inbox": ["README.md", ".gitkeep"],
                "arkisto": ["README.md", ".gitkeep"],
            },
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def _git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def _write(self, path, value):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value, encoding="utf-8")

    def _commit(self, message):
        self._git("add", "-A")
        self._git("commit", "-m", message)

    def _scan(self):
        return scan_repository(self.root, self.policy, "example/instance")

    def test_uuid_timestamps_and_commit_shas_are_not_personal_data(self):
        data = (
            b'"check_id":"2c0fb397-dffa-47fe-b751-7c6e8430d793",'
            b'"observed_at":"2026-12-01T13:06:34+02:00",'
            b'"software_revision":"0a173d5aec2b5b0f2d10925e8d8217d8c449f596",'
            b'"workflow_run_id":"46633139934"'
        )
        findings = _scan_blob(data, {"data/queue-checks.jsonl"}, "synthetic-blob")
        self.assertFalse(any(item["code"] in {"finnish_personal_identity_code", "personal_phone_number"} for item in findings))

    def test_valid_synthetic_finnish_identity_code_is_detected(self):
        findings = _scan_blob(b"Synthetic ID: 010100A002H", {"sample.txt"}, "synthetic-blob")
        self.assertTrue(any(item["code"] == "finnish_personal_identity_code" for item in findings))

    def test_private_field_in_jsonl_is_detected(self):
        findings = _scan_blob(b'{"email":"private@example.invalid"}\n', {"data/private.jsonl"}, "synthetic-blob")
        self.assertTrue(any(item["code"] == "private_field" for item in findings))

    def test_synthetic_finnish_phone_number_is_detected(self):
        findings = _scan_blob(b"Call +358 40 1234567", {"sample.txt"}, "synthetic-blob")
        self.assertTrue(any(item["code"] == "personal_phone_number" for item in findings))

    def test_policy_is_independent_of_instance_repository_name(self):
        result = scan_repository(self.root, self.policy, "another/example-instance")
        self.assertTrue(result["passed"])
        self.assertEqual(result["repository"], "another/example-instance")

    def test_clean_all_branches_and_history_pass(self):
        result = self._scan()
        self.assertTrue(result["passed"])
        self.assertEqual(result["branches"], ["arkisto", "inbox", "main"])
        self.assertGreaterEqual(result["commits_checked"], 3)

    def test_report_contains_exact_tip_revision_for_every_required_branch(self):
        result = self._scan()
        self.assertEqual(set(result["branch_revisions"]), {"main", "inbox", "arkisto"})
        self.assertEqual(result["branch_revisions"]["main"], self._git("rev-parse", "refs/remotes/origin/main").stdout.decode().strip())

    def test_secret_removed_from_tip_is_still_found_in_history(self):
        token = "ghp_" + ("A" * 36)
        self._write("temporary.txt", token)
        self._commit("add synthetic secret")
        self._git("rm", "temporary.txt")
        self._commit("remove synthetic secret")
        self._git("update-ref", "refs/remotes/origin/main", "HEAD")
        result = self._scan()
        self.assertFalse(result["passed"])
        self.assertTrue(any(item["code"] == "github_token" for item in result["findings"]))

    def test_non_allowlisted_path_blocks_scan(self):
        self._write("private.txt", "synthetic harmless text")
        self._commit("add unexpected path")
        self._git("update-ref", "refs/remotes/origin/main", "HEAD")
        result = self._scan()
        self.assertFalse(result["passed"])
        self.assertTrue(any(item["code"] == "path_not_allowlisted" for item in result["findings"]))

    def test_missing_required_branch_fails_closed(self):
        self._git("update-ref", "-d", "refs/remotes/origin/inbox")
        with self.assertRaises(ScanError):
            self._scan()

    def test_quarantined_invalid_delivery_envelope_does_not_block_history_scan(self):
        data = b'{"envelope_version":"1.0"} trailing-brace}'
        paths = {
            "deliveries/delivery-id/delivery.json",
            "quarantine/delivery-id/inbox-revision/delivery.json",
        }
        findings = _scan_blob(data, paths, "synthetic-blob")
        self.assertFalse(any(item["code"] == "unparseable_structured_content" for item in findings))

    def test_quarantined_invalid_delivery_envelope_still_scans_raw_secrets(self):
        token = b"ghp_" + b"A" * 36
        data = b'{"token":"' + token + b'"} trailing-brace}'
        paths = {
            "deliveries/delivery-id/delivery.json",
            "quarantine/delivery-id/inbox-revision/delivery.json",
        }
        findings = _scan_blob(data, paths, "synthetic-blob")
        self.assertTrue(any(item["code"] == "github_token" for item in findings))
        self.assertFalse(any(item["code"] == "unparseable_structured_content" for item in findings))

    def test_invalid_json_outside_quarantine_still_blocks_scan(self):
        findings = _scan_blob(b'{"broken": }', {"data/config.json"}, "synthetic-blob")
        self.assertTrue(any(item["code"] == "unparseable_structured_content" for item in findings))

    def test_private_structured_field_blocks_scan(self):
        self._write("config.json", json.dumps({"email": "private@example.invalid"}))
        self._commit("add synthetic private field")
        self._git("update-ref", "refs/remotes/origin/main", "HEAD")
        result = self._scan()
        self.assertFalse(result["passed"])
        self.assertTrue(any(item["code"] == "private_field" for item in result["findings"]))


if __name__ == "__main__":
    unittest.main()
