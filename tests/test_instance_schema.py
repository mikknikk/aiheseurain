"""Testaa instanssin perustietojen JSON Schema -sopimusta ja validointia."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.validate_instance import validate_instance

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads(
    (ROOT / "schemas/definitions/instance.schema.json").read_text(encoding="utf-8")
)
VALID_INSTANCE = json.loads(
    (ROOT / "schemas/examples/instance-valid.json").read_text(encoding="utf-8")
)


class InstanceSchemaTests(unittest.TestCase):
    """Varmista pakolliset kentät, rajat, muodot ja tuntemattomien kenttien esto."""

    def setUp(self) -> None:
        self.instance = copy.deepcopy(VALID_INSTANCE)

    def assert_invalid(self, field: str, value: object) -> None:
        """Aseta kentälle virheellinen arvo ja varmista hylkäys."""
        self.instance[field] = value
        self.assertTrue(validate_instance(self.instance, SCHEMA), field)

    def test_schema_is_valid_draft_2020_12(self) -> None:
        Draft202012Validator.check_schema(SCHEMA)

    def test_example_is_valid(self) -> None:
        self.assertEqual(validate_instance(self.instance, SCHEMA), [])

    def test_every_required_field_is_required(self) -> None:
        for field in SCHEMA["required"]:
            with self.subTest(field=field):
                candidate = copy.deepcopy(self.instance)
                del candidate[field]
                self.assertTrue(validate_instance(candidate, SCHEMA))

    def test_unknown_fields_are_rejected(self) -> None:
        self.instance["unknown"] = "not allowed"
        self.assertTrue(validate_instance(self.instance, SCHEMA))

    def test_schema_version_must_match(self) -> None:
        self.assert_invalid("schema_version", "2.0.0")

    def test_instance_id_must_be_uuid_v4(self) -> None:
        self.assert_invalid("instance_id", "not-a-uuid")
        self.instance = copy.deepcopy(VALID_INSTANCE)
        self.assert_invalid("instance_id", "77cf6e4d-c78e-10b7-9031-c269aca1e1e0")

    def test_name_must_be_nonempty_and_bounded(self) -> None:
        self.assert_invalid("name", "   ")
        self.instance = copy.deepcopy(VALID_INSTANCE)
        self.assert_invalid("name", "x" * 101)

    def test_repository_must_be_owner_and_repository(self) -> None:
        self.assert_invalid("repository", "not-a-repository")
        self.instance = copy.deepcopy(VALID_INSTANCE)
        self.assert_invalid("repository", "-owner/repo")

    def test_timezone_must_be_a_real_iana_zone(self) -> None:
        self.assert_invalid("timezone", "Mars/Olympus")
        self.instance = copy.deepcopy(VALID_INSTANCE)
        self.assert_invalid("timezone", "")

    def test_visibility_has_only_github_values(self) -> None:
        self.assert_invalid("visibility", "listed")

    def test_all_github_visibility_values_are_structurally_valid(self) -> None:
        # Näkyvyyden todellinen vastaavuus tarkistetaan GitHub API:sta
        # käynnistysvaiheessa, ei pelkän JSON Scheman avulla.
        for visibility in ("public", "private", "internal"):
            with self.subTest(visibility=visibility):
                self.instance["visibility"] = visibility
                self.assertEqual(validate_instance(self.instance, SCHEMA), [])

    def test_queue_policy_requires_fairness_and_atomic_write(self) -> None:
        self.instance["queue_policy"] = {"fairness": {"max_consecutive_same_class": 2}}
        self.assertTrue(validate_instance(self.instance, SCHEMA))
        self.instance = copy.deepcopy(VALID_INSTANCE)
        self.instance["queue_policy"]["atomic_write"]["max_conflict_retries"] = 0
        self.assertTrue(validate_instance(self.instance, SCHEMA))

    def test_invalid_example_is_rejected(self) -> None:
        example = json.loads(
            (ROOT / "schemas/examples/instance-invalid-unknown-field.json")
            .read_text(encoding="utf-8")
        )
        self.assertTrue(validate_instance(example, SCHEMA))


if __name__ == "__main__":
    unittest.main()
