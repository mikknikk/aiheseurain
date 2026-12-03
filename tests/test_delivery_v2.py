"""V2-toimituksen artefakti- ja julkaisupyyntöviittausten toiminnalliset testit."""

from __future__ import annotations

import copy
import json
import unittest

from scripts.validate_delivery import validate_delivery_references
from scripts.validate_schemas import ROOT, load_schema_catalog, validate_data

SCHEMAS = ROOT / "schemas"
DELIVERY_SCHEMA = SCHEMAS / "delivery/delivery-metadata-v2.schema.json"


class V2DeliveryReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.catalog_errors = load_schema_catalog()
        if cls.catalog_errors:
            raise AssertionError(cls.catalog_errors)

    def example(self, name):
        return json.loads((SCHEMAS / "examples" / name).read_text(encoding="utf-8"))

    def test_all_v2_delivery_examples_match_schema_and_references(self):
        for name in (
            "delivery-tracking-v2-example.json",
            "delivery-production-v2-example.json",
            "delivery-maintenance-v2-example.json",
        ):
            with self.subTest(name=name):
                delivery = self.example(name)
                self.assertEqual(validate_data(delivery, DELIVERY_SCHEMA, self.catalog, name), [])
                self.assertEqual(validate_delivery_references(delivery), [])

    def test_delivery_schema_rejects_fields_from_another_task_class(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["tracking_id"] = "5b2e4a77-1d80-4c1b-a7c2-9f4b11b6e111"
        errors = validate_data(delivery, DELIVERY_SCHEMA, self.catalog, "mixed-task-class")
        self.assertTrue(errors)

    def test_publication_request_requires_at_least_one_artifact(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["publication_requests"][0]["artifact_ids"] = []
        errors = validate_data(delivery, DELIVERY_SCHEMA, self.catalog, "empty-publication")
        self.assertTrue(errors)

    def test_delivery_2_2_requires_name_derived_publication_id(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["schema_version"] = "2.2.0"
        delivery["publication_requests"] = [delivery["publication_requests"][0]]
        delivery["publication_requests"][0]["publication_id"] = "jakalien-kaytto-ravintona"
        self.assertEqual(validate_data(delivery, DELIVERY_SCHEMA, self.catalog, "delivery-2.2"), [])
        delivery["publication_requests"][0].pop("publication_id")
        self.assertTrue(validate_data(delivery, DELIVERY_SCHEMA, self.catalog, "delivery-2.2-missing-publication-id"))
        delivery["publication_requests"][0]["publication_id"] = "Not a slug"
        self.assertTrue(validate_data(delivery, DELIVERY_SCHEMA, self.catalog, "delivery-2.2-invalid-publication-id"))

    def test_artifact_media_type_must_be_mime_type(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["artifacts"][0]["media_type"] = "json"
        errors = validate_data(delivery, DELIVERY_SCHEMA, self.catalog, "invalid-media-type")
        self.assertTrue(errors)

    def test_tracking_requires_period_but_production_does_not(self):
        tracking = self.example("delivery-tracking-v2-example.json")
        del tracking["class_result"]["period"]
        self.assertTrue(validate_data(tracking, DELIVERY_SCHEMA, self.catalog, "tracking-without-period"))
        production = self.example("delivery-production-v2-example.json")
        self.assertEqual(validate_data(production, DELIVERY_SCHEMA, self.catalog, "production-without-period"), [])

    def test_production_may_have_no_publications(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["publication_requests"] = []
        self.assertEqual(validate_data(delivery, DELIVERY_SCHEMA, self.catalog, "production-no-publications"), [])

    def test_one_artifact_can_be_reused_by_multiple_publications(self):
        delivery = self.example("delivery-production-v2-example.json")
        report_uses = [
            request for request in delivery["publication_requests"]
            if "research-report" in request["artifact_ids"]
        ]
        self.assertEqual(len(report_uses), 2)
        self.assertEqual(validate_delivery_references(delivery), [])

    def test_derived_artifact_must_reference_another_artifact_in_same_delivery(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["artifacts"][0]["derived_from"] = ["missing-artifact"]
        errors = validate_delivery_references(delivery)
        self.assertTrue(any("derived_from" in error and "missing_reference" in error for error in errors))
        delivery["artifacts"][0]["derived_from"] = ["research-dataset"]
        errors = validate_delivery_references(delivery)
        self.assertTrue(any("derived_from" in error and "self_reference" in error for error in errors))

    def test_publication_request_must_reference_existing_artifact(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["publication_requests"][0]["artifact_ids"].append("missing-artifact")
        errors = validate_delivery_references(delivery)
        self.assertTrue(any("missing_reference" in error for error in errors))

    def test_artifact_ids_and_paths_must_be_unique(self):
        delivery = self.example("delivery-production-v2-example.json")
        duplicate = copy.deepcopy(delivery["artifacts"][0])
        duplicate["artifact_id"] = delivery["artifacts"][1]["artifact_id"]
        delivery["artifacts"].append(duplicate)
        errors = validate_delivery_references(delivery)
        self.assertTrue(any("duplicate_reference" in error and "artifact_id" in error for error in errors))
        self.assertTrue(any("duplicate_reference" in error and "path" in error for error in errors))

    def test_artifact_manifest_uses_delivery_commit_as_its_content_snapshot(self):
        delivery = self.example("delivery-production-v2-example.json")
        run = self.example("run-production-v2-example.json")
        self.assertTrue(all("revision" not in artifact for artifact in delivery["artifacts"]))
        self.assertEqual(run["deliveries"][0]["revision"], "b" * 40)


    def test_delivery_timestamps_must_be_ordered(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["result"]["completed_at"] = delivery["result"]["started_at"]
        errors = validate_delivery_references(delivery)
        self.assertTrue(any("time_order" in error for error in errors))

    def test_delivery_cannot_supersede_itself(self):
        delivery = self.example("delivery-production-v2-example.json")
        delivery["supersedes_delivery_id"] = delivery["delivery_id"]
        errors = validate_delivery_references(delivery)
        self.assertTrue(any("self_reference" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
