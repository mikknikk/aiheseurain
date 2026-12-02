"""Tests for fail-closed A16 evidence recording in canonical V2 history."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.record_security_gate import SecurityGateError, record_gate


class RecordSecurityGateTests(unittest.TestCase):
    def test_cli_imports_when_invoked_outside_repository_root(self):
        with tempfile.TemporaryDirectory() as temp:
            script = Path(__file__).resolve().parents[1] / "scripts" / "record_security_gate.py"
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=temp, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def fixture(self, root: Path):
        archive = root / "archive"
        run_dir = archive / "runs" / "run-1"
        run_dir.mkdir(parents=True)
        publication_id = "11111111-1111-4111-8111-111111111111"
        delivery_id = "22222222-2222-4222-8222-222222222222"
        run = {
            "run_id": "run-1",
            "last_event_sequence": 0,
            "updated_at": "2026-12-02T09:00:00+02:00",
            "publications": [{
                "publication_id": publication_id,
                "publication_request_id": "request-1",
                "delivery_id": delivery_id,
                "target_id": "target-1",
                "status": "pending",
                "published_path": "publications/one/index.html",
            }],
        }
        (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
        (run_dir / "events.jsonl").write_text("", encoding="utf-8")
        manifest = root / "publication-manifest.json"
        manifest.write_text(json.dumps([{
            "run_id": "run-1",
            "publication_id": publication_id,
            "publication_request_id": "request-1",
            "delivery_id": delivery_id,
            "target_id": "target-1",
            "path": "publications/one/index.html",
            "content_digest": "a" * 64,
            "payload_sha256": "b" * 64,
        }]), encoding="utf-8")
        repo_report = root / "repository.json"
        repo_report.write_text(json.dumps({
            "passed": True, "blocking_findings": 0,
            "branches": ["main", "raportit-inbox", "raportit-arkisto"],
            "branch_revisions": {
                "main": "1" * 40,
                "raportit-inbox": "2" * 40,
                "raportit-arkisto": "3" * 40,
            },
        }), encoding="utf-8")
        config_report = root / "configuration.json"
        config_report.write_text(json.dumps([{"repository": "software", "passed": True}, {"repository": "instance", "passed": True}]), encoding="utf-8")
        dependency_report = root / "dependencies.json"
        dependency_report.write_text(json.dumps({"passed": True, "manifest_count": 1, "reports": [{"report_sha256": "d" * 64, "vulnerabilities": []}]}), encoding="utf-8")
        artifact_report = root / "artifacts.json"
        artifact_report.write_text(json.dumps({
            "passed": True,
            "phase": "pre_main",
            "blocking_findings": 0,
            "artifact_count": 1,
            "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "artifacts": [{
                "publication_id": publication_id,
                "path": "publications/one/index.html",
                "sha256": "b" * 64,
            }],
        }), encoding="utf-8")
        return archive, manifest, artifact_report, repo_report, config_report, dependency_report, run_dir

    def call_gate(self, fixture, now="2026-12-02T09:30:00+02:00"):
        archive, manifest, artifacts, repository, configuration, dependencies, _ = fixture
        with patch("scripts.record_security_gate.load_schema_catalog", return_value=({}, [])), \
             patch("scripts.record_security_gate.validate_data", return_value=[]), \
             patch("scripts.record_security_gate.validate_run_references", return_value=[]), \
             patch("scripts.record_security_gate.validate_event_stream", return_value=[]), \
             patch("scripts.record_security_gate.utc_now", return_value=now):
            return record_gate(
                archive, manifest, artifacts, repository, configuration, dependencies,
                phase="pre_main", software_revision="4" * 40, instance_revision="1" * 40,
            )

    def test_records_gate_evidence_once_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = self.fixture(Path(temp))
            self.assertEqual(self.call_gate(fixture), 1)
            before_retry = json.loads((fixture[-1] / "run.json").read_text(encoding="utf-8"))["updated_at"]
            self.assertEqual(self.call_gate(fixture, "2026-12-02T10:00:00+02:00"), 0)
            after_retry = json.loads((fixture[-1] / "run.json").read_text(encoding="utf-8"))["updated_at"]
            self.assertEqual(after_retry, before_retry)
            events = [json.loads(line) for line in (fixture[-1] / "events.jsonl").read_text().splitlines()]
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["event_type"], "publication_validated")
            gate = events[0]["details"]["security_gate"]
            self.assertEqual(gate["phase"], "pre_main")
            self.assertEqual(gate["status"], "passed")
            self.assertEqual(gate["artifact_sha256"], "b" * 64)

    def test_multiple_publications_on_same_rss_path_bind_to_final_aggregate(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = self.fixture(Path(temp))
            archive, manifest, artifacts, repository, configuration, dependencies, run_dir = fixture
            run_path = run_dir / "run.json"
            run = json.loads(run_path.read_text(encoding="utf-8"))
            second_id = "44444444-4444-4444-8444-444444444444"
            run["publications"].append({
                "publication_id": second_id,
                "publication_request_id": "request-2",
                "delivery_id": "22222222-2222-4222-8222-222222222222",
                "target_id": "rss-target",
                "status": "pending",
                "published_path": "feeds/topic.xml",
            })
            run_path.write_text(json.dumps(run), encoding="utf-8")
            entries = json.loads(manifest.read_text(encoding="utf-8"))
            entries[0]["path"] = "feeds/topic.xml"
            entries[0]["payload_sha256"] = "d" * 64
            entries.append({
                **entries[0],
                "publication_id": second_id,
                "publication_request_id": "request-2",
                "target_id": "rss-target",
                "payload_sha256": "b" * 64,
            })
            manifest.write_text(json.dumps(entries), encoding="utf-8")
            artifact_values = [
                {"publication_id": entries[0]["publication_id"], "path": "feeds/topic.xml", "sha256": "d" * 64},
                {"publication_id": second_id, "path": "feeds/topic.xml", "sha256": "b" * 64},
            ]
            report = json.loads(artifacts.read_text(encoding="utf-8"))
            report["artifact_count"] = 2
            report["manifest_sha256"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
            report["artifacts"] = artifact_values
            artifacts.write_text(json.dumps(report), encoding="utf-8")
            self.assertEqual(self.call_gate(fixture), 2)
            events = [json.loads(line) for line in (run_dir / "events.jsonl").read_text().splitlines()]
            self.assertEqual(
                {event["details"]["security_gate"]["artifact_sha256"] for event in events},
                {"b" * 64},
            )

    def test_new_archive_revision_creates_new_gate_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = self.fixture(Path(temp))
            self.assertEqual(self.call_gate(fixture), 1)
            repository = fixture[3]
            report = json.loads(repository.read_text(encoding="utf-8"))
            report["branch_revisions"]["raportit-arkisto"] = "5" * 40
            repository.write_text(json.dumps(report), encoding="utf-8")
            self.assertEqual(self.call_gate(fixture), 1)
            events = [json.loads(line) for line in (fixture[-1] / "events.jsonl").read_text().splitlines()]
            self.assertEqual(len(events), 2)
            self.assertNotEqual(
                events[0]["details"]["security_gate"]["branch_revisions"],
                events[1]["details"]["security_gate"]["branch_revisions"],
            )

    def test_pages_deploy_gate_requires_matching_pre_main_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = self.fixture(Path(temp))
            archive, manifest, artifacts, repository, configuration, dependencies, run_dir = fixture
            pages_manifest = Path(temp) / "pages-manifest.json"
            pages_manifest.write_text(json.dumps([{
                "path": "publications/one/index.html",
                "sha256": "c" * 64,
                "size_bytes": "10",
            }]), encoding="utf-8")
            artifacts.write_text(json.dumps({
                "passed": True, "phase": "pre_pages_deploy", "blocking_findings": 0, "artifact_count": 1,
                "manifest_sha256": hashlib.sha256(pages_manifest.read_bytes()).hexdigest(),
                "artifacts": [{"path": "publications/one/index.html", "sha256": "c" * 64}],
            }), encoding="utf-8")
            with patch("scripts.record_security_gate.load_schema_catalog", return_value=({}, [])), \
                 patch("scripts.record_security_gate.validate_data", return_value=[]), \
                 patch("scripts.record_security_gate.validate_run_references", return_value=[]), \
                 patch("scripts.record_security_gate.validate_event_stream", return_value=[]), \
                 patch("scripts.record_security_gate.utc_now", return_value="2026-12-02T09:30:00+02:00"):
                with self.assertRaisesRegex(SecurityGateError, "pre_main_security_gate_missing"):
                    record_gate(
                        archive, manifest, artifacts, repository, configuration, dependencies,
                        phase="pre_pages_deploy", software_revision="4" * 40, instance_revision="1" * 40,
                    )

    def test_rejects_stale_main_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = self.fixture(Path(temp))
            fixture[3].write_text(json.dumps({
                "passed": True, "blocking_findings": 0,
                "branches": ["main", "raportit-inbox", "raportit-arkisto"],
                "branch_revisions": {
                    "main": "9" * 40,
                    "raportit-inbox": "2" * 40,
                    "raportit-arkisto": "3" * 40,
                },
            }), encoding="utf-8")
            with self.assertRaisesRegex(SecurityGateError, "main_revision_mismatch"):
                self.call_gate(fixture)

    def test_rejects_failed_dependency_report(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = self.fixture(Path(temp))
            fixture[5].write_text(json.dumps({"passed": False, "manifest_count": 1, "reports": [{"vulnerabilities": ["synthetic"]}]}), encoding="utf-8")
            with self.assertRaisesRegex(SecurityGateError, "report_missing_or_failed"):
                self.call_gate(fixture)


if __name__ == "__main__":
    unittest.main()
