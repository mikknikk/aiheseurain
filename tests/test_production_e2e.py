"""True end-to-end simulation: manual request -> task -> delivery -> Pages publication."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from scripts.archive_terminal_v2_run import finalize_archive, prepare_archive
from scripts.build_pages import build_pages
from scripts.finalize_v2_queue import finalize_main
from scripts.instance_scheduler import process_instance
from scripts.prepare_v2_publications import apply_payloads, prepare_all
from scripts.process_v2_inbox import cleanup_from_manifest, process_inbox
from scripts.record_pages_result import record_result
from scripts.validate_instance_configs import validate_instance_configs
from scripts.verify_main_publications import verify_main_publications


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/production-e2e"
DELIVERY_ID = "88888888-8888-4888-8888-888888888888"
PUBLIC_BASE_URL = "https://test.github.io/instance/"


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def init_git(root: Path, message: str) -> str:
    root.mkdir(parents=True, exist_ok=True)
    if not any(path.name != ".git" for path in root.iterdir()):
        (root / ".gitkeep").write_text("", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "config", "user.name", "Aiheseurain E2E tests")
    git(root, "config", "user.email", "aiheseurain-e2e@example.invalid")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD")


def commit_all(root: Path, message: str) -> str:
    git(root, "add", "-A")
    if git(root, "status", "--porcelain"):
        git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class ProductionEndToEndTests(unittest.TestCase):
    """Run the same scheduler, receiver, publisher and archive code as production."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="aiheseurain-e2e-")
        self.base = Path(self.temp.name)
        self.main = self.base / "main"
        self.inbox = self.base / "inbox"
        self.archive = self.base / "arkisto"
        self.payloads = self.base / "payloads"
        self.pages = self.base / "pages"
        self.manifest = self.base / "publication-manifest.json"
        self.stages: list[dict[str, str]] = []
        self.started_at = datetime.now().astimezone().replace(microsecond=0) - timedelta(minutes=2)
        self.completed_at = self.started_at + timedelta(minutes=1)
        shutil.copytree(FIXTURE / "instance", self.main)
        self.software_revision = git(ROOT, "rev-parse", "HEAD")

    def tearDown(self):
        self.temp.cleanup()

    def stage(self, name: str, action):
        try:
            result = action()
        except Exception as error:
            self.stages.append({"stage": name, "status": "failed", "error": str(error)})
            raise AssertionError(
                f"E2E-vaihe epäonnistui: {name}\n"
                + json.dumps(self.stages, ensure_ascii=False, indent=2)
            ) from error
        self.stages.append({"stage": name, "status": "passed"})
        print("E2E_STAGE=" + json.dumps(self.stages[-1], ensure_ascii=False), flush=True)
        return result

    def test_manual_production_request_is_published_to_pages_artifact(self):
        # 1. Validate the self-contained topic, task type, profile and production task.
        self.stage(
            "fixture-configuration",
            lambda: self.assertEqual(validate_instance_configs(self.main), []),
        )

        # 2. Persist the initial instance revision and create the task from the request.
        instance_revision = self.stage(
            "instance-revision",
            lambda: init_git(self.main, "test fixture: initial instance configuration"),
        )
        self.stage(
            "manual-production-request",
            lambda: self.assertTrue(
                (self.main / "data/production-requests/77777777-7777-4777-8777-777777777779.json").is_file()
            ),
        )

        def create_task():
            result = process_instance(
                self.main,
                now=self.started_at.isoformat(),
                software_revision=self.software_revision,
                instance_revision=instance_revision,
                trigger_type="manual",
            )
            self.assertEqual(result["status"], "task_created", result)
            self.assertEqual(result["task_class"], "production")
            task = read_json(self.main / "data/producer/tehtava.json")
            self.assertEqual(task["production_task_id"], "test-report")
            self.assertEqual(task["topic_id"], "test-topic")
            self.assertEqual(task["task_type"], "test-research")
            self.assertEqual([item["id"] for item in task["profiles"]], ["test-profile"])
            self.assertEqual(task["trigger"]["request_id"], "77777777-7777-4777-8777-777777777779")
            self.assertNotIn("producer_prompt", task)
            return result["run_id"]

        run_id = self.stage("task-creation-and-queue-selection", create_task)

        # 3. Commit the immutable task file, bind the run to that exact revision,
        #    then commit the run and its initial event stream.
        def finalize_task():
            task_revision = commit_all(self.main, "test: create active task snapshot")
            finalized = finalize_main(self.main, task_revision, "test/instance")
            self.assertEqual(finalized, [run_id])
            run = read_json(self.main / "data/producer/runs" / run_id / "run.json")
            self.assertEqual(run["task_request"]["path"], "data/producer/tehtava.json")
            self.assertEqual(run["task_request"]["revision"], task_revision)
            self.assertEqual(run["task_lifecycle"], "pending")
            commit_all(self.main, "test: finalize task run record")
            return task_revision

        task_revision = self.stage("task-snapshot-and-run-finalization", finalize_task)

        # 4. Create a synthetic producer delivery from the checked-in report and evidence.
        def create_delivery():
            delivery_dir = self.inbox / "deliveries" / DELIVERY_ID
            artifacts_dir = delivery_dir / "artifacts"
            artifacts_dir.mkdir(parents=True)
            report = (FIXTURE / "delivery/report.html").read_bytes()
            evidence = (FIXTURE / "delivery/evidence.json").read_bytes()
            (artifacts_dir / "report.html").write_bytes(report)
            (artifacts_dir / "evidence.json").write_bytes(evidence)
            delivery = read_json(FIXTURE / "delivery/delivery-template.json")
            task = read_json(self.main / "data/producer/tehtava.json")
            delivery.update({
                "run_id": run_id,
                "delivery_id": DELIVERY_ID,
                "software_revision": task["software_revision"],
                "instance_revision": task["instance_revision"],
            })
            delivery["result"]["started_at"] = self.started_at.isoformat()
            delivery["result"]["completed_at"] = self.completed_at.isoformat()
            for artifact, filename, data in (
                (delivery["artifacts"][0], "report.html", report),
                (delivery["artifacts"][1], "evidence.json", evidence),
            ):
                artifact["path"] = f"deliveries/{DELIVERY_ID}/artifacts/{filename}"
                artifact["sha256"] = hashlib.sha256(data).hexdigest()
                artifact["size_bytes"] = len(data)
                artifact["created_at"] = self.completed_at.isoformat()
            (delivery_dir / "delivery.json").write_text(
                json.dumps(delivery, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            return delivery

        delivery = self.stage("synthetic-report-and-delivery-package", create_delivery)
        inbox_revision = self.stage(
            "inbox-delivery-commit",
            lambda: init_git(self.inbox, "test: submit synthetic producer delivery"),
        )
        self.stage("archive-repository-init", lambda: init_git(self.archive, "test: initialize archive"))

        # 5. Run the actual inbox receiver. It loads the immutable task with git show,
        #    validates the package and artifacts, and archives the delivery.
        def receive():
            # Keep receiver time aligned with this test's fixed task timestamps.
            # Otherwise a later calendar date can expire the fixture before it is received.
            with (
                patch("scripts.process_v2_inbox.utc_now", return_value=self.completed_at.isoformat()),
                patch("scripts.v2_receiver.utc_now", return_value=self.completed_at.isoformat()),
            ):
                result = process_inbox(
                    self.inbox, self.archive, inbox_revision, main_root=self.main
                )
            run = read_json(self.main / "data/producer/runs" / run_id / "run.json")
            self.assertEqual(result["outcomes"], [{
                "delivery_id": DELIVERY_ID, "run_id": run_id, "status": "accepted"
            }], {"result": result, "validation": run.get("validation")})
            self.assertEqual(run["receiver_status"], "accepted")
            self.assertEqual(run["task_lifecycle"], "completed")
            self.assertEqual(run["accepted_delivery_id"], DELIVERY_ID)
            self.assertEqual(run["validation"]["status"], "passed")
            commit_all(self.main, "test: record accepted delivery")
            commit_all(self.archive, "test: archive accepted delivery")
            cleanup_manifest = self.base / "inbox-cleanup.json"
            cleanup_manifest.write_text(
                json.dumps({"paths": result["paths"]}, indent=2) + "\n",
                encoding="utf-8",
            )
            cleanup_from_manifest(self.inbox, cleanup_manifest)
            self.assertFalse((self.inbox / "deliveries" / DELIVERY_ID).exists())
            self.assertTrue((self.archive / "deliveries" / run_id / DELIVERY_ID / "delivery.json").is_file())
            return result

        self.stage("receiver-validation-acceptance-and-archive", receive)

        # 6. Run the real HTML publication adapter and persist the publication intent.
        def prepare_publication():
            entries = prepare_all(
                self.archive, self.main, self.payloads, self.manifest, main_root=self.main
            )
            self.assertEqual(len(entries), 1, entries)
            self.assertEqual(entries[0]["target_id"], "test-report-html")
            self.assertEqual(entries[0]["format"], "html")
            self.assertEqual(entries[0]["path"], "publications/test-topic/test-research/aiheseuraimen-testiraportti/index.html")
            self.assertTrue((self.archive / "publication-intents" / "aiheseuraimen-testiraportti.json").is_file())
            commit_all(self.main, "test: persist publication preparation state")
            commit_all(self.archive, "test: persist publication intent")
            return entries

        publication_entries = self.stage("html-publication-preparation", prepare_publication)

        # 7. Apply the exact staged bytes to main and verify the committed bytes by SHA-256.
        def publish_main():
            written = apply_payloads(self.manifest, self.payloads, self.main)
            self.assertEqual(written, [publication_entries[0]["path"]])
            revision = commit_all(self.main, "test: publish synthetic HTML report")
            verified = verify_main_publications(self.main, self.manifest, revision)
            self.assertEqual(verified, [publication_entries[0]["path"]])
            return revision

        public_revision = self.stage("public-main-commit-and-digest-verification", publish_main)

        # 8. Record the public commit, build the Pages artifact, then record successful
        #    verification of the built output. No external deployment is performed.
        def build_and_verify_pages():
            committed = record_result(
                self.archive, self.manifest, result="committed",
                public_base_url=PUBLIC_BASE_URL, main_revision=public_revision,
                main_root=self.main,
            )
            self.assertEqual(committed, 1)
            commit_all(self.main, "test: record public publication commit")
            pages_manifest_path = self.base / "pages-manifest.json"
            pages_manifest = build_pages(
                self.main, self.archive, self.pages,
                pages_manifest_path, main_root=self.main,
            )
            report_path = publication_entries[0]["path"]
            published_report = self.pages / report_path
            self.assertTrue(published_report.is_file())
            self.assertIn(b"Aiheseuraimen testiraportti", published_report.read_bytes())
            self.assertTrue((self.pages / "index.html").is_file())
            self.assertTrue(pages_manifest)
            passed = record_result(
                self.archive, self.manifest, result="passed",
                public_base_url=PUBLIC_BASE_URL, main_revision=public_revision,
                main_root=self.main,
            )
            self.assertEqual(passed, 1)
            commit_all(self.main, "test: record Pages content verification")
            run = read_json(self.main / "data/producer/runs" / run_id / "run.json")
            self.assertEqual(run["publications"][0]["status"], "published")
            self.assertEqual(run["publications"][0]["verification_status"], "passed")
            return pages_manifest

        pages_manifest = self.stage("pages-build-and-publication-verification", build_and_verify_pages)

        # 9. Archive the terminal task/run and remove the active task only after
        #    the verified archive copy has been committed.
        def archive_terminal():
            event_path = self.main / "data/producer/runs" / run_id / "events.jsonl"
            events = [json.loads(line) for line in event_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            last_event_at = max(datetime.fromisoformat(item["occurred_at"]) for item in events)
            archived_at = (last_event_at + timedelta(seconds=1)).isoformat()
            finalized_at = (last_event_at + timedelta(seconds=2)).isoformat()
            prepared = prepare_archive(self.main, self.archive, now=archived_at)
            self.assertEqual(prepared["status"], "prepared", prepared)
            archive_revision = commit_all(self.archive, "test: archive completed production run")
            finalized = finalize_archive(
                self.main, self.archive, archive_revision, now=finalized_at,
            )
            self.assertEqual(finalized["status"], "finalized", finalized)
            self.assertFalse((self.main / "data/producer/tehtava.json").exists())
            self.assertTrue((self.archive / "tasks" / run_id / "task.json").is_file())
            self.assertTrue((self.archive / "runs" / run_id / "run.json").is_file())
            self.assertTrue((self.main / "data/producer/archive-receipts" / f"{run_id}.json").is_file())
            commit_all(self.main, "test: remove terminal active task after archive receipt")
            return archive_revision

        self.stage("terminal-run-archive-and-active-task-release", archive_terminal)

        self.assertEqual(
            [item["status"] for item in self.stages],
            ["passed"] * 13,
            json.dumps(self.stages, ensure_ascii=False, indent=2),
        )
        self.assertEqual(len(pages_manifest), 2)  # Published report plus Pages index.
        self.assertEqual(len(self.stages), 13)
        print("E2E_STAGE_REPORT=" + json.dumps(self.stages, ensure_ascii=False))
