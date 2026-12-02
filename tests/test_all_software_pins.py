"""Testaa kaikkien instanssin ohjelmistorevision viittausten synkronointi."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.update_all_instance_software_pins import build_all_updates, update_all_pins

OLD = "dbc2dcee0fed32628b8c1eb3f93efa1267c77ce7"
NEW = "c8862971ad4103ba6ae1c9eb72faae09068e6f27"


def fixture(root: Path) -> None:
    (root / "config").mkdir()
    (root / ".github/workflows").mkdir(parents=True)
    (root / "config/software.json").write_text(json.dumps({
        "schema_version": "1.0.0",
        "software_repository": "mikknikk/aiheseurain",
        "software_revision": OLD,
        "update_policy": "manual",
    }, indent=2) + "\n", encoding="utf-8")
    workflows = {
        "start-instance.yml": f"uses: mikknikk/aiheseurain/.github/workflows/instance-start.yml@{OLD}\nwith:\n  software_revision: {OLD}\n",
        "queue-check.yml": f"""on:
  workflow_dispatch:
permissions:
  contents: write
concurrency:
  group: instance-queue
  cancel-in-progress: false
jobs:
  queue:
    uses: mikknikk/aiheseurain/.github/workflows/queue-instance.yml@{OLD}
    with:
      software_revision: {OLD}
    permissions:
      contents: write
""",
        "publish-pages.yml": f"uses: mikknikk/aiheseurain/.github/workflows/publish-pages-instance.yml@{OLD}\nwith:\n  software_revision: {OLD}\n",
        "security-audit.yml": f"uses: mikknikk/aiheseurain/.github/workflows/security-audit-instance.yml@{OLD}\nwith:\n  software_revision: {OLD}\n",
        "receive-v2.yml": f"on:\n  workflow_dispatch:\npermissions:\n  contents: write\njobs:\n  receive:\n    uses: mikknikk/aiheseurain/.github/workflows/receive-v2-instance.yml@{OLD}\n    with:\n      software_revision: {OLD}\n    permissions:\n      contents: write\n",
        "orchestrate-v2.yml": f"on:\n  workflow_dispatch:\npermissions:\n  contents: write\njobs:\n  cycle:\n    uses: mikknikk/aiheseurain/.github/workflows/orchestrate-v2-instance.yml@{OLD}\n    with:\n      software_revision: {OLD}\n    permissions:\n      contents: write\n",
    }
    for name, value in workflows.items():
        (root / ".github/workflows" / name).write_text(value, encoding="utf-8")


class AllSoftwarePinsTests(unittest.TestCase):
    def test_all_seven_files_update_from_one_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            updated = build_all_updates(root, NEW)
            self.assertEqual(len(updated), 7)
            self.assertEqual(json.loads(updated["config/software.json"])["software_revision"], NEW)
            for path, content in updated.items():
                self.assertNotIn(OLD, content, path)
                self.assertIn(NEW, content, path)

    def test_stale_pages_pin_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            path = root / ".github/workflows/publish-pages.yml"
            path.write_text(path.read_text().replace(OLD, "a" * 40, 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ei vastaa"):
                build_all_updates(root, NEW)

    def test_missing_audit_workflow_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            (root / ".github/workflows/security-audit.yml").unlink()
            with self.assertRaisesRegex(ValueError, "puuttuu"):
                build_all_updates(root, NEW)

    def test_stale_receiver_pin_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            path = root / ".github/workflows/receive-v2.yml"
            path.write_text(path.read_text().replace(OLD, "a" * 40, 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ei vastaa"):
                build_all_updates(root, NEW)

    def test_missing_receiver_workflow_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            (root / ".github/workflows/receive-v2.yml").unlink()
            with self.assertRaisesRegex(ValueError, "puuttuu"):
                build_all_updates(root, NEW)

    def test_stale_orchestrator_pin_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            path = root / ".github/workflows/orchestrate-v2.yml"
            path.write_text(path.read_text().replace(OLD, "a" * 40, 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ei vastaa"):
                build_all_updates(root, NEW)

    def test_missing_orchestrator_workflow_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            (root / ".github/workflows/orchestrate-v2.yml").unlink()
            with self.assertRaisesRegex(ValueError, "puuttuu"):
                build_all_updates(root, NEW)

    def test_update_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            self.assertEqual(len(update_all_pins(root, NEW)), 7)
            self.assertEqual(update_all_pins(root, NEW), [])


if __name__ == "__main__":
    unittest.main()
