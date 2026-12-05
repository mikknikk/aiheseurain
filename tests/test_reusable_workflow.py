"""Tarkista ohjelmistorepon uudelleenkäytettävän instanssityönkulun rajapinta."""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = ROOT / ".github/workflows/instance-start.yml"
QUEUE_WORKFLOW_PATH = ROOT / ".github/workflows/queue-instance.yml"
CAS_HELPER_PATH = ROOT / "scripts/git_cas_push.py"
V2_RECEIVER_WORKFLOW_PATH = ROOT / ".github/workflows/receive-v2-instance.yml"
V2_PUBLISH_WORKFLOW_PATH = ROOT / ".github/workflows/publish-pages-instance.yml"
V2_ORCHESTRATOR_WORKFLOW_PATH = ROOT / ".github/workflows/orchestrate-v2-instance.yml"
V2_APPROVAL_WORKFLOW_PATH = ROOT / ".github/workflows/approve-v2-warning-instance.yml"
V2_TERMINAL_ARCHIVE_WORKFLOW_PATH = ROOT / ".github/workflows/archive-terminal-v2-instance.yml"


class ReusableWorkflowTests(unittest.TestCase):
    """Varmista kutsurajapinnan, oikeuksien ja revisioviittausten turvallisuus."""

    @classmethod
    def setUpClass(cls) -> None:
        # BaseLoader säilyttää avaimen "on" merkkijonona eikä tulkitse sitä
        # YAML 1.1 -säännön mukaisesti totuusarvoksi.
        cls.workflow = yaml.load(
            WORKFLOW_PATH.read_text(encoding="utf-8"),
            Loader=yaml.BaseLoader,
        )

    def test_only_workflow_call_is_exposed(self) -> None:
        self.assertEqual(list(self.workflow["on"]), ["workflow_call"])

    def test_permissions_are_read_only(self) -> None:
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})
        self.assertEqual(
            self.workflow["jobs"]["validate"]["permissions"],
            {"contents": "read"},
        )

    def test_instance_is_checked_out_at_callers_commit(self) -> None:
        steps = self.workflow["jobs"]["validate"]["steps"]
        checkout = next(step for step in steps if step.get("name") == "Hae kutsuva instanssirevisio")
        self.assertEqual(checkout["with"]["ref"], "${{ github.sha }}")
        self.assertEqual(checkout["with"]["repository"], "${{ github.repository }}")

    def test_shared_software_uses_main_and_records_the_actual_commit(self) -> None:
        steps = self.workflow["jobs"]["validate"]["steps"]
        checkout = next(step for step in steps if step.get("name") == "Hae yhteinen ohjelmisto main-haarasta")
        self.assertEqual(checkout["with"]["ref"], "main")
        capture = next(step for step in steps if step.get("name") == "Resolve actual software revision")
        self.assertIn("git -C software rev-parse HEAD", capture["run"])

    def test_validation_checks_repository_and_visibility(self) -> None:
        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("--expected-repository", content)
        self.assertIn("--check-github", content)
        self.assertIn("GITHUB_TOKEN", content)

    def test_canonical_task_is_validated_before_functional_checks(self) -> None:
        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("data/producer/tehtava.json", content)
        self.assertIn("schemas/task/task-request-v2.schema.json", content)
        self.assertNotIn("data/tehtava.json", content)
        self.assertNotIn("task-request.schema.json", content)
        self.assertIn("V2-only instance configuration", content)

    def test_instance_start_uses_current_node24_compatible_actions(self) -> None:
        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6", content)
        self.assertIn("actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1 # v6", content)
        self.assertNotIn("actions/checkout@v4", content)
        self.assertNotIn("actions/setup-python@v5", content)

    def test_queue_workflow_requires_only_trigger_input(self) -> None:
        queue = yaml.load(QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        inputs = queue["on"]["workflow_call"]["inputs"]
        self.assertEqual(inputs["trigger_type"]["required"], "true")
        self.assertEqual(queue["jobs"]["validate"]["uses"], "./.github/workflows/instance-start.yml")


    def test_queue_uses_one_v2_task_path_for_every_task_class(self) -> None:
        content = QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("data/producer/tehtava.json", content)
        self.assertIn("data/producer/runs", content)
        self.assertIn("data/maintenance-requests", content)
        self.assertIn("data/production-requests", content)
        self.assertNotIn("data/tehtava.json", content)
        self.assertNotIn("task-request.schema.json", content)
        self.assertIn("--archive-root ../archive", content)
        self.assertIn("finalize_v2_queue.py", content)
        self.assertIn("task_class", content)

    def test_queue_workflow_serializes_and_uses_git_compare_and_swap(self) -> None:
        queue = yaml.load(QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        job = queue["jobs"]["queue"]
        self.assertEqual(job["needs"], "validate")
        self.assertEqual(job["permissions"], {"contents": "write"})
        content = QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("git fetch origin main", content)
        self.assertIn("git reset --hard", content)
        self.assertIn("git_cas_push.py", content)
        helper = CAS_HELPER_PATH.read_text(encoding="utf-8")
        self.assertIn("--force-with-lease", helper)
        self.assertIn('"merge-base", "--is-ancestor"', helper)
        self.assertIn("max_conflict_retries", content)
        self.assertIn("data/queue-checks.jsonl", content)
        self.assertIn("record_queue_check_failure.py", content)

    def test_queue_workflow_stages_and_finalizes_v2_tasks_in_main(self) -> None:
        queue = yaml.load(QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        steps = queue["jobs"]["queue"]["steps"]
        archive_checkout = next(step for step in steps if step.get("name") == "Hae V2-arkistohaara kirjoitusoikeudella")
        self.assertEqual(archive_checkout["with"]["ref"], "arkisto")
        self.assertEqual(archive_checkout["with"]["path"], "archive")
        content = QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("--archive-root ../archive", content)
        self.assertIn("--main-root .", content)
        self.assertIn("finalize_v2_queue.py", content)
        self.assertIn("automation: stage V2 task snapshot in main", content)
        self.assertIn("automation: finalize V2 task activation in main", content)
        self.assertIn("--branch main", content)
        self.assertNotIn("automation: archive queued production task snapshot", content)

    def test_queue_validation_receives_authenticated_repository_context(self) -> None:
        queue = yaml.load(QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        steps = queue["jobs"]["queue"]["steps"]
        step = next(item for item in steps if item.get("name") == "Muodosta seuraava tehtävä ja tee CAS-suojattu commit")
        self.assertEqual(step["env"]["GITHUB_TOKEN"], "${{ secrets.GITHUB_TOKEN }}")
        self.assertEqual(step["env"]["EXPECTED_REPOSITORY"], "${{ github.repository }}")
        self.assertIn('GITHUB_TOKEN="$GITHUB_TOKEN" python ../software/scripts/validate_instance.py', step["run"])
        self.assertIn('--expected-repository "$EXPECTED_REPOSITORY"', step["run"])

    def test_every_cas_retry_revalidates_through_shared_startup_workflow(self) -> None:
        queue = yaml.load(QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        start = yaml.load(WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        queue_job = queue["jobs"]["validate"]
        self.assertEqual(queue_job["uses"], "./.github/workflows/instance-start.yml")
        self.assertEqual(queue_job["needs"], None)
        start_steps = start["jobs"]["validate"]["steps"]
        snapshot_step = next(
            step for step in start_steps
            if step.get("name") == "Validoi aktiivinen tehtävä snapshotissaan tai nykyinen instanssi"
        )
        self.assertIn("prepare_task_snapshot.py", snapshot_step["run"])
        self.assertIn("validate_instance_functional.py", snapshot_step["run"])
        queue_content = QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("validation_output=$(validate_current_snapshot", queue_content)
        self.assertIn("validate: instance-start.yml", queue_content)
        self.assertNotIn('git archive "$v2_task_instance_revision"', queue_content)

    def test_active_task_uses_its_immutable_instance_snapshot(self) -> None:
        start = WORKFLOW_PATH.read_text(encoding="utf-8")
        queue = QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("prepare_task_snapshot.py", start)
        self.assertIn("prepare_task_snapshot.py", queue)
        for content in (start, queue):
            self.assertNotIn("git archive", content)
            self.assertNotIn("git merge-base --is-ancestor", content)
            self.assertNotIn("git diff --name-only", content)
        self.assertIn("if [ ! -f ../instance/data/producer/tehtava.json ]; then", start)
        self.assertIn("if [ ! -f data/producer/tehtava.json ]; then", queue)

    def test_revision_metadata_is_delegated_to_shared_helper(self) -> None:
        helper = (ROOT / "scripts/prepare_task_snapshot.py").read_text(encoding="utf-8")
        self.assertIn('"software": software_revision', helper)
        self.assertIn('"instance": instance_revision', helper)
        self.assertIn("revisions_output.write_text", helper)
        for workflow in (WORKFLOW_PATH, QUEUE_WORKFLOW_PATH):
            self.assertIn("prepare_task_snapshot.py", workflow.read_text(encoding="utf-8"))

    def test_validation_race_is_recorded_through_the_failure_path(self) -> None:
        content = QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("validation_status=$?", content)
        self.assertIn("Uusimman instanssirevision validointi epäonnistui:", content)
        self.assertIn("record_queue_check_failure.py", content)
        self.assertIn("git_cas_push.py", content)

    def test_empty_queue_does_not_require_runs_directory(self) -> None:
        content = QUEUE_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("git add -A -- data", content)
        self.assertNotIn("if [ -d runs ]; then", content)
        self.assertNotIn("git add -A -- runs", content)

    def test_v2_receiver_is_workflow_call_only_and_uses_main_software(self) -> None:
        workflow = yaml.load(V2_RECEIVER_WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        self.assertEqual(list(workflow["on"]), ["workflow_call"])
        self.assertEqual(workflow["permissions"], {"contents": "write"})
        steps = workflow["jobs"]["receive"]["steps"]
        names = [step.get("name") for step in steps]
        archive_index = names.index("Julkaise arkistopäivitys CAS-suojatusti")
        self.assertNotIn("Poista inboxista vain arkistoidut ja varmennetut toimitukset", names)
        self.assertNotIn("--cleanup-manifest", V2_RECEIVER_WORKFLOW_PATH.read_text(encoding="utf-8"))
        publish_workflow = yaml.load(
            V2_PUBLISH_WORKFLOW_PATH.read_text(encoding="utf-8"),
            Loader=yaml.BaseLoader,
        )
        publish_names = [step.get("name") for step in publish_workflow["jobs"]["prepare"]["steps"]]
        main_commit_index = publish_names.index("Record public commit in canonical run history")
        cleanup_index = publish_names.index("Remove inbox deliveries only after exact main commit verification")
        build_index = publish_names.index("Build allowlisted Pages artifact")
        self.assertLess(main_commit_index, cleanup_index)
        self.assertLess(cleanup_index, build_index)
        self.assertIn("cleanup_published_inbox.py", publish_workflow["jobs"]["prepare"]["steps"][cleanup_index]["run"])
        verify_steps = publish_workflow["jobs"]["verify"]["steps"]
        record_verify = next(step for step in verify_steps if step.get("name") == "Record verification result in canonical run history")
        self.assertIn("--main-root main", record_verify["run"])
        self.assertIn("--branch main", record_verify["run"])
        content = V2_RECEIVER_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("ref: inbox", content)
        self.assertIn("ref: arkisto", content)
        self.assertIn("ref: main", content)
        self.assertIn("process_v2_inbox.py", content)
        self.assertIn("git_cas_push.py", content)
        self.assertNotIn("schedule:", content)
        self.assertNotIn("push:", content)

    def test_v2_receiver_skips_missing_operational_directory(self) -> None:
        content = V2_RECEIVER_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn('if [ -d main/data/producer ] || [ -n "$(git -C main ls-files -- data/producer)" ]; then', content)
        self.assertIn("git -C main add -A -- data/producer", content)
        self.assertIn("data/producer ei ole olemassa", content)

    def test_v2_orchestrator_runs_queue_receiver_and_publication_in_order(self) -> None:
        workflow = yaml.load(
            V2_ORCHESTRATOR_WORKFLOW_PATH.read_text(encoding="utf-8"),
            Loader=yaml.BaseLoader,
        )
        self.assertEqual(list(workflow["on"]), ["workflow_call"])
        jobs = workflow["jobs"]
        self.assertEqual(jobs["queue"]["uses"], "./.github/workflows/queue-instance.yml")
        self.assertEqual(jobs["receive"]["needs"], "queue")
        self.assertEqual(jobs["receive"]["uses"], "./.github/workflows/receive-v2-instance.yml")
        self.assertEqual(jobs["publish"]["needs"], "receive")
        self.assertEqual(jobs["publish"]["uses"], "./.github/workflows/publish-pages-instance.yml")
        self.assertEqual(jobs["archive_terminal"]["needs"], "publish")
        self.assertEqual(jobs["archive_terminal"]["uses"], "./.github/workflows/archive-terminal-v2-instance.yml")
        for job in jobs.values():
            self.assertNotIn("software_revision", job.get("with", {}))
        self.assertEqual(workflow["concurrency"]["cancel-in-progress"], "false")
        self.assertEqual(jobs["queue"]["with"]["trigger_type"], "scheduled")
        self.assertEqual(jobs["publish"]["permissions"]["pages"], "write")
        self.assertEqual(jobs["publish"]["permissions"]["id-token"], "write")

    def test_v2_warning_approval_is_manual_and_uses_archive_cas(self) -> None:
        workflow = yaml.load(V2_APPROVAL_WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        self.assertEqual(list(workflow["on"]), ["workflow_call"])
        self.assertEqual(workflow["permissions"], {"contents": "write"})
        inputs = workflow["on"]["workflow_call"]["inputs"]
        for name in ("run_id", "delivery_id", "decision"):
            self.assertEqual(inputs[name]["required"], "true")
        steps = workflow["jobs"]["decide"]["steps"]
        names = [step.get("name") for step in steps]
        self.assertLess(names.index("Kirjaa ihmispäätös"), names.index("Julkaise hyväksyntätilan muutos CAS-suojatusti"))
        content = V2_APPROVAL_WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("ref: arkisto", content)
        self.assertIn("approve_v2_warning.py", content)
        self.assertIn("--expected-head \"$MAIN_HEAD\"", content)
        self.assertIn("--main-root main", content)
        self.assertNotIn("schedule:", content)
        self.assertNotIn("push:", content)

    def test_terminal_archive_workflow_archives_before_main_cleanup(self) -> None:
        workflow = yaml.load(V2_TERMINAL_ARCHIVE_WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        self.assertEqual(list(workflow["on"]), ["workflow_call"])
        steps = workflow["jobs"]["archive"]["steps"]
        names = [step.get("name") for step in steps]
        prepare = names.index("Prepare archive copy without deleting main state")
        archive_commit = names.index("Commit and publish terminal archive copy")
        finalize = names.index("Verify archived bytes and remove operational main copy")
        self.assertLess(prepare, archive_commit)
        self.assertLess(archive_commit, finalize)
        self.assertIn("archive_terminal_v2_run.py", steps[prepare]["run"])
        self.assertIn("--phase finalize", steps[finalize]["run"])
        self.assertIn("--branch main", steps[finalize]["run"])


if __name__ == "__main__":
    unittest.main()
