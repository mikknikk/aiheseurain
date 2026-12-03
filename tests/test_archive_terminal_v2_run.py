from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path

from scripts.archive_terminal_v2_run import (
    TerminalArchiveError,
    finalize_archive,
    prepare_archive,
    validate_archive_record,
)


class TerminalV2ArchiveTests(unittest.TestCase):
    def git_init(self, root: Path) -> None:
        subprocess.run(["git", "init", "-b", "main", str(root)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)

    def commit(self, root: Path, message: str) -> str:
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-m", message], check=True, capture_output=True)
        return subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()

    def fixture(self, root: Path):
        main = root / "main"
        archive = root / "archive"
        main.mkdir()
        archive.mkdir()
        self.git_init(main)
        self.git_init(archive)
        (archive / "README.md").write_text("archive fixture\\n", encoding="utf-8")
        run_id = "terminal-production-run"
        task = json.loads((Path(__file__).resolve().parents[1] / "schemas/examples/task-production-v2-example.json").read_text())
        run = json.loads((Path(__file__).resolve().parents[1] / "schemas/examples/run-production-v2-example.json").read_text())
        task["run_id"] = run_id
        run["run_id"] = run_id
        task["producer_prompt"] = {
            "prompt_id": "aiheseurain-general-producer",
            "version": "2.0.6",
            "repository": "software",
            "path": "prompts/producer/aiheseurain-general-producer/v2.0.6.txt",
            "revision": "a" * 40,
            "sha256": "b" * 64,
        }
        run["task_request"]["path"] = f"data/producer/tasks/{run_id}/task.json"
        run["task_lifecycle"] = "completed"
        run["receiver_status"] = "accepted"
        task_dir = main / "data/producer/tasks" / run_id
        task_dir.mkdir(parents=True)
        task_path = task_dir / "task.json"
        task_path.write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        task_revision = self.commit(main, "add immutable V2 task snapshot")
        run["task_request"]["revision"] = task_revision
        run_dir = main / "data/producer/runs" / run_id
        run_dir.mkdir(parents=True)
        run["last_event_sequence"] = 21
        run["publications"] = [
            {**item, "status": "published", "verification_status": "passed"}
            for item in run.get("publications", [])
        ]
        run_path = run_dir / "run.json"
        run_path.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        events = []
        for sequence in range(1, 22):
            events.append({
                "event_id": str(uuid.uuid4()),
                "run_id": run_id,
                "sequence": sequence,
                "event_type": "run_started",
                "occurred_at": f"2026-12-03T20:{sequence:02d}:00+02:00",
                "actor": {"type": "system"},
                "references": {},
                "details": {},
            })
        events_path = run_dir / "events.jsonl"
        events_path.write_text(
            "".join(json.dumps(item, separators=(",", ":")) + "\n" for item in events),
            encoding="utf-8",
        )
        manifest = {
            "schema_version": "1.0.0",
            "status": "active",
            "readiness": "ready",
            "blockers": [],
            "updated_at": run["updated_at"],
            "instance_repository": "mikknikk/aiheseuranta",
            "task_class": "production",
            "run_id": run_id,
            "task_snapshot": {
                "repository": "instance",
                "branch": "main",
                "path": f"data/producer/tasks/{run_id}/task.json",
                "revision": task_revision,
                "sha256": hashlib.sha256(task_path.read_bytes()).hexdigest(),
            },
            "run": {
                "repository": "instance",
                "branch": "main",
                "path": f"data/producer/runs/{run_id}/run.json",
                "sha256": hashlib.sha256(run_path.read_bytes()).hexdigest(),
            },
            "producer_prompt": task["producer_prompt"],
        }
        manifest_path = main / "data/producer/active-task.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.commit(main, "create active V2 run state")
        self.commit(archive, "initialize archive")
        return main, archive, run_id, manifest_path

    def test_terminal_run_is_archived_verified_then_removed_from_main(self):
        with tempfile.TemporaryDirectory() as temp:
            main, archive, run_id, manifest_path = self.fixture(Path(temp))
            prepared = prepare_archive(main, archive, now="2026-12-03T21:00:00+02:00")
            self.assertEqual(prepared["status"], "prepared")
            record = archive / prepared["archive_record"]
            self.assertTrue(record.is_file())
            task_archive = archive / "tasks" / run_id / "task.json"
            run_archive = archive / "runs" / run_id / "run.json"
            events_archive = archive / "runs" / run_id / "events.jsonl"
            self.assertTrue(task_archive.is_file())
            self.assertTrue(run_archive.is_file())
            self.assertEqual(json.loads(run_archive.read_text())["receiver_status"], "archived")
            self.assertEqual(json.loads(events_archive.read_text().splitlines()[-1])["event_type"], "run_archived")
            archive_revision = self.commit(archive, "archive terminal V2 run")
            result = finalize_archive(main, archive, archive_revision, now="2026-12-03T21:01:00+02:00")
            self.assertEqual(result["status"], "finalized")
            self.assertFalse((main / "data/producer/tasks" / run_id / "task.json").exists())
            self.assertFalse((main / "data/producer/runs" / run_id / "run.json").exists())
            manifest = json.loads(manifest_path.read_text())
            self.assertEqual(manifest["status"], "none")
            receipt = main / "data/producer/archive-receipts" / f"{run_id}.json"
            self.assertEqual(json.loads(receipt.read_text())["archive_revision"], archive_revision)
            repeated = finalize_archive(main, archive, archive_revision, now="2026-12-03T21:02:00+02:00")
            self.assertEqual(repeated["status"], "already_finalized")

    def test_terminal_failure_cancellation_and_expiry_do_not_wait_for_missing_receiver(self):
        from scripts.archive_terminal_v2_run import terminal_blocker

        for lifecycle, producer_status in (
            ("failed", "failed"),
            ("cancelled", "not_started"),
            ("expired", "not_started"),
        ):
            with self.subTest(lifecycle=lifecycle):
                run = {
                    "task_lifecycle": lifecycle,
                    "producer_status": producer_status,
                    "receiver_status": "pending",
                    "approval": [],
                    "changes": [],
                    "publications": [],
                }
                self.assertIsNone(terminal_blocker(run))

    def test_pending_publication_blocks_terminal_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            main, archive, run_id, _ = self.fixture(Path(temp))
            run_path = main / "data/producer/runs" / run_id / "run.json"
            run = json.loads(run_path.read_text())
            run["publications"][0]["status"] = "pending"
            run_path.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            manifest_path = main / "data/producer/active-task.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["run"]["sha256"] = hashlib.sha256(run_path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            self.commit(main, "mark publication pending")
            result = prepare_archive(main, archive)
            self.assertEqual(result["status"], "waiting")
            self.assertEqual(result["reason"], "publication_not_terminal")
            self.assertFalse((archive / "run-archives" / run_id / "archive.json").exists())

    def test_archive_record_rejects_noncanonical_file_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            main, archive, _, _ = self.fixture(Path(temp))
            prepared = prepare_archive(main, archive, now="2026-12-03T21:00:00+02:00")
            record = json.loads((archive / prepared["archive_record"]).read_text())
            record["archive"]["task_snapshot"]["path"] = "tasks/another-run/task.json"
            with self.assertRaises(TerminalArchiveError):
                validate_archive_record(archive, record)

    def test_finalize_rejects_conflicting_existing_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            main, archive, run_id, _ = self.fixture(Path(temp))
            prepared = prepare_archive(main, archive, now="2026-12-03T21:00:00+02:00")
            self.commit(archive, "archive terminal V2 run")
            record_file = archive / prepared["archive_record"]
            record = json.loads(record_file.read_text())
            receipt = main / "data/producer/archive-receipts" / f"{run_id}.json"
            receipt.parent.mkdir(parents=True)
            receipt.write_text(json.dumps({
                "schema_version": "1.0.0", "run_id": run_id,
                "archive_revision": "f" * 40,
                "archive_record_path": prepared["archive_record"],
                "archive_record_sha256": hashlib.sha256(record_file.read_bytes()).hexdigest(),
                "source": record["source"], "archive": record["archive"],
                "archived_at": record["archived_at"],
            }), encoding="utf-8")
            archive_revision = self.commit(archive, "record archive fixture")
            with self.assertRaises(TerminalArchiveError):
                finalize_archive(main, archive, archive_revision)

    def test_archive_prepare_is_idempotent_after_archive_commit(self):
        with tempfile.TemporaryDirectory() as temp:
            main, archive, run_id, _ = self.fixture(Path(temp))
            first = prepare_archive(main, archive, now="2026-12-03T21:00:00+02:00")
            self.commit(archive, "archive terminal V2 run")
            second = prepare_archive(main, archive, now="2026-12-03T21:05:00+02:00")
            self.assertEqual(first["archive_record"], second["archive_record"])
            self.assertEqual(second["status"], "archive_already_prepared")


if __name__ == "__main__":
    unittest.main()
