"""Laske V2-toimitusmanifestin artefaktikoot ja SHA-256-tiivisteet tiedostoista.

Suorita vasta, kun kaikki artefaktit ovat lopullisia:
python scripts/finalize_delivery_manifest.py --root . --manifest deliveries/<id>/delivery.json
Tarkistustila ei muuta tiedostoja:
python scripts/finalize_delivery_manifest.py --root . --manifest deliveries/<id>/delivery.json --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any


class ManifestError(ValueError):
    """Manifesti tai artefaktipolku ei ole turvallinen."""


def _safe_file(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or "\\" in relative or "\x00" in relative:
        raise ManifestError("invalid_relative_path")
    pure = PurePosixPath(relative)
    if pure.is_absolute() or any(part in ("", ".", "..") for part in relative.split("/")):
        raise ManifestError("path_traversal")
    current = root
    for part in pure.parts:
        current = current / part
        try:
            mode = current.lstat().st_mode
        except FileNotFoundError as error:
            raise ManifestError(f"missing_file:{relative}") from error
        if stat.S_ISLNK(mode):
            raise ManifestError(f"symlink_not_allowed:{relative}")
    resolved = current.resolve(strict=True)
    if resolved != root and root not in resolved.parents:
        raise ManifestError(f"path_escape:{relative}")
    if not stat.S_ISREG(resolved.stat().st_mode):
        raise ManifestError(f"not_regular_file:{relative}")
    return resolved


def finalize_manifest(root: Path, manifest_relative: str, *, check_only: bool = False) -> dict[str, Any]:
    root = root.resolve(strict=True)
    manifest_path = _safe_file(root, manifest_relative)
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ManifestError("invalid_manifest_json") from error
    if not isinstance(manifest, dict):
        raise ManifestError("manifest_must_be_object")
    delivery_id = manifest.get("delivery_id")
    if not isinstance(delivery_id, str) or not delivery_id:
        raise ManifestError("missing_delivery_id")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list):
        raise ManifestError("artifacts_must_be_array")

    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    changes: list[dict[str, Any]] = []
    for index, artifact in enumerate(artifacts):
        if not isinstance(artifact, dict):
            raise ManifestError(f"artifact_not_object:{index}")
        artifact_id = artifact.get("artifact_id")
        if not isinstance(artifact_id, str) or not artifact_id or artifact_id in seen_ids:
            raise ManifestError(f"invalid_or_duplicate_artifact_id:{index}")
        seen_ids.add(artifact_id)
        if artifact.get("repository") != "instance":
            raise ManifestError(f"unsupported_repository:{index}")
        relative = artifact.get("path")
        expected_prefix = f"deliveries/{delivery_id}/artifacts/"
        if not isinstance(relative, str) or not relative.startswith(expected_prefix):
            raise ManifestError(f"artifact_outside_delivery:{index}")
        if relative in seen_paths:
            raise ManifestError(f"duplicate_artifact_path:{index}")
        seen_paths.add(relative)
        path = _safe_file(root, relative)
        content = path.read_bytes()
        actual_size = len(content)
        actual_sha256 = hashlib.sha256(content).hexdigest()
        previous_size = artifact.get("size_bytes")
        previous_sha256 = artifact.get("sha256")
        changed = previous_size != actual_size or previous_sha256 != actual_sha256
        changes.append({
            "artifact_id": artifact_id,
            "path": relative,
            "size_bytes": actual_size,
            "sha256": actual_sha256,
            "updated": changed,
        })
        if not check_only:
            artifact["size_bytes"] = actual_size
            artifact["sha256"] = actual_sha256
        elif changed:
            raise ManifestError(f"artifact_integrity_mismatch:{relative}")

    if not check_only and any(item["updated"] for item in changes):
        serialized = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        fd, temporary_name = tempfile.mkstemp(prefix=".delivery-manifest-", dir=manifest_path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(serialized)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary_name, manifest_path)
        finally:
            if os.path.exists(temporary_name):
                os.unlink(temporary_name)
    return {"manifest": manifest_relative, "check_only": check_only, "artifacts": changes}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Repository/inbox checkout root")
    parser.add_argument("--manifest", required=True, help="Manifest path relative to --root")
    parser.add_argument("--check", action="store_true", help="Verify only; do not rewrite manifest")
    args = parser.parse_args()
    try:
        result = finalize_manifest(args.root, args.manifest, check_only=args.check)
    except (OSError, ManifestError) as error:
        parser.exit(1, f"ERROR: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
