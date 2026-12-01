"""Tarkista ohjelmistorepon uudelleenkäytettävän instanssityönkulun rajapinta."""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = ROOT / ".github/workflows/instance-start.yml"


class ReusableWorkflowTests(unittest.TestCase):
    """Varmista kutsurajapinnan, oikeuksien ja revisioviittausten turvallisuus."""

    @classmethod
    def setUpClass(cls) -> None:
        # BaseLoader säilyttää avaimen "on" merkkijonona eikä tulkitse sitä
        # YAML 1.1 -säännön mukaisesti totuusarvoksi.
        cls.workflow = yaml.load(
            WORKFLOW_PATH.read_text(encoding="utf-8"),
            Loader=yaml.BaseLoader,
        )

    def test_only_workflow_call_is_exposed(self) -> None:
        self.assertEqual(list(self.workflow["on"]), ["workflow_call"])

    def test_software_revision_is_required_input(self) -> None:
        definition = self.workflow["on"]["workflow_call"]["inputs"]["software_revision"]
        self.assertEqual(definition["required"], "true")
        self.assertEqual(definition["type"], "string")

    def test_permissions_are_read_only(self) -> None:
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})
        self.assertEqual(
            self.workflow["jobs"]["validate"]["permissions"],
            {"contents": "read"},
        )

    def test_instance_is_checked_out_at_callers_commit(self) -> None:
        steps = self.workflow["jobs"]["validate"]["steps"]
        checkout = next(step for step in steps if step.get("name") == "Hae kutsuva instanssirevisio")
        self.assertEqual(checkout["with"]["ref"], "${{ github.sha }}")
        self.assertEqual(checkout["with"]["repository"], "${{ github.repository }}")

    def test_software_is_checked_out_at_explicit_revision(self) -> None:
        steps = self.workflow["jobs"]["validate"]["steps"]
        checkout = next(step for step in steps if step.get("name") == "Hae ohjelmiston kiinnitetty revisio")
        self.assertEqual(checkout["with"]["repository"], "mikknikk/aiheseurain")
        self.assertEqual(checkout["with"]["ref"], "${{ inputs.software_revision }}")

    def test_workflow_uses_no_moving_software_reference(self) -> None:
        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertNotIn("ref: main", content)
        self.assertNotIn("ref: master", content)
        self.assertIn("persist-credentials: false", content)

    def test_validation_checks_repository_and_visibility(self) -> None:
        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("--expected-repository", content)
        self.assertIn("--check-github", content)
        self.assertIn("GITHUB_TOKEN", content)

    def test_canonical_task_is_validated_before_functional_checks(self) -> None:
        content = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("data/tehtava.json", content)
        self.assertIn("schemas/task/task-request.schema.json", content)
        self.assertIn("Validoi aktiivinen tehtäväpyyntö ennen sen tarjoamista", content)

    def test_revision_format_is_checked_before_checkout(self) -> None:
        steps = self.workflow["jobs"]["validate"]["steps"]
        names = [step.get("name") for step in steps]
        self.assertLess(
            names.index("Tarkista ohjelmistorevision SHA-muoto"),
            names.index("Hae ohjelmiston kiinnitetty revisio"),
        )


if __name__ == "__main__":
    unittest.main()
