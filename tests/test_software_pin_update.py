"""Testaa instanssirepon ohjelmistorevision kaikkien kiinnitysten yhteispäivitys."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import yaml
from pathlib import Path

from scripts.update_instance_software_pin import build_updated_contents, update_instance_pins

OLD_SHA = "cd610343f3b111a53512c79fcc70b20c92d5c01f"
NEW_SHA = "0123456789abcdef0123456789abcdef01234567"

CONFIG = json.dumps({
    "schema_version": "1.0.0",
    "software_repository": "mikknikk/aiheseurain",
    "software_revision": OLD_SHA,
    "update_policy": "manual",
}, indent=2) + "\n"

START = f"""name: Start Aiheseurain instance

on:
  workflow_dispatch:

jobs:
  start:
    uses: mikknikk/aiheseurain/.github/workflows/instance-start.yml@{OLD_SHA}
    with:
      software_revision: {OLD_SHA}
    permissions:
      contents: read
"""

QUEUE = f"""name: Check Aiheseurain task queue

on:
  workflow_dispatch:

permissions:
  contents: write

concurrency:
  group: aiheseurain-queue-instance
  cancel-in-progress: false

jobs:
  queue:
    uses: mikknikk/aiheseurain/.github/workflows/queue-instance.yml@{OLD_SHA}
    with:
      software_revision: {OLD_SHA}
    permissions:
      contents: write
"""


class SoftwarePinUpdateTests(unittest.TestCase):
    """Varmista onnistunut yhteispäivitys ja kaikkien epäjohdonmukaisuuksien hylkäys."""

    def test_all_three_files_are_updated_to_the_selected_sha(self) -> None:
        updated = build_updated_contents(CONFIG, START, QUEUE, NEW_SHA)
        config = json.loads(updated["config/software.json"])
        self.assertEqual(config["software_revision"], NEW_SHA)
        self.assertIn(f"instance-start.yml@{NEW_SHA}", updated[".github/workflows/start-instance.yml"])
        self.assertIn(f"software_revision: {NEW_SHA}", updated[".github/workflows/start-instance.yml"])
        self.assertIn(f"queue-instance.yml@{NEW_SHA}", updated[".github/workflows/queue-check.yml"])
        self.assertIn(f"software_revision: {NEW_SHA}", updated[".github/workflows/queue-check.yml"])
        self.assertNotIn(OLD_SHA, "".join(updated.values()))

    def test_invalid_new_sha_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "40-merkkinen"):
            build_updated_contents(CONFIG, START, QUEUE, "not-a-sha")

    def test_stale_start_workflow_reference_is_rejected(self) -> None:
        stale = START.replace(OLD_SHA, "a" * 40, 1)
        with self.assertRaisesRegex(ValueError, "nykyistä arvoa"):
            build_updated_contents(CONFIG, stale, QUEUE, NEW_SHA)

    def test_stale_queue_workflow_reference_is_rejected(self) -> None:
        stale = QUEUE.replace(OLD_SHA, "b" * 40, 1)
        with self.assertRaisesRegex(ValueError, "nykyistä arvoa"):
            build_updated_contents(CONFIG, START, stale, NEW_SHA)

    def test_missing_start_reference_is_rejected(self) -> None:
        missing = START.replace("instance-start.yml@" + OLD_SHA, "other.yml@" + OLD_SHA)
        with self.assertRaisesRegex(ValueError, "täsmälleen yhtä"):
            build_updated_contents(CONFIG, missing, QUEUE, NEW_SHA)

    def test_missing_queue_input_is_rejected(self) -> None:
        missing = QUEUE.replace(f"      software_revision: {OLD_SHA}\n", "")
        with self.assertRaisesRegex(ValueError, "täsmälleen yhtä"):
            build_updated_contents(CONFIG, START, missing, NEW_SHA)

    def test_invalid_config_json_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "JSON"):
            build_updated_contents("{", START, QUEUE, NEW_SHA)

    def test_all_files_are_written_as_one_working_tree_change(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "config").mkdir()
            (root / ".github/workflows").mkdir(parents=True)
            (root / "config/software.json").write_text(CONFIG, encoding="utf-8")
            (root / ".github/workflows/start-instance.yml").write_text(START, encoding="utf-8")
            (root / ".github/workflows/queue-check.yml").write_text(QUEUE, encoding="utf-8")

            changed = update_instance_pins(root, NEW_SHA)

            self.assertEqual(len(changed), 3)
            self.assertEqual(json.loads((root / "config/software.json").read_text())["software_revision"], NEW_SHA)

    def test_repeating_same_revision_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "config").mkdir()
            (root / ".github/workflows").mkdir(parents=True)
            (root / "config/software.json").write_text(CONFIG, encoding="utf-8")
            (root / ".github/workflows/start-instance.yml").write_text(START, encoding="utf-8")
            (root / ".github/workflows/queue-check.yml").write_text(QUEUE, encoding="utf-8")

            first = update_instance_pins(root, NEW_SHA)
            second = update_instance_pins(root, NEW_SHA)

            self.assertEqual(len(first), 3)
            self.assertEqual(second, [])


    def test_reusable_workflow_validates_instance_before_single_commit(self) -> None:
        workflow_path = Path(".github/workflows/update-instance-software-pin.yml")
        document = yaml.load(workflow_path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        self.assertIn("workflow_call", document["on"])
        job = document["jobs"]["update"]
        self.assertEqual(job["permissions"]["contents"], "write")
        step_names = [step["name"] for step in job["steps"]]
        self.assertIn("Testaa päivitysskripti", step_names)
        self.assertIn("Validoi instanssin perustiedot", step_names)
        self.assertIn("Validoi instanssin määritykset ja manuaalipyynnöt", step_names)
        self.assertIn("Tarkista tehtävän ja ajohistorian tietosopimukset", step_names)
        self.assertIn("Tallenna kaikki kiinnitykset yhdessä commitissa", step_names)
        push_step = next(step for step in job["steps"] if step["name"] == "Tallenna kaikki kiinnitykset yhdessä commitissa")
        self.assertIn("git push origin HEAD:main", push_step["run"])

    def test_updater_script_can_be_invoked_directly(self) -> None:
        repository_root = Path(__file__).resolve().parents[1]
        script = repository_root / "scripts/update_instance_software_pin.py"
        result = subprocess.run(
            [sys.executable, str(script), "--help"],
            cwd=repository_root,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--new-revision", result.stdout)

if __name__ == "__main__":
    unittest.main()
