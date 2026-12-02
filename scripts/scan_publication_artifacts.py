"""Fail-closed scan of the exact bytes staged for public publication or Pages."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.scan_public_repository import _scan_blob


class PublicationArtifactScanError(ValueError):
    """The final publication bytes cannot pass the A16 gate."""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_path(value: Any) -> str:
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        raise PublicationArtifactScanError("invalid_artifact_path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in value.split("/")):
        raise PublicationArtifactScanError("unsafe_artifact_path")
    if path.suffix.lower() not in {".html", ".htm", ".xml"}:
        raise PublicationArtifactScanError("unsupported_publication_artifact_type")
    return path.as_posix()


def scan_payload_manifest(manifest_path: Path, payload_root: Path) -> dict[str, Any]:
    raw_manifest = manifest_path.read_bytes()
    manifest = json.loads(raw_manifest.decode("utf-8"))
    if not isinstance(manifest, list) or not manifest:
        raise PublicationArtifactScanError("publication_manifest_empty_or_invalid")
    root = payload_root.resolve(strict=True)
    findings: list[dict[str, str]] = []
    artifacts: list[dict[str, str]] = []
    seen_publications: set[str] = set()
    for entry in manifest:
        if not isinstance(entry, dict):
            raise PublicationArtifactScanError("invalid_publication_manifest_entry")
        path = _safe_path(entry.get("path"))
        publication_id = entry.get("publication_id")
        if not isinstance(publication_id, str) or not publication_id:
            raise PublicationArtifactScanError("publication_id_missing")
        if publication_id in seen_publications:
            raise PublicationArtifactScanError("duplicate_publication_id")
        seen_publications.add(publication_id)
        payload_file = Path(str(entry.get("payload_file", "")))
        if payload_file.is_symlink():
            raise PublicationArtifactScanError("staged_payload_symlink")
        resolved = payload_file.resolve(strict=True)
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise PublicationArtifactScanError("staged_payload_outside_root")
        content = resolved.read_bytes()
        actual_digest = _digest(content)
        expected_digest = entry.get("payload_sha256")
        if not isinstance(expected_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
            raise PublicationArtifactScanError("invalid_payload_digest")
        if actual_digest != expected_digest:
            raise PublicationArtifactScanError("staged_payload_digest_mismatch")
        findings.extend(_scan_blob(content, {path}, actual_digest))
        artifacts.append({
            "publication_id": publication_id,
            "path": path,
            "sha256": actual_digest,
        })
    blocking = [item for item in findings if item.get("severity") in {"critical", "high"}]
    return {
        "phase": "pre_main",
        "manifest_sha256": _digest(raw_manifest),
        "artifact_count": len(artifacts),
        "artifacts": artifacts,
        "findings": findings,
        "blocking_findings": len(blocking),
        "passed": not blocking,
    }


def scan_pages_directory(manifest_path: Path, pages_root: Path) -> dict[str, Any]:
    raw_manifest = manifest_path.read_bytes()
    manifest = json.loads(raw_manifest.decode("utf-8"))
    if not isinstance(manifest, list) or not manifest:
        raise PublicationArtifactScanError("pages_manifest_empty_or_invalid")
    root = pages_root.resolve(strict=True)
    expected: dict[str, dict[str, Any]] = {}
    for entry in manifest:
        if not isinstance(entry, dict):
            raise PublicationArtifactScanError("invalid_pages_manifest_entry")
        path = _safe_path(entry.get("path"))
        if path in expected:
            raise PublicationArtifactScanError("duplicate_pages_manifest_path")
        expected[path] = entry
    actual_files: set[str] = set()
    for item in root.rglob("*"):
        if item.is_symlink():
            raise PublicationArtifactScanError("pages_artifact_symlink")
        if item.is_file():
            actual_files.add(item.relative_to(root).as_posix())
    if actual_files != set(expected):
        raise PublicationArtifactScanError("pages_artifact_manifest_file_set_mismatch")
    findings: list[dict[str, str]] = []
    artifacts: list[dict[str, str]] = []
    for path, entry in sorted(expected.items()):
        file_path = root / path
        content = file_path.read_bytes()
        digest = _digest(content)
        if digest != entry.get("sha256") or str(len(content)) != str(entry.get("size_bytes")):
            raise PublicationArtifactScanError("pages_artifact_digest_mismatch")
        findings.extend(_scan_blob(content, {path}, digest))
        artifacts.append({"path": path, "sha256": digest})
    blocking = [item for item in findings if item.get("severity") in {"critical", "high"}]
    return {
        "phase": "pre_pages_deploy",
        "manifest_sha256": _digest(raw_manifest),
        "artifact_count": len(artifacts),
        "artifacts": artifacts,
        "findings": findings,
        "blocking_findings": len(blocking),
        "passed": not blocking,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan exact public publication and Pages artifact bytes.")
    parser.add_argument("--publication-manifest", type=Path)
    parser.add_argument("--payload-root", type=Path)
    parser.add_argument("--pages-manifest", type=Path)
    parser.add_argument("--pages-root", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if bool(args.publication_manifest) == bool(args.pages_manifest):
        parser.error("Provide exactly one of --publication-manifest or --pages-manifest.")
    if args.publication_manifest:
        if not args.payload_root:
            parser.error("--payload-root is required with --publication-manifest.")
        result = scan_payload_manifest(args.publication_manifest, args.payload_root)
    else:
        if not args.pages_root:
            parser.error("--pages-root is required with --pages-manifest.")
        result = scan_pages_directory(args.pages_manifest, args.pages_root)
    serialized = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(serialized, encoding="utf-8")
    print(serialized, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, json.JSONDecodeError, PublicationArtifactScanError) as error:
        raise SystemExit("A16 artefaktitarkistus pysäytettiin turvallisesti: " + str(error))
