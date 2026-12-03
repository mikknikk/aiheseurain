"""Testaa yhteisen jonon valinta-, trigger-, määräaika- ja retry-säännöt."""
import unittest

from datetime import datetime

from scripts.task_queue import (
    add_interval,
    cron_matches,
    latest_cron_occurrence,
    latest_interval_due,
    deadline_state,
    maintenance_trigger_is_eligible,
    production_trigger_is_eligible,
    retry_decision,
    retry_from_task_policy,
    select_candidate,
)


NOW = "2026-12-01T12:00:00+02:00"


def candidate(candidate_id, task_class, due_at, **extra):
    return {
        "candidate_id": candidate_id,
        "task_class": task_class,
        "due_at": due_at,
        "eligible": True,
        **extra,
    }


class QueueSelectionTests(unittest.TestCase):
    def select(self, values, **kwargs):
        return select_candidate(
            values,
            now=NOW,
            last_task_class=kwargs.get("last", None),
            consecutive_count=kwargs.get("count", 0),
            max_consecutive_same_class=kwargs.get("maximum", 2),
        )

    def test_oldest_due_candidate_wins_within_class(self):
        result = self.select([
            candidate("newer", "tracking", "2026-12-01T11:00:00+02:00"),
            candidate("older", "tracking", "2026-12-01T09:00:00+02:00"),
        ])
        self.assertEqual(result["selected"]["candidate_id"], "older")

    def test_class_switches_after_configured_consecutive_limit(self):
        result = self.select([
            candidate("track", "tracking", "2026-12-01T08:00:00+02:00"),
            candidate("maint", "maintenance", "2026-12-01T11:00:00+02:00"),
        ], last="tracking", count=2, maximum=2)
        self.assertEqual(result["selected"]["task_class"], "maintenance")

    def test_class_limit_does_not_block_when_other_class_is_empty(self):
        result = self.select([
            candidate("track", "tracking", "2026-12-01T08:00:00+02:00"),
        ], last="tracking", count=99, maximum=2)
        self.assertEqual(result["selected"]["candidate_id"], "track")

    def test_not_due_candidate_is_ignored(self):
        result = self.select([
            candidate("later", "tracking", "2026-12-01T13:00:00+02:00"),
        ])
        self.assertIsNone(result["selected"])

    def test_expired_candidate_is_reported_not_selected(self):
        result = self.select([
            candidate("expired", "tracking", "2026-12-01T08:00:00+02:00",
                      expires_at="2026-12-01T11:59:59+02:00"),
        ])
        self.assertIsNone(result["selected"])
        self.assertEqual(result["expired"], ["expired"])

    def test_invalid_candidate_does_not_block_valid_candidate(self):
        result = self.select([
            {"candidate_id": "bad", "task_class": "unknown", "due_at": NOW},
            candidate("good", "tracking", "2026-12-01T11:00:00+02:00"),
        ])
        self.assertEqual(result["selected"]["candidate_id"], "good")
        self.assertEqual(result["rejected"][0]["candidate_id"], "bad")

    def test_equal_due_time_has_stable_identifier_tie_break(self):
        result = self.select([
            candidate("z", "tracking", "2026-12-01T11:00:00+02:00"),
            candidate("a", "tracking", "2026-12-01T11:00:00+02:00"),
        ])
        self.assertEqual(result["selected"]["candidate_id"], "a")

    def test_naive_timestamp_is_rejected_without_blocking_queue(self):
        result = self.select([
            candidate("bad", "tracking", "2026-12-01T11:00:00"),
            candidate("good", "maintenance", "2026-12-01T10:00:00+02:00"),
        ])
        self.assertEqual(result["selected"]["candidate_id"], "good")
        self.assertEqual(result["rejected"][0]["reason"], "invalid_time")


    def test_production_is_a_first_class_queue_class_and_fairness_rotates_across_three_classes(self):
        result = self.select([
            candidate("track", "tracking", "2026-12-01T08:00:00+02:00"),
            candidate("prod", "production", "2026-12-01T09:00:00+02:00"),
            candidate("maint", "maintenance", "2026-12-01T10:00:00+02:00"),
        ], last="tracking", count=2, maximum=2)
        self.assertEqual(result["selected"]["task_class"], "production")


class SchedulingRuleTests(unittest.TestCase):
    def test_interval_due_is_anchored_and_skips_missed_slots(self):
        due = latest_interval_due(
            "2026-12-01T09:00:00+02:00",
            {"value": 7, "unit": "day"},
            now="2026-12-20T10:00:00+02:00",
        )
        self.assertEqual(due, "2026-12-15T09:00:00+02:00")

    def test_cron_skips_nonexistent_local_time_during_spring_forward(self):
        due = latest_cron_occurrence(
            "30 3 * * *", now="2026-03-29T05:00:00+03:00",
            timezone_name="Europe/Helsinki", search_days=2,
        )
        self.assertEqual(due, "2026-03-28T03:30:00+02:00")

    def test_cron_chooses_later_fold_for_ambiguous_local_time(self):
        due = latest_cron_occurrence(
            "30 3 * * *", now="2026-10-25T04:00:00+02:00",
            timezone_name="Europe/Helsinki", search_days=2,
        )
        self.assertEqual(due, "2026-10-25T03:30:00+02:00")

    def test_calendar_interval_keeps_local_clock_across_dst(self):
        due = latest_interval_due(
            "2026-03-22T09:00:00+02:00",
            {"value": 7, "unit": "day"},
            now="2026-03-30T10:00:00+03:00",
            timezone_name="Europe/Helsinki",
        )
        self.assertEqual(due, "2026-03-29T09:00:00+03:00")

    def test_month_interval_clamps_end_of_month_without_drifting(self):
        anchor = datetime.fromisoformat("2026-01-31T09:00:00+02:00")
        self.assertEqual(
            add_interval(anchor, {"value": 1, "unit": "month"}).isoformat(),
            "2026-02-28T09:00:00+02:00",
        )
        self.assertEqual(
            add_interval(anchor, {"value": 2, "unit": "month"}).isoformat(),
            "2026-03-31T09:00:00+02:00",
        )

    def test_cron_matches_local_clock_in_iana_zone(self):
        self.assertTrue(cron_matches("15 9 * * 1-5", datetime.fromisoformat("2026-12-01T09:15:00+02:00")))
        self.assertFalse(cron_matches("15 9 * * 1-5", datetime.fromisoformat("2026-12-05T09:15:00+02:00")))

    def test_cron_latest_occurrence_returns_local_offset(self):
        result = latest_cron_occurrence(
            "0 9 * * *",
            now="2026-12-01T10:00:00+02:00",
            timezone_name="Europe/Helsinki",
            search_days=2,
        )
        self.assertEqual(result, "2026-12-01T09:00:00+02:00")

    def test_stepped_cron_day_field_keeps_day_of_week_and_day_of_month_semantics(self):
        expression = "0 9 */2 1 1"
        self.assertFalse(cron_matches(expression, datetime.fromisoformat("2027-01-04T09:00:00+02:00")))
        self.assertTrue(cron_matches(expression, datetime.fromisoformat("2027-01-11T09:00:00+02:00")))

    def test_cron_rejects_invalid_fields(self):
        with self.assertRaises(ValueError):
            cron_matches("99 9 * * *", datetime.fromisoformat("2026-12-01T09:00:00+02:00"))


class MaintenanceTriggerTests(unittest.TestCase):
    def test_scheduled_trigger_requires_due_signal(self):
        trigger = {"mode": "scheduled", "schedule": "0 9 * * *"}
        self.assertFalse(maintenance_trigger_is_eligible(trigger)[0])
        self.assertTrue(maintenance_trigger_is_eligible(trigger, scheduled_due=True)[0])

    def test_event_trigger_requires_matching_unconsumed_event(self):
        trigger = {"mode": "event", "event_type": "source_failure"}
        event = {"event_id": "evt-1", "event_type": "source_failure"}
        self.assertTrue(maintenance_trigger_is_eligible(trigger, event=event)[0])
        self.assertEqual(
            maintenance_trigger_is_eligible(
                trigger, event=event, consumed_event_ids={"evt-1"}
            )[1],
            "duplicate_event",
        )

    def test_manual_trigger_requires_explicit_matching_request(self):
        trigger = {
            "mode": "manual",
            "requester_id": "operator-1",
            "maintenance_task_id": "task-1",
        }
        request = {
            "request_id": "request-1",
            "requester_id": "operator-1",
            "maintenance_task_id": "task-1",
        }
        self.assertTrue(maintenance_trigger_is_eligible(trigger, manual_request=request)[0])
        request["maintenance_task_id"] = "another-task"
        self.assertFalse(maintenance_trigger_is_eligible(trigger, manual_request=request)[0])

    def test_disabled_or_unknown_trigger_is_not_implicitly_eligible(self):
        self.assertFalse(maintenance_trigger_is_eligible({"mode": "unknown"})[0])


    def test_production_manual_trigger_requires_explicit_request(self):
        execution = {"mode": "manual"}
        self.assertFalse(production_trigger_is_eligible(execution)[0])
        request = {
            "request_id": "11111111-1111-4111-8111-111111111111",
            "production_task_id": "22222222-2222-4222-8222-222222222222",
            "requester_id": "human-operator",
        }
        self.assertTrue(production_trigger_is_eligible(execution, manual_request=request)[0])

    def test_production_event_trigger_is_consumed_once(self):
        execution = {"mode": "event", "event_type": "run_failed"}
        event = {"event_id": "event-1", "event_type": "run_failed"}
        self.assertTrue(production_trigger_is_eligible(execution, event=event)[0])
        self.assertEqual(
            production_trigger_is_eligible(execution, event=event, consumed_event_ids={"event-1"})[1],
            "duplicate_event",
        )

    def test_production_scheduled_trigger_requires_due_slot(self):
        execution = {"mode": "scheduled", "schedule": "0 9 * * *"}
        self.assertFalse(production_trigger_is_eligible(execution)[0])
        self.assertTrue(production_trigger_is_eligible(execution, scheduled_due=True)[0])


class DeadlineAndRetryTests(unittest.TestCase):
    def test_deadline_is_inclusive(self):
        self.assertEqual(deadline_state(now=NOW, deadline_at=NOW), "timed_out")
        self.assertEqual(
            deadline_state(now="2026-12-01T11:59:59+02:00", deadline_at=NOW),
            "active",
        )

    def test_retry_uses_configured_limit_and_deterministic_jitter(self):
        args = dict(
            now=NOW, deadline_at="2026-12-01T14:00:00+02:00",
            attempt_number=1, max_attempts=3, initial_delay_seconds=60,
            multiplier=2, max_delay_seconds=300, jitter_percent=10,
            error_class="transient", idempotent=True,
            run_id="run-1", attempt_id="attempt-1",
        )
        first = retry_decision(**args)
        second = retry_decision(**args)
        self.assertEqual(first, second)
        self.assertTrue(first["retry"])
        self.assertGreaterEqual(first["delay_seconds"], 54)
        self.assertLessEqual(first["delay_seconds"], 66)

    def test_permanent_or_non_idempotent_errors_are_not_retried(self):
        args = dict(
            now=NOW, deadline_at="2026-12-01T14:00:00+02:00",
            attempt_number=1, max_attempts=3, initial_delay_seconds=60,
            multiplier=2, max_delay_seconds=300, jitter_percent=10,
            error_class="permanent", idempotent=True,
            run_id="run-1", attempt_id="attempt-1",
        )
        self.assertFalse(retry_decision(**args)["retry"])
        args["error_class"] = "transient"
        args["idempotent"] = False
        self.assertFalse(retry_decision(**args)["retry"])

    def test_retry_policy_is_read_from_immutable_task_snapshot(self):
        task = {
            "run_id": "run-1",
            "resolved_config": {"execution_policy": {
                "task": {"retry": {"max_attempts": 2, "initial_delay_seconds": 60,
                                   "multiplier": 2, "max_delay_seconds": 300, "jitter_percent": 0}},
                "receiver": {"retry": {"max_attempts": 1, "initial_delay_seconds": 30,
                                       "multiplier": 2, "max_delay_seconds": 120, "jitter_percent": 0}},
            }},
        }
        decision = retry_from_task_policy(
            task, phase="task", now=NOW,
            deadline_at="2026-12-01T14:00:00+02:00", attempt_number=1,
            attempt_id="attempt-1", error_class="transient", idempotent=True,
        )
        self.assertTrue(decision["retry"])
        receiver = retry_from_task_policy(
            task, phase="receiver", now=NOW,
            deadline_at="2026-12-01T14:00:00+02:00", attempt_number=1,
            attempt_id="attempt-2", error_class="transient", idempotent=True,
        )
        self.assertEqual(receiver["reason"], "attempt_limit")

    def test_retry_stops_at_attempt_limit_or_deadline(self):
        args = dict(
            now=NOW, deadline_at="2026-12-01T14:00:00+02:00",
            attempt_number=3, max_attempts=3, initial_delay_seconds=60,
            multiplier=2, max_delay_seconds=300, jitter_percent=0,
            error_class="transient", idempotent=True,
            run_id="run-1", attempt_id="attempt-1",
        )
        self.assertEqual(retry_decision(**args)["reason"], "attempt_limit")
        args["attempt_number"] = 1
        args["deadline_at"] = "2026-12-01T12:00:30+02:00"
        self.assertEqual(retry_decision(**args)["reason"], "retry_after_deadline")


if __name__ == "__main__":
    unittest.main()
