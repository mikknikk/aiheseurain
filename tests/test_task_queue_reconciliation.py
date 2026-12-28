import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_task_queue as queue

from update_task_queue import (
    get_completed_period_start,
    reconcile_monitor_queue,
)


def monitor(monitor_id, task_type_id="news-report", active=True):
    topic_id = monitor_id.split("_", 1)[0]
    return {
        "monitor_id": monitor_id,
        "topic_id": topic_id,
        "task_type_id": task_type_id,
        "display_name": monitor_id,
        "profiles": [],
        "active": active,
    }


class TaskQueueReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.registry = {
            "alpha_news-report": monitor("alpha_news-report"),
            "beta_event-monitor": monitor("beta_event-monitor", "event-monitor"),
            "gamma_news-report": monitor("gamma_news-report"),
        }

    def test_missing_monitors_are_added_from_completed_period_end(self):
        completed = [
            {
                "monitor_id": "alpha_news-report",
                "period_end": "2026-12-27T18:00:00+02:00",
                "published_at": "2026-12-27T18:01:00+02:00",
            },
            {
                "monitor_id": "gamma_news-report",
                "published_at": "2026-12-27T19:00:00+02:00",
            },
        ]
        queue = [{
            "monitor_id": "beta_event-monitor",
            "topic_id": "beta",
            "task_type_id": "event-monitor",
            "profiles": [],
            "period_start": "2026-12-01T00:00:00+02:00",
        }]

        result = reconcile_monitor_queue(queue, self.registry, completed)

        self.assertEqual(
            [task["monitor_id"] for task in result],
            ["beta_event-monitor", "alpha_news-report", "gamma_news-report"],
        )
        self.assertEqual(
            result[1]["period_start"],
            "2026-12-27T18:00:00+02:00",
        )
        self.assertEqual(
            result[2]["period_start"],
            "2026-12-27T19:00:00+02:00",
        )
        self.assertIsNone(result[0]["period_start"])

    def test_period_end_takes_precedence_over_published_at(self):
        completed = [{
            "monitor_id": "alpha_news-report",
            "period_end": "2026-12-27T18:00:00+02:00",
            "published_at": "2026-12-27T18:05:00+02:00",
        }]
        self.assertEqual(
            get_completed_period_start(
                "alpha_news-report", "news-report", completed, {}
            ),
            "2026-12-27T18:00:00+02:00",
        )

    def test_non_news_tasks_do_not_receive_period_start(self):
        completed = [{
            "monitor_id": "beta_event-monitor",
            "period_end": "2026-12-27T18:00:00+02:00",
            "published_at": "2026-12-27T18:05:00+02:00",
        }]
        self.assertIsNone(
            get_completed_period_start(
                "beta_event-monitor", "event-monitor", completed, {}
            )
        )

    def test_reconciliation_is_idempotent(self):
        completed = [{
            "monitor_id": "alpha_news-report",
            "period_end": "2026-12-27T18:00:00+02:00",
        }]
        first = reconcile_monitor_queue([], self.registry, completed)
        second = reconcile_monitor_queue(first, self.registry, completed)

        self.assertEqual(
            [task["monitor_id"] for task in first],
            [task["monitor_id"] for task in second],
        )
        self.assertEqual(len(second), len(self.registry))


if __name__ == "__main__":
    unittest.main()
