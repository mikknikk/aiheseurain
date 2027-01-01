import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("GITHUB_WORKSPACE", tempfile.gettempdir())
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import process_inbox_delivery
from process_inbox_delivery import archive_failed_delivery, get_publication_metadata


class FailedDeliveryRetryTest(unittest.TestCase):
    def test_failed_archive_without_publication_metadata_can_be_retried(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            inbox = root / "inbox" / "task-123"
            archive = root / "archive" / "2027" / "01" / "task-123"
            inbox.mkdir(parents=True)
            archive.mkdir(parents=True)

            snapshot = {
                "task_id": "task-123",
                "topic_id": "example",
                "task_type_id": "news-report",
                "monitor_id": "example_news-report",
                "profiles": [],
                "period_start": None,
            }
            (archive / ".task.json").write_text(
                json.dumps(snapshot), encoding="utf-8"
            )
            (archive / "task-failed").write_text("Timed out\n", encoding="utf-8")
            (archive / ".failure.json").write_text(
                json.dumps({"failure_reason": "Timed out"}), encoding="utf-8"
            )

            (inbox / ".task.json").write_text(
                json.dumps(snapshot), encoding="utf-8"
            )
            (inbox / "metadata.json").write_text(
                json.dumps({"topic_id": "example"}), encoding="utf-8"
            )
            (inbox / "item.xml").write_text("<title>Retry</title>", encoding="utf-8")

            first = get_publication_metadata(
                inbox, archive, "task-123", "example", "news-report",
                monitor_id="example_news-report"
            )
            second = get_publication_metadata(
                inbox, archive, "task-123", "example", "news-report",
                monitor_id="example_news-report"
            )

            self.assertEqual(first["task_id"], "task-123")
            self.assertEqual(first["guid"], second["guid"])
            self.assertTrue((archive / "task-failed").is_file())
            self.assertTrue((archive / ".failure.json").is_file())
            self.assertTrue((archive / ".publication.json").is_file())
            self.assertTrue((archive / "item.xml").is_file())

    def test_failed_deliveries_get_separate_timestamped_archive_folders(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive_root = root / "archive"
            output_file = root / "github-output"
            process_inbox_delivery.ARCHIVE = archive_root
            os.environ["GITHUB_OUTPUT"] = str(output_file)

            created = []
            for index in range(2):
                inbox = root / f"inbox-{index}" / "task-123"
                inbox.mkdir(parents=True)
                snapshot = {
                    "task_id": "task-123",
                    "topic_id": "example",
                    "task_type_id": "news-report",
                    "monitor_id": "example_news-report",
                    "profiles": [],
                    "period_start": None,
                }
                (inbox / ".task.json").write_text(json.dumps(snapshot), encoding="utf-8")
                (inbox / "metadata.json").write_text(json.dumps({"topic_id": "example", "task_type_id": "news-report"}), encoding="utf-8")
                (inbox / "task-failed").write_text("Timed out\\n", encoding="utf-8")
                archive_failed_delivery(inbox, "task-123", "task-123", failure_reason="Timed out")
                matches = set(archive_root.rglob("task-123_failed_*"))
                created.extend(matches - set(created))

            self.assertEqual(len(set(created)), 2)
            for archived in created:
                self.assertRegex(archived.name, r"^task-123_failed_\\d{8}T\\d{6}\\+\\d{4}$")
                self.assertTrue((archived / ".task.json").is_file())
                self.assertTrue((archived / ".failure.json").is_file())
                self.assertTrue((archived / "task-failed").is_file())
                archived_task = json.loads((archived / ".task.json").read_text(encoding="utf-8"))
                self.assertEqual(archived_task["task_id"], "task-123")

    def test_unmarked_archive_without_publication_metadata_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            inbox = root / "inbox" / "task-456"
            archive = root / "archive" / "2027" / "01" / "task-456"
            inbox.mkdir(parents=True)
            archive.mkdir(parents=True)

            with self.assertRaises(RuntimeError):
                get_publication_metadata(
                    inbox, archive, "task-456", "example", "news-report",
                    monitor_id="example_news-report"
                )


if __name__ == "__main__":
    unittest.main()
