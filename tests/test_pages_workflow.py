"""Static contract tests for the reusable Pages workflow."""
from __future__ import annotations

import unittest
from pathlib import Path

import yaml


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/publish-pages-instance.yml"


class PagesWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)

    def test_workflow_is_reusable_only_and_has_required_permissions(self):
        self.assertIn("workflow_call", self.workflow["on"])
        self.assertNotIn("push", self.workflow["on"])
        self.assertEqual(self.workflow["permissions"]["contents"], "write")
        self.assertEqual(self.workflow["permissions"]["pages"], "write")
        self.assertEqual(self.workflow["permissions"]["id-token"], "write")

    def test_public_write_happens_after_archive_intent_commit(self):
        steps = self.workflow["jobs"]["prepare"]["steps"]
        names = [step["name"] for step in steps]
        intent = names.index("Persist publication intents before public writes")
        public_write = names.index("Apply staged payloads to public main")
        committed = names.index("Record public commit in canonical run history")
        build = names.index("Build allowlisted Pages artifact")
        self.assertLess(intent, public_write)
        self.assertLess(public_write, committed)
        self.assertLess(committed, build)


    def test_remote_main_readback_precedes_pages_build(self):
        steps = self.workflow["jobs"]["prepare"]["steps"]
        apply_step = next(step for step in steps if step["name"] == "Apply staged payloads to public main")
        command = apply_step["run"]
        self.assertIn("verify_main_publications.py", command)
        self.assertIn("git -C public ls-remote origin refs/heads/inbox", command)
        self.assertIn("git -C public ls-remote origin refs/heads/arkisto", command)
        self.assertIn("git -C public reset --hard origin/main", command)
        names = [step["name"] for step in steps]
        self.assertLess(names.index("Apply staged payloads to public main"), names.index("Build allowlisted Pages artifact"))

    def test_a16_repository_and_artifact_gate_precedes_public_main_write(self):
        steps = self.workflow["jobs"]["prepare"]["steps"]
        names = [step["name"] for step in steps]
        audit = names.index("Run A16 repository history and configuration audit")
        dependencies = names.index("Audit every pinned Python dependency manifest")
        artifact_scan = names.index("Scan exact staged publication bytes")
        evidence = names.index("Record pre-main A16 evidence in canonical history")
        intent = names.index("Persist publication intents before public writes")
        race_check = names.index("Confirm audited public and inbox branches have not changed")
        public_write = names.index("Apply staged payloads to public main")
        self.assertLess(audit, dependencies)
        self.assertLess(dependencies, artifact_scan)
        self.assertLess(artifact_scan, evidence)
        self.assertLess(evidence, intent)
        self.assertLess(intent, race_check)
        self.assertLess(race_check, public_write)
        for index in (audit, dependencies, artifact_scan, evidence):
            self.assertEqual(steps[index]["if"], "steps.prepare.outputs.has_publications == 'true'")

    def test_final_pages_bytes_are_scanned_and_recorded_before_upload(self):
        steps = self.workflow["jobs"]["prepare"]["steps"]
        names = [step["name"] for step in steps]
        scan = names.index("Scan exact final Pages artifact before deployment")
        record = names.index("Record pre-deploy A16 evidence in canonical history")
        upload = names.index("Upload Pages artifact")
        self.assertLess(scan, record)
        self.assertLess(record, upload)
        self.assertIn("scan_publication_artifacts.py", steps[scan]["run"])
        self.assertIn("pre_pages_deploy", steps[record]["run"])

    def test_history_and_branch_race_are_part_of_a16_gate(self):
        steps = self.workflow["jobs"]["prepare"]["steps"]
        audit = next(step for step in steps if step["name"] == "Run A16 repository history and configuration audit")
        self.assertIn("scan_public_repository.py", audit["run"])
        self.assertIn("--report", audit["run"])
        race = next(step for step in steps if step["name"] == "Confirm audited public and inbox branches have not changed")
        self.assertIn("ls-remote", race["run"])
        self.assertIn("a16-inbox-head", race["run"])

    def test_deployment_and_verification_are_separate_jobs(self):
        jobs = self.workflow["jobs"]
        self.assertEqual(jobs["deploy"]["needs"], "prepare")
        self.assertEqual(jobs["verify"]["needs"], ["prepare", "deploy"])
        self.assertIn("always()", jobs["verify"]["if"])
        verify_steps = jobs["verify"]["steps"]
        verify_names = [step["name"] for step in verify_steps]
        self.assertLess(
            verify_names.index("Verify deployed content"),
            verify_names.index("Record verification result in canonical run history"),
        )

    def test_missing_legacy_archive_runs_directory_is_supported(self):
        steps = self.workflow["jobs"]["prepare"]["steps"]
        archive_adds = [step["run"] for step in steps if "git -C archive add" in step.get("run", "")]
        self.assertTrue(archive_adds)
        for command in archive_adds:
            if "git -C archive add runs/" in command:
                self.assertIn("if [[ -d archive/runs ]]; then", command)
        intent = next(step for step in steps if step["name"] == "Persist publication intents before public writes")
        self.assertIn("git -C archive add publication-intents/", intent["run"])
        self.assertIn("if [[ -d archive/runs ]]; then", intent["run"])

    def test_verify_job_supports_missing_legacy_archive_runs_directory(self):
        steps = self.workflow["jobs"]["verify"]["steps"]
        record = next(step for step in steps if step["name"] == "Record verification result in canonical run history")
        self.assertIn("if [[ -d archive/runs ]]; then", record["run"])


if __name__ == "__main__":
    unittest.main()
