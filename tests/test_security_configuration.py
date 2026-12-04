"""Tests for dependency and GitHub Actions security configuration checks."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.check_security_configuration import (
    SecurityConfigurationError,
    check_requirements,
    check_workflows,
    dependency_manifests,
)


class SecurityConfigurationTests(unittest.TestCase):
    def test_exactly_pinned_requirements_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "requirements.txt"
            path.write_text("# pinned\njsonschema==4.23.0\nPyYAML==6.0.2\n", encoding="utf-8")
            self.assertEqual(check_requirements(path), [])

    def test_unpinned_requirement_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "requirements.txt"
            path.write_text("requests>=2.0\n", encoding="utf-8")
            self.assertEqual(check_requirements(path), ["requirements.txt:1:requirement_not_exactly_pinned"])

    def test_unrecognised_dependency_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
            with self.assertRaises(SecurityConfigurationError):
                dependency_manifests(Path(temp))

    def test_all_current_software_workflows_pass(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(check_workflows(root), [])

    def test_unpinned_action_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workflow_dir = root / ".github" / "workflows"
            workflow_dir.mkdir(parents=True)
            (workflow_dir / "test.yml").write_text(
                "name: test\non:\n  workflow_dispatch:\npermissions:\n  contents: read\njobs:\n"
                "  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v6\n",
                encoding="utf-8",
            )
            self.assertTrue(any("not_sha_pinned" in error for error in check_workflows(root)))

    def test_internal_reusable_workflow_may_follow_main(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workflow_dir = root / ".github" / "workflows"
            workflow_dir.mkdir(parents=True)
            (workflow_dir / "test.yml").write_text(
                "name: test\non:\n  workflow_dispatch:\npermissions:\n  contents: read\njobs:\n"
                "  call:\n    uses: mikknikk/aiheseurain/.github/workflows/instance-start.yml@main\n"
                "    permissions:\n      contents: read\n",
                encoding="utf-8",
            )
            self.assertEqual(check_workflows(root), [])

    def test_external_reusable_workflow_must_remain_sha_pinned(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workflow_dir = root / ".github" / "workflows"
            workflow_dir.mkdir(parents=True)
            (workflow_dir / "test.yml").write_text(
                "name: test\non:\n  workflow_dispatch:\npermissions:\n  contents: read\njobs:\n"
                "  call:\n    uses: other-org/project/.github/workflows/build.yml@main\n"
                "    permissions:\n      contents: read\n",
                encoding="utf-8",
            )
            self.assertTrue(any("not_sha_pinned" in error for error in check_workflows(root)))

    def test_workflow_write_permission_requires_job_scopes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workflow_dir = root / ".github" / "workflows"
            workflow_dir.mkdir(parents=True)
            (workflow_dir / "test.yml").write_text(
                "name: test\non:\n  workflow_dispatch:\npermissions:\n  contents: write\njobs:\n"
                "  test:\n    runs-on: ubuntu-latest\n    steps: []\n",
                encoding="utf-8",
            )
            self.assertTrue(any("workflow_write_requires_job_permission_map" in error for error in check_workflows(root)))

    def test_write_all_permissions_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workflow_dir = root / ".github" / "workflows"
            workflow_dir.mkdir(parents=True)
            (workflow_dir / "test.yml").write_text(
                "name: test\non:\n  workflow_dispatch:\npermissions: write-all\njobs:\n"
                "  test:\n    runs-on: ubuntu-latest\n    steps: []\n",
                encoding="utf-8",
            )
            self.assertTrue(any("explicit_permission_map_required" in error for error in check_workflows(root)))


if __name__ == "__main__":
    unittest.main()
