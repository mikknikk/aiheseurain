"""V2-toimitusmanifestin tavuntarkan viimeistelyn regressiotestit."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.finalize_delivery_manifest import ManifestError, finalize_manifest


class FinalizeDeliveryManifestTests(unittest.TestCase):
    def fixture(self, root: Path, content: bytes = "jäkälä 🌿\n".encode("utf-8")):
        delivery_id = "123e4567-e89b-42d3-a456-426614174000"
        package = root / "deliveries" / delivery_id
        artifacts = package / "artifacts"
        artifacts.mkdir(parents=True)
        artifact_path = artifacts / "report.txt"
        artifact_path.write_bytes(content)
        manifest_path = package / "delivery.json"
        manifest = {
            "delivery_id": delivery_id,
            "artifacts": [{
                "artifact_id": "report",
                "repository": "instance",
                "path": f"deliveries/{delivery_id}/artifacts/report.txt",
                "sha256": "0" * 64,
                "size_bytes": 1,
            }],
        }
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return manifest_path, artifact_path, manifest

    def test_finalizes_from_exact_multibyte_file_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, artifact_path, manifest = self.fixture(root)
            result = finalize_manifest(root, manifest_path.relative_to(root).as_posix())
            updated = json.loads(manifest_path.read_text(encoding="utf-8"))
            content = artifact_path.read_bytes()
            self.assertEqual(updated["artifacts"][0]["size_bytes"], len(content))
            self.assertEqual(updated["artifacts"][0]["sha256"], hashlib.sha256(content).hexdigest())
            self.assertTrue(result["artifacts"][0]["updated"])

    def test_check_mode_verifies_without_mutating_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, _, _ = self.fixture(root)
            finalize_manifest(root, manifest_path.relative_to(root).as_posix())
            before = manifest_path.read_bytes()
            result = finalize_manifest(root, manifest_path.relative_to(root).as_posix(), check_only=True)
            self.assertTrue(result["check_only"])
            self.assertEqual(manifest_path.read_bytes(), before)

    def test_check_mode_rejects_incorrect_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, _, _ = self.fixture(root)
            with self.assertRaisesRegex(ManifestError, "artifact_integrity_mismatch"):
                finalize_manifest(root, manifest_path.relative_to(root).as_posix(), check_only=True)

    def test_rejects_artifact_path_outside_delivery_package(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, _, manifest = self.fixture(root)
            manifest["artifacts"][0]["path"] = "public/report.txt"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ManifestError, "artifact_outside_delivery"):
                finalize_manifest(root, manifest_path.relative_to(root).as_posix())

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, _, manifest = self.fixture(root)
            manifest["artifacts"][0]["path"] = (
                f"deliveries/{manifest['delivery_id']}/artifacts/../../outside.txt"
            )
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ManifestError, "path_traversal"):
                finalize_manifest(root, manifest_path.relative_to(root).as_posix())

    def test_rejects_symlink_artifact(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, artifact_path, _ = self.fixture(root)
            external = root / "external.txt"
            external.write_bytes(b"not part of delivery")
            artifact_path.unlink()
            artifact_path.symlink_to(external)
            with self.assertRaisesRegex(ManifestError, "symlink_not_allowed"):
                finalize_manifest(root, manifest_path.relative_to(root).as_posix())

    def test_rejects_duplicate_artifact_ids_and_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, _, manifest = self.fixture(root)
            manifest["artifacts"].append(dict(manifest["artifacts"][0]))
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ManifestError, "invalid_or_duplicate_artifact_id"):
                finalize_manifest(root, manifest_path.relative_to(root).as_posix())


    def test_rejects_duplicate_artifact_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path, _, manifest = self.fixture(root)
            duplicate = dict(manifest["artifacts"][0])
            duplicate["artifact_id"] = "report-copy"
            manifest["artifacts"].append(duplicate)
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ManifestError, "duplicate_artifact_path"):
                finalize_manifest(root, manifest_path.relative_to(root).as_posix())


if __name__ == "__main__":
    unittest.main()
