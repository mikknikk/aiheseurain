"""Testaa keskitetyn ohjelmistorevision kiinnitystarkistuksen hyväksytyt ja hylätyt tapaukset."""

from __future__ import annotations

import copy
import unittest

from scripts.validate_software_pin import validate_software_pin

SOFTWARE_SHA = "de00c76c2e7c51a1689b161594aa221a745a7dbf"
VALID_CONFIG = {
    "schema_version": "1.0.0",
    "software_repository": "mikknikk/aiheseurain",
    "software_revision": SOFTWARE_SHA,
    "update_policy": "manual",
}
VALID_WORKFLOW = f"""
jobs:
  start:
    uses: mikknikk/aiheseurain/.github/workflows/instance-start.yml@{SOFTWARE_SHA}
    with:
      software_revision: {SOFTWARE_SHA}
    permissions:
      contents: read
"""


VALID_QUEUE_WORKFLOW = f"""
on:
  workflow_dispatch:

permissions:
  contents: write

concurrency:
  group: aiheseurain-queue-${{ github.repository }}
  cancel-in-progress: false

jobs:
  queue:
    uses: mikknikk/aiheseurain/.github/workflows/queue-instance.yml@{SOFTWARE_SHA}
    permissions:
      contents: write
    with:
      software_revision: {SOFTWARE_SHA}
"""

VALID_ADDITIONAL_WORKFLOWS = {
    "Pages-julkaisutyönkulku": (
        f"jobs:\n  publish:\n    uses: mikknikk/aiheseurain/.github/workflows/publish-pages-instance.yml@{SOFTWARE_SHA}\n    with:\n      software_revision: {SOFTWARE_SHA}\n",
        ".github/workflows/publish-pages-instance.yml",
    ),
    "Tietoturva-auditoinnin työnkulku": (
        f"jobs:\n  audit:\n    uses: mikknikk/aiheseurain/.github/workflows/security-audit-instance.yml@{SOFTWARE_SHA}\n    with:\n      software_revision: {SOFTWARE_SHA}\n",
        ".github/workflows/security-audit-instance.yml",
    ),
    "Vastaanottotyönkulku": (
        f"jobs:\n  receive:\n    uses: mikknikk/aiheseurain/.github/workflows/receive-v2-instance.yml@{SOFTWARE_SHA}\n    with:\n      software_revision: {SOFTWARE_SHA}\n",
        ".github/workflows/receive-v2-instance.yml",
    ),
    "V2-orkestrointityönkulku": (
        f"jobs:\n  cycle:\n    uses: mikknikk/aiheseurain/.github/workflows/orchestrate-v2-instance.yml@{SOFTWARE_SHA}\n    with:\n      software_revision: {SOFTWARE_SHA}\n",
        ".github/workflows/orchestrate-v2-instance.yml",
    ),
}


class SoftwarePinTests(unittest.TestCase):
    """Varmista SHA:n, repositorion, työnkulun ja kutsutun revision vastaavuus."""

    def test_valid_configuration_and_workflow(self) -> None:
        self.assertEqual(
            validate_software_pin(VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA), []
        )

    def test_missing_configuration_field_is_rejected(self) -> None:
        config = copy.deepcopy(VALID_CONFIG)
        del config["software_revision"]
        self.assertTrue(validate_software_pin(config, VALID_WORKFLOW, SOFTWARE_SHA))

    def test_unknown_configuration_field_is_rejected(self) -> None:
        config = {**VALID_CONFIG, "extra": "not allowed"}
        self.assertTrue(validate_software_pin(config, VALID_WORKFLOW, SOFTWARE_SHA))

    def test_invalid_sha_length_is_rejected(self) -> None:
        config = {**VALID_CONFIG, "software_revision": "abc123"}
        self.assertTrue(validate_software_pin(config, VALID_WORKFLOW, SOFTWARE_SHA))

    def test_non_hexadecimal_sha_is_rejected(self) -> None:
        config = {**VALID_CONFIG, "software_revision": "z" * 40}
        self.assertTrue(validate_software_pin(config, VALID_WORKFLOW, SOFTWARE_SHA))

    def test_uppercase_sha_is_rejected(self) -> None:
        config = {**VALID_CONFIG, "software_revision": "A" * 40}
        self.assertTrue(validate_software_pin(config, VALID_WORKFLOW, SOFTWARE_SHA))

    def test_wrong_software_repository_is_rejected(self) -> None:
        config = {**VALID_CONFIG, "software_repository": "other/software"}
        self.assertTrue(validate_software_pin(config, VALID_WORKFLOW, SOFTWARE_SHA))

    def test_wrong_update_policy_is_rejected(self) -> None:
        config = {**VALID_CONFIG, "update_policy": "automatic"}
        self.assertTrue(validate_software_pin(config, VALID_WORKFLOW, SOFTWARE_SHA))

    def test_uses_sha_mismatch_is_rejected(self) -> None:
        workflow = VALID_WORKFLOW.replace(SOFTWARE_SHA, "a" * 40, 1)
        self.assertTrue(validate_software_pin(VALID_CONFIG, workflow, SOFTWARE_SHA))

    def test_wrong_repository_in_uses_is_rejected(self) -> None:
        workflow = VALID_WORKFLOW.replace(
            "mikknikk/aiheseurain/", "someone/else/", 1
        )
        self.assertTrue(validate_software_pin(VALID_CONFIG, workflow, SOFTWARE_SHA))

    def test_wrong_workflow_path_is_rejected(self) -> None:
        workflow = VALID_WORKFLOW.replace(
            ".github/workflows/instance-start.yml",
            ".github/workflows/other.yml",
        )
        self.assertTrue(validate_software_pin(VALID_CONFIG, workflow, SOFTWARE_SHA))

    def test_call_input_mismatch_is_rejected(self) -> None:
        workflow = VALID_WORKFLOW.replace(
            f"software_revision: {SOFTWARE_SHA}",
            f"software_revision: {'b' * 40}",
        )
        self.assertTrue(validate_software_pin(VALID_CONFIG, workflow, SOFTWARE_SHA))

    def test_missing_call_input_is_rejected(self) -> None:
        workflow = VALID_WORKFLOW.replace(
            f"      software_revision: {SOFTWARE_SHA}\n", ""
        )
        self.assertTrue(validate_software_pin(VALID_CONFIG, workflow, SOFTWARE_SHA))

    def test_valid_queue_workflow_pin_is_accepted(self) -> None:
        self.assertEqual(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, VALID_QUEUE_WORKFLOW
            ),
            [],
        )

    def test_queue_workflow_dispatch_without_schedule_is_accepted(self) -> None:
        workflow = VALID_QUEUE_WORKFLOW.replace('  schedule:\n    - cron: "*/15 * * * *"\n', "")
        self.assertEqual(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, workflow
            ),
            [],
        )

    def test_queue_workflow_rejects_github_actions_schedule(self) -> None:
        workflow = VALID_QUEUE_WORKFLOW.replace(
            "  workflow_dispatch:\\n", '  workflow_dispatch:\\n  schedule:\\n    - cron: "*/15 * * * *"\\n'
        )
        self.assertTrue(
            any(
                "schedule-triggeriä" in error
                for error in validate_software_pin(
                    VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, workflow
                )
            )
        )

    def test_queue_workflow_requires_workflow_dispatch(self) -> None:
        workflow = VALID_QUEUE_WORKFLOW.replace("workflow_dispatch:", "manual_dispatch:")
        self.assertTrue(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, workflow
            )
        )

    def test_queue_workflow_yaml_must_parse(self) -> None:
        workflow = VALID_QUEUE_WORKFLOW + "invalid: [yaml"
        self.assertTrue(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, workflow
            )
        )

    def test_queue_workflow_requires_non_cancelling_concurrency(self) -> None:
        workflow = VALID_QUEUE_WORKFLOW.replace("cancel-in-progress: false", "cancel-in-progress: true")
        self.assertTrue(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, workflow
            )
        )

    def test_queue_workflow_requires_a_concurrency_group(self) -> None:
        workflow = VALID_QUEUE_WORKFLOW.replace("concurrency:", "concurrency_removed:")
        self.assertTrue(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, workflow
            )
        )

    def test_queue_workflow_sha_mismatch_is_rejected(self) -> None:
        workflow = VALID_QUEUE_WORKFLOW.replace(SOFTWARE_SHA, "c" * 40, 1)
        self.assertTrue(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, workflow
            )
        )

    def test_queue_workflow_call_input_mismatch_is_rejected(self) -> None:
        workflow = VALID_QUEUE_WORKFLOW.replace(
            f"software_revision: {SOFTWARE_SHA}",
            f"software_revision: {'d' * 40}",
        )
        self.assertTrue(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA, workflow
            )
        )

    def test_all_four_additional_workflow_pins_are_accepted(self) -> None:
        self.assertEqual(
            validate_software_pin(
                VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA,
                VALID_QUEUE_WORKFLOW, VALID_ADDITIONAL_WORKFLOWS,
            ),
            [],
        )

    def test_stale_security_workflow_pin_is_rejected(self) -> None:
        additional = copy.deepcopy(VALID_ADDITIONAL_WORKFLOWS)
        text, path = additional["Tietoturva-auditoinnin työnkulku"]
        additional["Tietoturva-auditoinnin työnkulku"] = (
            text.replace(SOFTWARE_SHA, "f" * 40, 1), path
        )
        errors = validate_software_pin(
            VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA,
            VALID_QUEUE_WORKFLOW, additional,
        )
        self.assertTrue(any("Tietoturva-auditoinnin työnkulku" in error for error in errors))

    def test_missing_receive_workflow_call_input_is_rejected(self) -> None:
        additional = copy.deepcopy(VALID_ADDITIONAL_WORKFLOWS)
        text, path = additional["Vastaanottotyönkulku"]
        additional["Vastaanottotyönkulku"] = (
            text.replace(f"      software_revision: {SOFTWARE_SHA}", ""), path
        )
        errors = validate_software_pin(
            VALID_CONFIG, VALID_WORKFLOW, SOFTWARE_SHA,
            VALID_QUEUE_WORKFLOW, additional,
        )
        self.assertTrue(any("Vastaanottotyönkulku" in error for error in errors))

    def test_running_workflow_revision_mismatch_is_rejected(self) -> None:
        self.assertTrue(
            validate_software_pin(VALID_CONFIG, VALID_WORKFLOW, "a" * 40)
        )


if __name__ == "__main__":
    unittest.main()
