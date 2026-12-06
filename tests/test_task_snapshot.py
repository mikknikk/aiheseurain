"""Tests for preparing immutable task-validation snapshots."""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.prepare_task_snapshot import prepare_snapshot


class PrepareTaskSnapshotTests(unittest.TestCase):
    def make_repository(self, root: Path) -> str:
        subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
        (root / "config").mkdir()
        (root / "config/base.json").write_text('{"value":"original"}\n', encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "."], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-m", "initial"], check=True, capture_output=True)
        return subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()

    def test_without_active_task_uses_current_instance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "instance"
            root.mkdir()
            revision = self.make_repository(root)
            output = Path(directory) / "revisions.json"
            snapshot = Path(directory) / "snapshot"

            result = prepare_snapshot(root, "software-sha", output, snapshot)

            self.assertEqual(result, root.resolve())
            self.assertFalse(snapshot.exists())
            self.assertEqual(
                json.loads(output.read_text(encoding="utf-8")),
                {"software": "software-sha", "instance": revision},
            )

    def test_active_task_uses_queue_staging_record_before_run_finalization(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "instance"
            root.mkdir()
            revision = self.make_repository(root)
            task = {
                "schema_version": "2.0.0",
                "instance_revision": revision,
                "run_id": "run-staging",
            }
            task_path = root / "data/producer/tehtava.json"
            task_path.parent.mkdir(parents=True)
            task_bytes = (json.dumps(task, separators=(",", ":")) + "\\n").encode()
            task_path.write_bytes(task_bytes)

            staging_path = root / "data/producer/.queue-staging/run-staging.json"
            staging_path.parent.mkdir(parents=True)
            staging = {
                "schema_version": "1.0.0",
                "run": {
                    "run_id": "run-staging",
                    "task_request": {
                        "repository": "instance",
                        "path": "data/producer/tehtava.json",
                        "revision": "0" * 40,
                    },
                },
                "events": [{"run_id": "run-staging", "sequence": 1}],
                "task_sha256": hashlib.sha256(task_bytes).hexdigest(),
            }
            staging_path.write_text(json.dumps(staging), encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(root), "add", "."],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "-C", str(root), "commit", "-m", "stage task activation"],
                check=True,
                capture_output=True,
            )
            staging_revision = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

            output = Path(directory) / "revisions.json"
            snapshot = Path(directory) / "snapshot"
            result = prepare_snapshot(root, "software-sha", output, snapshot)

            self.assertEqual(result, snapshot.resolve())
            staged_run = json.loads(
                (snapshot / "data/producer/runs/run-staging/run.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                staged_run["task_request"]["revision"],
                staging_revision,
            )
            self.assertEqual(
                (snapshot / "data/producer/runs/run-staging/events.jsonl").read_text(
                    encoding="utf-8"
                ),
                '{"run_id":"run-staging","sequence":1}\\n',
            )

    def test_active_task_uses_pinned_files_and_current_task_run(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "instance"
            root.mkdir()
            revision = self.make_repository(root)
            task = {
                "instance_revision": revision,
                "run_id": "run-123",
            }
            task_path = root / "data/producer/tehtava.json"
            task_path.parent.mkdir(parents=True)
            task_path.write_text(json.dumps(task), encoding="utf-8")
            run_path = root / "data/producer/runs/run-123"
            run_path.mkdir(parents=True)
            (run_path / "run.json").write_text('{"status":"active"}\n', encoding="utf-8")

            # A later uncommitted config change must not enter the task snapshot.
            (root / "config/base.json").write_text('{"value":"later"}\n', encoding="utf-8")
            output = Path(directory) / "revisions.json"
            snapshot = Path(directory) / "snapshot"

            result = prepare_snapshot(root, "software-sha", output, snapshot)

            self.assertEqual(result, snapshot.resolve())
            self.assertEqual(
                (snapshot / "config/base.json").read_text(encoding="utf-8"),
                '{"value":"original"}\n',
            )
            self.assertEqual(
                json.loads((snapshot / "data/producer/tehtava.json").read_text(encoding="utf-8")),
                task,
            )
            self.assertTrue((snapshot / "data/producer/runs/run-123/run.json").is_file())
            self.assertEqual(
                json.loads(output.read_text(encoding="utf-8")),
                {"software": "software-sha", "instance": revision},
            )


if __name__ == "__main__":
    unittest.main()
