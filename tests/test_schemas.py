"""Testaa skeemakatalogi, paikalliset viittaukset ja pääskeemojen rajat."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from scripts.validate_schemas import (
    ROOT, check_references, load_schema_catalog, make_resolver, validate_data,
)

SCHEMAS = ROOT / "schemas"
STAMP = "2026-11-30T12:00:00+02:00"
SHA = "a" * 40
UUID = "77cf6e4d-c78e-40b7-9031-c269aca1e1e0"

EXAMPLES = {
    "configuration/task-type.schema.json": {
        "schema_version":"1.0.0","id":"news-report","description":"Example task type",
        "config_schema":{"repository":"software","path":"schemas/configuration/task-type-config/news-report.schema.json"},
        "defaults":{},"overridable_paths":["/search_terms"],
        "processing":{"purpose":"report","period_required":True},
        "reporting":{"language":"fi","delivery_format":"rss_item","include_full_report":True,"rss_link_element":False},
        "default_sources":[],"required_sources":[],"instruction":"docs/task-types/news-report.md","execution_policy":{"task":{"deadline_seconds":86400,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":3600,"jitter_percent":10}},"receiver":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":1800,"jitter_percent":10}}}},
    "configuration/task-type-v2.schema.json": {
        "schema_version":"2.0.0","id":"research","description":"Example research task type",
        "config_schema":{"repository":"software","path":"schemas/configuration/task-type-config/research.schema.json"},
        "defaults":{},"overridable_paths":["/question","/scope"],
        "processing":{"purpose":"research","period_requirement":"optional"},
        "default_sources":[],"required_sources":[],"instruction":"docs/task-types/research.md",
        "execution_policy":{"task":{"deadline_seconds":86400,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":3600,"jitter_percent":10}},"receiver":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":1800,"jitter_percent":10}}}},
    "configuration/publication-target.schema.json": {
        "id":"research-html","format":"html","enabled":False,"settings":{}},
    "configuration/topic-v2.schema.json": {
        "schema_version":"2.0.0","topic_id":"example-topic-v2","tracking_id":"5b2e4a77-1d80-4c1b-a7c2-9f4b11b6e111",
        "task_type":"research","enabled":False,"profiles":[],"interval":{"value":7,"unit":"day"},
        "settings":{"question":"Example tracking research"},
        "source_registry":{"repository":"instance","path":"data/sources/registry.json"},
        "source_selection":{"mode":"inherit","entries":[]},"instruction":"docs/topics/example-topic-v2.md",
        "initial_due_at":"2026-12-02T09:00:00+02:00","publication_targets":[]},
    "configuration/production-task.schema.json": {
        "schema_version":"1.0.0","production_task_id":"example-research",
        "description":"Example production task","enabled":False,"task_type":"research","profiles":[],
        "settings":{"question":"Example question"},"inputs":[],
        "publication_targets":[{"id":"research-html","format":"html","enabled":False,"settings":{}}],
        "instruction":"docs/production-tasks/example-research.md","execution":{"mode":"manual"},
        "execution_policy":{"task":{"deadline_seconds":86400,"claim_lease_seconds":300,"heartbeat_interval_seconds":60,"max_claim_attempts":2,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":3600,"jitter_percent":10}},"receiver":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":1800,"jitter_percent":10}}}},
    "configuration/task-type-config/research.schema.json": {
        "question":"A research question","scope":"Optional scope"},
    "configuration/profile.schema.json": {
        "schema_version":"1.0.0","id":"general-news","task_type":"news-report","description":"Example profile","settings":{},"instruction":"docs/profiles/general-news.md"},
    "configuration/topic.schema.json": {
        "schema_version":"1.0.0","topic_id":"example-topic","tracking_id":UUID,"task_type":"news-report","enabled":False,
        "profiles":["general-news"],"interval":{"value":7,"unit":"day"},"initial_due_at":STAMP,"settings":{},
        "source_registry":{"repository":"instance","path":"data/sources/registry.json"},
        "source_selection":{"mode":"inherit","entries":[]},"instruction":"docs/topics/example-topic.md"},
    "configuration/maintenance-task.schema.json": {
        "schema_version":"1.0.0","maintenance_task_id":"integrity-review","maintenance_type_id":"integrity-review","description":"Example maintenance task",
        "enabled":False,"scope":{"kind":"instance","targets":[]},"trigger":{"mode":"manual"},
        "settings":{"activity_level":"advisory","allowed_actions":[]},"instruction":"docs/maintenance/integrity-review.md","execution_policy":{"task":{"deadline_seconds":86400,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":3600,"jitter_percent":10}},"receiver":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":1800,"jitter_percent":10}}}},
    "configuration/source-registry.schema.json":{"schema_version":"1.0.0","sources":[]},
    "configuration/source-proposal.schema.json":{
        "schema_version":"1.0.0","proposal_id":UUID,"status":"pending",
        "source":{"name":"Example source","publisher":"Example publisher"},
        "channels":[{"url":"https://example.org","kind":"website"}],
        "provenance":{"discovered_at":STAMP,"discovery_method":"manual","run_id":"run-1"},
        "rationale":"Relevant to the topic"},
    "configuration/task-type-config/news-report.schema.json":{"search_terms":[],"content_scope":"news"},
    "configuration/task-type-config/event-monitor.schema.json":{"event_categories":[]},
    "task/task-request.schema.json":{
        "schema_version":"1.0.0","task_class":"tracking","run_id":"20261130-120000-p0200-topic-a-news-report","software_revision":SHA,"instance_revision":SHA,
        "issued_at":STAMP,"deadline_at":"2026-11-30T13:00:00+02:00","inputs":[],
        "instructions":[{"id":"base-prompt","repository":"software","path":"prompts/base.txt","revision":SHA}],
        "resolved_config":{"timezone":"Europe/Helsinki","execution_policy":{"task":{"deadline_seconds":86400,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":3600,"jitter_percent":10}},"receiver":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":1800,"jitter_percent":10}}}},
        "tracking_id":UUID,"topic_id":"topic-a","task_type":"news-report","period":{"from":STAMP,"to":None},
        "history":{"repository":"instance","path":"feeds/topic-a/news-report.xml","revision":SHA},"profiles":[],"scheduled_due_at":STAMP},
    "task/task-request-v2.schema.json": {
        "schema_version":"2.0.0","task_class":"production",
        "run_id":"20261202-091500-p0200-production-6a4e7e7c-6e25-4b2d-8a2c-2a7d6a5e9f31","software_revision":SHA,"instance_revision":"b"*40,
        "issued_at":"2026-12-02T09:15:00+02:00","deadline_at":"2026-12-02T10:15:00+02:00",
        "inputs":[],"instructions":[
            {"id":"task-request-guide","repository":"software","path":"docs/task-request.md","revision":SHA},
            {"id":"research-guide","repository":"instance","path":"docs/task-types/research.md","revision":"b"*40}],
        "resolved_config":{"timezone":"Europe/Helsinki","question":"Research question",
            "execution_policy":{"task":{"deadline_seconds":86400,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":3600,"jitter_percent":10}},
                "receiver":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":1800,"jitter_percent":10}}}},
        "trigger":{"mode":"manual","request_id":"4b5c6d7e-8f90-4a12-8b34-5c6d7e8f9012","requester_id":"user-request","observed_at":"2026-12-02T09:15:00+02:00"},
        "production_task_id":"example-research","task_type":"research"},
    "delivery/delivery-metadata.schema.json":{
        "schema_version":"1.0.0","task_class":"tracking","run_id":"run-1","delivery_id":"delivery-1",
        "software_revision":SHA,"instance_revision":SHA,"producer":{"id":"chatgpt","version":"1.0.0"},
        "tracking_id":UUID,"topic_id":"topic-a","task_type":"news-report","period":{"from":STAMP,"to":None},
        "result":{"result_status":"no_report","summary":"No report","source_checks":[],"observations":[],"checks":[]}},
    "receiver/run.schema.json":{
        "schema_version":"1.0.0","run_id":"run-1","task_class":"tracking",
        "task":{"tracking_id":UUID,"topic_id":"topic-a","task_type":"news-report"},
        "software_revision":SHA,"instance_revision":SHA,"issued_at":STAMP,"task_lifecycle":"completed",
        "receiver_status":"accepted","validation":{"status":"passed","checks":[]},"publication":{"status":"not_required"},
        "created_at":STAMP,"updated_at":STAMP},
    "receiver/maintenance-request.schema.json":{
        "schema_version":"1.0.0","request_id":"11111111-1111-4111-8111-111111111111",
        "maintenance_task_id":UUID,"requester_id":"maintainer","requested_at":STAMP,
        "reason":"Manual review requested"},
    "receiver/event.schema.json":{
        "event_id":"event-1","run_id":"run-1","sequence":1,"event_type":"run_created","occurred_at":STAMP,
        "actor":{"type":"system"},"references":{},"details":{}},
    "receiver/source-statistics.schema.json":{"schema_version":"1.0.0","calculated_at":STAMP,"period":{"kind":"rolling","days":30,"from":STAMP,"to":STAMP},"sources":[]},
    "receiver/retention-policy.schema.json":{"schema_version":"1.0.0","updated_at":STAMP,"timezone":"Europe/Helsinki",
        "policies":[{"artifact_type":"run","retention_days":365,"archive_before_delete":True,"exceptions_allowed":True}]},
    "receiver/retention-exception.schema.json":{"schema_version":"1.0.0","exception_id":UUID,"artifact_type":"run",
        "artifact_path":"runs/run-1/run.json","reason":"Legal hold","created_at":STAMP,"created_by":"maintainer",
        "expires_at":STAMP,"status":"active"},
    "delivery/observation.schema.json":{"observation_id":"obs-1","title":"Observation","summary":"Summary","observed_at":STAMP,
        "sources":[{"source_id":"source-a","channel_id":"web","url":"https://example.org","accessed_at":STAMP}]},
    "delivery/quality-check.schema.json":{"check_id":"fact-check","status":"passed"},
    "delivery/source-check.schema.json":{"check_attempt_id":"attempt-1","source_id":"source-a","channel_id":"web",
        "run_id":"run-1","attempted_at":STAMP,"requested_url":"https://example.org","open_result":"opened","readability":"readable"},
}

class SchemaContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.load_errors = load_schema_catalog()

    def test_every_schema_uses_draft_2020_12(self):
        self.assertEqual(self.load_errors, [])
        for schema in self.catalog.values():
            self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
            Draft202012Validator.check_schema(schema)

    def test_every_reference_resolves_locally(self):
        self.assertEqual(check_references(self.catalog), [])

    def test_all_primary_contract_examples_are_valid(self):
        for relative, example in EXAMPLES.items():
            with self.subTest(schema=relative):
                schema_path = SCHEMAS / relative
                errors = validate_data(example, schema_path, self.catalog, relative)
                self.assertEqual(errors, [])

    def test_unknown_fields_are_rejected_for_all_primary_contracts(self):
        for relative, example in EXAMPLES.items():
            with self.subTest(schema=relative):
                candidate = copy.deepcopy(example)
                candidate["unexpected_field"] = True
                errors = validate_data(candidate, SCHEMAS / relative, self.catalog, relative)
                self.assertTrue(errors, relative)

    def test_tracking_and_maintenance_task_classes_are_exclusive(self):
        schema = self.catalog["https://schemas.aiheseurain/task/task-request.schema.json"]
        tracking = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        tracking["maintenance_task_id"] = UUID
        validator = Draft202012Validator(schema, format_checker=FormatChecker(), resolver=make_resolver(schema, self.catalog))
        self.assertTrue(list(validator.iter_errors(tracking)))

    def test_task_inputs_reject_unknown_fields(self):
        schema = self.catalog["https://schemas.aiheseurain/task/task-request.schema.json"]
        candidate = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        candidate["inputs"] = [{"id":"registry","kind":"source_registry","repository":"instance","path":"data/sources/registry.json","extra":1}]
        validator = Draft202012Validator(schema, resolver=make_resolver(schema, self.catalog))
        self.assertTrue(list(validator.iter_errors(candidate)))

    def test_invalid_timestamp_is_rejected(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        candidate["issued_at"] = "2026-11-30T12:00:00"
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "task")
        self.assertTrue(errors)

    def test_maintenance_task_request_example_is_valid(self):
        candidate = {
            "schema_version":"1.0.0","task_class":"maintenance",
            "run_id":"20261201-120000-p0200-maintenance-"+UUID,
            "software_revision":SHA,"instance_revision":SHA,
            "issued_at":"2026-12-01T12:00:00+02:00","deadline_at":"2026-12-01T13:00:00+02:00",
            "inputs":[],
            "instructions":[{"id":"maintenance-guide","repository":"instance","path":"docs/maintenance/integrity-review.md","revision":SHA}],
            "resolved_config":{"timezone":"Europe/Helsinki","activity_level":"advisory","allowed_actions":[],"execution_policy":{"task":{"deadline_seconds":86400,"retry":{"max_attempts":1,"initial_delay_seconds":60,"multiplier":2,"max_delay_seconds":3600,"jitter_percent":10}},"receiver":{"deadline_seconds":3600,"retry":{"max_attempts":1,"initial_delay_seconds":30,"multiplier":2,"max_delay_seconds":1800,"jitter_percent":10}}}},
            "maintenance_task_id":UUID,"maintenance_type_id":"integrity-review",
            "scope":{"kind":"instance","targets":[]},"trigger":{"mode":"manual","requester_id":"maintainer","request_id":"11111111-1111-4111-8111-111111111111","observed_at":STAMP}
        }
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "maintenance-task")
        self.assertEqual(errors, [])

    def test_task_request_rejects_multiple_tasks_in_one_file(self):
        candidate = [copy.deepcopy(EXAMPLES["task/task-request.schema.json"]), copy.deepcopy(EXAMPLES["task/task-request.schema.json"])]
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "task")
        self.assertTrue(errors)

    def test_task_request_rejects_missing_required_fields(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        del candidate["history"]
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "task")
        self.assertTrue(errors)

    def test_task_request_rejects_wrong_class_fields(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        candidate["maintenance_task_id"] = UUID
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "task")
        self.assertTrue(errors)

    def test_task_request_rejects_branch_names_as_revisions(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        candidate["instructions"][0]["revision"] = "main"
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "task")
        self.assertTrue(errors)

    def test_task_request_history_requires_instance_repository(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        candidate["history"]["repository"] = "software"
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "task")
        self.assertTrue(errors)

    def test_task_request_requires_timezone_in_resolved_config(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        del candidate["resolved_config"]["timezone"]
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "task")
        self.assertTrue(errors)

    def test_task_request_period_rejects_timezone_field(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request.schema.json"])
        candidate["period"]["timezone"] = "Europe/Helsinki"
        errors = validate_data(candidate, SCHEMAS / "task/task-request.schema.json", self.catalog, "task")
        self.assertTrue(errors)

    def test_task_class_example_files_are_valid(self):
        for filename in ("task-tracking-example.json", "task-maintenance-example.json"):
            with self.subTest(filename=filename):
                example = json.loads((SCHEMAS / "examples" / filename).read_text(encoding="utf-8"))
                errors = validate_data(example, SCHEMAS / "task/task-request.schema.json", self.catalog, filename)
                self.assertEqual(errors, [])


    def test_v2_task_classes_are_exclusive(self):
        schema = self.catalog["https://schemas.aiheseurain/task/task-request-v2.schema.json"]
        candidate = copy.deepcopy(EXAMPLES["task/task-request-v2.schema.json"])
        candidate["tracking_id"] = UUID
        validator = Draft202012Validator(schema, format_checker=FormatChecker(), resolver=make_resolver(schema, self.catalog))
        self.assertTrue(list(validator.iter_errors(candidate)))

    def test_v2_1_production_delivery_requires_topic_id(self):
        candidate = json.loads((SCHEMAS / "examples/delivery-production-v2-example.json").read_text(encoding="utf-8"))
        self.assertEqual(validate_data(candidate, SCHEMAS / "delivery/delivery-metadata-v2.schema.json", self.catalog, "production-delivery-v2.1"), [])
        candidate["task_ref"].pop("topic_id")
        self.assertTrue(validate_data(candidate, SCHEMAS / "delivery/delivery-metadata-v2.schema.json", self.catalog, "production-delivery-v2.1-missing-topic"))
        candidate["schema_version"] = "2.0.0"
        self.assertEqual(validate_data(candidate, SCHEMAS / "delivery/delivery-metadata-v2.schema.json", self.catalog, "production-delivery-v2.0-compat"), [])

    def test_v2_production_allows_no_topic_profiles_or_period(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request-v2.schema.json"])
        self.assertNotIn("topic_id", candidate)
        self.assertNotIn("profiles", candidate)
        self.assertNotIn("period", candidate)
        self.assertEqual(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "production-v2"), [])

    def test_v2_receiver_limits_are_positive_and_reject_unknown_fields(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request-v2.schema.json"])
        candidate["resolved_config"]["receiver_limits"] = {
            "max_files": 20,
            "max_file_bytes": 2048,
            "max_total_bytes": 8192,
        }
        self.assertEqual(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "receiver-limits"), [])
        candidate["resolved_config"]["receiver_limits"]["max_files"] = 0
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "receiver-limits"))
        candidate["resolved_config"]["receiver_limits"] = {"unknown": 1}
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "receiver-limits"))

    def test_v2_tracking_requires_period_and_scheduled_trigger(self):
        candidate = json.loads((SCHEMAS / "examples/task-tracking-v2-example.json").read_text(encoding="utf-8"))
        self.assertEqual(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "tracking-v2"), [])
        del candidate["period"]
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "tracking-v2"))
        candidate["period"] = {"from": STAMP, "to": None}
        candidate["trigger"]["mode"] = "manual"
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "tracking-v2"))

    def test_v2_maintenance_rejects_tracking_and_production_fields(self):
        candidate = json.loads((SCHEMAS / "examples/task-maintenance-v2-example.json").read_text(encoding="utf-8"))
        self.assertEqual(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "maintenance-v2"), [])
        candidate["period"] = {"from": STAMP, "to": None}
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "maintenance-v2"))

    def test_v2_trigger_fields_are_exclusive(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request-v2.schema.json"])
        candidate["trigger"]["schedule"] = "unexpected-schedule"
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "trigger-v2"))

    def test_v2_rejects_legacy_rss_history_field(self):
        candidate = copy.deepcopy(EXAMPLES["task/task-request-v2.schema.json"])
        candidate["history"] = {"repository": "instance", "path": "feeds/example.xml", "revision": SHA}
        self.assertTrue(validate_data(candidate, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, "history-v2"))


    def test_v2_task_class_example_files_are_valid(self):
        for filename in ("task-tracking-v2-example.json", "task-production-v2-example.json", "task-maintenance-v2-example.json"):
            with self.subTest(filename=filename):
                example = json.loads((SCHEMAS / "examples" / filename).read_text(encoding="utf-8"))
                errors = validate_data(example, SCHEMAS / "task/task-request-v2.schema.json", self.catalog, filename)
                self.assertEqual(errors, [])

    def test_event_details_are_constrained_by_event_type(self):
        candidate = copy.deepcopy(EXAMPLES["receiver/event.schema.json"])
        candidate["event_type"] = "delivery_received"
        errors = validate_data(candidate, SCHEMAS / "receiver/event.schema.json", self.catalog, "event")
        self.assertTrue(errors)
        candidate["references"] = {"delivery_id":"delivery-1"}
        self.assertEqual(validate_data(candidate, SCHEMAS / "receiver/event.schema.json", self.catalog, "event"), [])

    def test_maintenance_events_require_proposal_reference(self):
        candidate = copy.deepcopy(EXAMPLES["receiver/event.schema.json"])
        candidate["event_type"] = "maintenance_approved"
        errors = validate_data(candidate, SCHEMAS / "receiver/event.schema.json", self.catalog, "event")
        self.assertTrue(errors)
        candidate["references"] = {"proposal_id":UUID}
        self.assertEqual(validate_data(candidate, SCHEMAS / "receiver/event.schema.json", self.catalog, "event"), [])

    def test_statistics_window_is_configurable(self):
        candidate = copy.deepcopy(EXAMPLES["receiver/source-statistics.schema.json"])
        candidate["period"] = {"kind":"rolling","days":17,"from":STAMP,"to":STAMP}
        self.assertEqual(validate_data(candidate, SCHEMAS / "receiver/source-statistics.schema.json", self.catalog, "statistics"), [])
    def test_receiver_event_types_are_closed(self):
        candidate = copy.deepcopy(EXAMPLES["receiver/event.schema.json"])
        candidate["event_type"] = "made_up_event"
        errors = validate_data(candidate, SCHEMAS / "receiver/event.schema.json", self.catalog, "event")
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
