"""V2-run- ja tapahtumaskeemojen sekä niiden viittausten testit."""

from __future__ import annotations

import copy
import json
import unittest

from scripts.validate_run import validate_event_stream, validate_run_references
from scripts.validate_schemas import ROOT, load_schema_catalog, validate_data

SCHEMAS = ROOT / "schemas"
RUN_SCHEMA = SCHEMAS / "receiver/run-v2.schema.json"
EVENT_SCHEMA = SCHEMAS / "receiver/event-v2.schema.json"


class V2RunEventTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.catalog_errors = load_schema_catalog()
        if cls.catalog_errors:
            raise AssertionError(cls.catalog_errors)

    def example(self, name):
        return json.loads((SCHEMAS / "examples" / name).read_text(encoding="utf-8"))

    def test_all_run_examples_match_schema_and_references(self):
        for name in (
            "run-tracking-v2-example.json",
            "run-production-v2-example.json",
            "run-maintenance-v2-example.json",
        ):
            with self.subTest(name=name):
                run = self.example(name)
                self.assertEqual(validate_data(run, RUN_SCHEMA, self.catalog, name), [])
                self.assertEqual(validate_run_references(run), [])

    def test_production_run_supports_multiple_artifacts_and_publications(self):
        run = self.example("run-production-v2-example.json")
        self.assertEqual(len(run["artifacts"]), 2)
        self.assertEqual(len(run["publications"]), 2)
        report_publications = [p for p in run["publications"] if "research-report" in p["artifact_ids"]]
        self.assertEqual(len(report_publications), 2)
        self.assertEqual(validate_run_references(run), [])


    def test_task_request_file_revision_is_independent_of_instance_snapshot_revision(self):
        run = self.example("run-production-v2-example.json")
        run["task_request"]["revision"] = "d" * 40
        self.assertNotEqual(run["task_request"]["revision"], run["instance_revision"])
        self.assertEqual(validate_run_references(run), [])

    def test_superseded_publication_can_reference_previous_delivery(self):
        run = self.example("run-production-v2-example.json")
        old_delivery_id = run["accepted_delivery_id"]
        old_receipt = next(item for item in run["deliveries"] if item["delivery_id"] == old_delivery_id)
        old_receipt["status"] = "superseded"
        new_delivery_id = "9a2c4e6f-8b10-4d2a-9c4e-6f8b10d2a9c4"
        run["deliveries"].append({
            "delivery_id": new_delivery_id,
            "path": f"deliveries/{run['run_id']}/{new_delivery_id}/delivery.json",
            "revision": "a" * 40,
            "received_at": "2026-12-03T10:00:00+02:00",
            "status": "accepted",
            "validation_status": "passed",
            "supersedes_delivery_id": old_delivery_id,
        })
        run["accepted_delivery_id"] = new_delivery_id
        run["artifacts"] = [
            {"delivery_id": new_delivery_id, "artifact_id": item["artifact_id"]}
            for item in run["artifacts"]
        ]
        for publication in run["publications"]:
            publication["status"] = "superseded"
        run["publications"].append({
            "publication_id": "8b10d2a9-c4e6-4f8b-9a2c-4e6f8b10d2a9",
            "publication_request_id": "corrected-publication",
            "delivery_id": new_delivery_id,
            "target_id": "research-html",
            "artifact_ids": [run["artifacts"][0]["artifact_id"]],
            "status": "pending",
        })
        self.assertEqual(validate_run_references(run), [])
        self.assertEqual(validate_data(run, RUN_SCHEMA, self.catalog, "superseded-publication-run"), [])

    def test_run_rejects_missing_accepted_delivery(self):
        run = self.example("run-production-v2-example.json")
        run["accepted_delivery_id"] = "11111111-1111-4111-8111-111111111111"
        errors = validate_run_references(run)
        self.assertTrue(any("accepted_delivery_id" in error and "missing_reference" in error for error in errors))

    def test_publication_must_reference_registered_artifact(self):
        run = self.example("run-production-v2-example.json")
        run["publications"][0]["artifact_ids"].append("missing-artifact")
        errors = validate_run_references(run)
        self.assertTrue(any("missing_reference" in error and "artifact_ids" in error for error in errors))

    def test_publication_must_reference_accepted_delivery(self):
        run = self.example("run-production-v2-example.json")
        run["publications"][0]["delivery_id"] = "11111111-1111-4111-8111-111111111111"
        errors = validate_run_references(run)
        self.assertTrue(any("delivery_mismatch" in error for error in errors))

    def test_run_schema_rejects_wrong_class_fields_and_status(self):
        run = self.example("run-production-v2-example.json")
        run["task_ref"]["tracking_id"] = "5b2e4a77-1d80-4c1b-a7c2-9f4b11b6e111"
        self.assertTrue(validate_data(run, RUN_SCHEMA, self.catalog, "mixed-run-class"))
        run = self.example("run-production-v2-example.json")
        run["producer_status"] = "no_report"
        self.assertTrue(validate_data(run, RUN_SCHEMA, self.catalog, "invalid-production-status"))

    def test_all_event_examples_match_schema(self):
        for name in (
            "event-delivery-accepted-v2-example.json",
            "event-publication-committed-v2-example.json",
            "event-approval-requested-v2-example.json",
        ):
            with self.subTest(name=name):
                event = self.example(name)
                self.assertEqual(validate_data(event, EVENT_SCHEMA, self.catalog, name), [])

    def test_event_schema_requires_delivery_reference_for_delivery_events(self):
        event = self.example("event-delivery-accepted-v2-example.json")
        del event["references"]["delivery_id"]
        self.assertTrue(validate_data(event, EVENT_SCHEMA, self.catalog, "delivery-event-without-ref"))

    def test_event_schema_requires_publication_and_delivery_references(self):
        event = self.example("event-publication-committed-v2-example.json")
        del event["references"]["delivery_id"]
        self.assertTrue(validate_data(event, EVENT_SCHEMA, self.catalog, "publication-event-without-delivery"))

    def test_event_stream_sequence_and_timestamps_are_monotonic(self):
        first = self.example("event-delivery-accepted-v2-example.json")
        events = []
        for sequence in range(1, 4):
            event = copy.deepcopy(first)
            event["event_id"] = f"6a1e2d3c-4b5a-4c6d-8e9f-0123456789a{sequence}"
            event["sequence"] = sequence
            event["occurred_at"] = f"2026-12-02T09:05:0{sequence}+02:00"
            events.append(event)
        self.assertEqual(validate_event_stream(events, first["run_id"], last_event_sequence=3), [])

    def test_event_stream_rejects_gaps_duplicate_ids_and_time_reversal(self):
        first = self.example("event-delivery-accepted-v2-example.json")
        events = [copy.deepcopy(first), copy.deepcopy(first)]
        events[0]["sequence"] = 1
        events[1]["sequence"] = 3
        events[1]["occurred_at"] = "2026-12-02T09:04:00+02:00"
        errors = validate_event_stream(events, first["run_id"], last_event_sequence=3)
        self.assertTrue(any("sequence_gap" in error for error in errors))
        self.assertTrue(any("duplicate_reference" in error for error in errors))
        self.assertTrue(any("time_order" in error for error in errors))
        self.assertTrue(any("sequence_mismatch" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
