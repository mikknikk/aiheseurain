"""Testaa aktiivisen V2-runtime- ja määritysskeemakatalogin eheys."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator
from scripts.validate_schemas import ROOT, check_references, load_schema_catalog, validate_data

SCHEMAS = ROOT / "schemas"
EXAMPLES = {
    "configuration/task-type-v2.schema.json": [
        "examples/configuration-task-type-v2-example.json",
    ],
    "configuration/topic-v2.schema.json": [
        "examples/configuration-topic-v2-example.json",
    ],
    "configuration/production-task.schema.json": [
        "examples/configuration-production-task-example.json",
    ],
    "task/task-request-v2.schema.json": [
        "examples/task-tracking-v2-example.json",
        "examples/task-production-v2-example.json",
        "examples/task-maintenance-v2-example.json",
    ],
    "delivery/delivery-metadata-v2.schema.json": [
        "examples/delivery-tracking-v2-example.json",
        "examples/delivery-production-v2-example.json",
        "examples/delivery-maintenance-v2-example.json",
    ],
    "receiver/run-v2.schema.json": [
        "examples/run-tracking-v2-example.json",
        "examples/run-production-v2-example.json",
        "examples/run-maintenance-v2-example.json",
    ],
    "receiver/event-v2.schema.json": [
        "examples/event-approval-requested-v2-example.json",
        "examples/event-delivery-accepted-v2-example.json",
        "examples/event-publication-committed-v2-example.json",
    ],
    "definitions/instance.schema.json": [
        "examples/instance-valid.json",
    ],
}

class SchemaContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.load_errors = load_schema_catalog()

    def load_example(self, relative):
        return json.loads((SCHEMAS / relative).read_text(encoding="utf-8"))

    def test_every_schema_uses_draft_2020_12(self):
        self.assertEqual(self.load_errors, [])
        for schema in self.catalog.values():
            self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
            Draft202012Validator.check_schema(schema)

    def test_every_reference_resolves_locally(self):
        self.assertEqual(check_references(self.catalog), [])

    def test_all_v2_examples_are_valid(self):
        for schema_path, examples in EXAMPLES.items():
            for example_path in examples:
                with self.subTest(schema=schema_path, example=example_path):
                    errors = validate_data(
                        self.load_example(example_path), SCHEMAS / schema_path,
                        self.catalog, example_path,
                    )
                    self.assertEqual(errors, [])

    def test_primary_v2_contracts_reject_unknown_fields(self):
        for schema_path, examples in EXAMPLES.items():
            example_path = examples[0]
            with self.subTest(schema=schema_path):
                candidate = copy.deepcopy(self.load_example(example_path))
                candidate["unexpected_field"] = True
                errors = validate_data(candidate, SCHEMAS / schema_path, self.catalog, schema_path)
                self.assertTrue(errors, schema_path)

    def test_v1_runtime_schemas_are_absent(self):
        removed = (
            "task/task-request.schema.json",
            "task/task-input.schema.json",
            "delivery/delivery-metadata.schema.json",
            "receiver/run.schema.json",
            "receiver/event.schema.json",
            "configuration/topic.schema.json",
            "configuration/task-type.schema.json",
        )
        for relative in removed:
            with self.subTest(schema=relative):
                self.assertFalse((SCHEMAS / relative).exists())

    def test_schema_catalog_has_no_v1_runtime_contracts(self):
        forbidden_ids = {
            "https://schemas.aiheseurain/task/task-request.schema.json",
            "https://schemas.aiheseurain/delivery/delivery-metadata.schema.json",
            "https://schemas.aiheseurain/receiver/run.schema.json",
            "https://schemas.aiheseurain/receiver/event.schema.json",
            "https://schemas.aiheseurain/configuration/topic.schema.json",
            "https://schemas.aiheseurain/configuration/task-type.schema.json",
        }
        self.assertTrue(forbidden_ids.isdisjoint(self.catalog))

    def test_tracking_task_requires_period_and_scheduled_trigger(self):
        candidate = self.load_example("examples/task-tracking-v2-example.json")
        schema = SCHEMAS / "task/task-request-v2.schema.json"
        self.assertEqual(validate_data(candidate, schema, self.catalog, "tracking-v2"), [])
        del candidate["period"]
        self.assertTrue(validate_data(candidate, schema, self.catalog, "tracking-v2"))
        candidate["period"] = {"from": "2026-12-01T00:00:00+02:00", "to": None}
        candidate["trigger"]["mode"] = "manual"
        self.assertTrue(validate_data(candidate, schema, self.catalog, "tracking-v2"))

    def test_tracking_delivery_requires_actual_end_for_open_period(self):
        candidate = self.load_example("examples/delivery-tracking-v2-example.json")
        schema = SCHEMAS / "delivery/delivery-metadata-v2.schema.json"
        self.assertEqual(validate_data(candidate, schema, self.catalog, "tracking-delivery-v2"), [])
        candidate["class_result"]["period"]["to"] = None
        self.assertTrue(validate_data(candidate, schema, self.catalog, "tracking-delivery-v2"))

    def test_source_check_accepts_search_excerpt_but_rejects_unknown_readability(self):
        candidate = {
            "check_attempt_id": "123e4567-e89b-42d3-a456-426614174000",
            "source_id": "nile-post",
            "channel_id": "news",
            "run_id": "run-1",
            "attempted_at": "2026-12-06T10:13:00+02:00",
            "requested_url": "https://example.com/article",
            "open_result": "failed",
            "readability": "search_excerpt",
        }
        schema = SCHEMAS / "delivery/source-check.schema.json"
        self.assertEqual(validate_data(candidate, schema, self.catalog, "source-check"), [])
        candidate["readability"] = "made_up_value"
        self.assertTrue(validate_data(candidate, schema, self.catalog, "source-check"))

    def test_source_discovery_modes_match_runtime_contract(self):
        for relative in (
            "configuration/task-type-config/news-report.schema.json",
            "configuration/task-type-config/event-monitor.schema.json",
        ):
            schema = SCHEMAS / relative
            valid = {
                "source_discovery": {"mode": "use_unregistered"},
                "source_registry_addition": {"mode": "propose"},
            }
            self.assertEqual(validate_data(valid, schema, self.catalog, relative), [])
            invalid = {"source_discovery": {"mode": "enabled"}}
            self.assertTrue(validate_data(invalid, schema, self.catalog, relative))

    def test_v2_task_classes_are_exclusive(self):
        candidate = self.load_example("examples/task-production-v2-example.json")
        candidate["tracking_id"] = "77cf6e4d-c78e-40b7-9031-c269aca1e1e0"
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "task-class-exclusivity"))

    def test_v2_production_has_no_tracking_period_requirement(self):
        candidate = self.load_example("examples/task-production-v2-example.json")
        self.assertNotIn("topic_id", candidate)
        self.assertFalse(candidate.get("profiles"))
        self.assertNotIn("period", candidate)
        self.assertEqual(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "production-v2"), [])

    def test_v2_maintenance_rejects_tracking_fields(self):
        candidate = self.load_example("examples/task-maintenance-v2-example.json")
        candidate["period"] = {"from": "2026-12-01T00:00:00+02:00", "to": None}
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "maintenance-v2"))

    def test_event_details_are_constrained_by_event_type(self):
        candidate = self.load_example("examples/event-delivery-accepted-v2-example.json")
        candidate["event_type"] = "made_up_event"
        self.assertTrue(validate_data(candidate, SCHEMAS / "receiver/event-v2.schema.json", self.catalog, "event-v2"))

    def test_v2_task_request_rejects_legacy_rss_history_field(self):
        candidate = self.load_example("examples/task-tracking-v2-example.json")
        candidate["history"] = {"repository": "instance", "path": "feeds/example.xml", "revision": "a" * 40}
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "history-v2"))


if __name__ == "__main__":
    unittest.main()
