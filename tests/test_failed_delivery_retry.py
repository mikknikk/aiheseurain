import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("GITHUB_WORKSPACE", tempfile.gettempdir())
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from process_inbox_delivery import get_publication_metadata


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
