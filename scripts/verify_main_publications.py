"""Verify that the public main branch contains the exact staged publication bytes."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any


class MainPublicationVerificationError(ValueError):
    """The pushed main revision does not contain the expected publication payload."""


def verify_main_publications(public_root: Path, manifest_path: Path, revision: str) -> list[str]:
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise MainPublicationVerificationError("invalid_main_revision")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise MainPublicationVerificationError("invalid_publication_manifest") from error
    if not isinstance(manifest, list):
        raise MainPublicationVerificationError("invalid_publication_manifest")
    final_by_path: dict[str, dict[str, Any]] = {}
    for entry in manifest:
        if not isinstance(entry, dict):
            raise MainPublicationVerificationError("invalid_manifest_entry")
        path = entry.get("path")
        digest = entry.get("payload_sha256")
        if not isinstance(path, str) or not re.fullmatch(r"[0-9a-f]{64}", str(digest)):
            raise MainPublicationVerificationError("invalid_manifest_entry")
        relative = PurePosixPath(path)
        if relative.is_absolute() or "\\" in path or "\x00" in path or any(
            part in ("", ".", "..") or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", part)
            for part in path.split("/")
        ):
            raise MainPublicationVerificationError("unsafe_manifest_path")
        final_by_path[path] = entry

    verified: list[str] = []
    for path, entry in sorted(final_by_path.items()):
        try:
            result = subprocess.run(
                ["git", "-C", str(public_root), "show", f"{revision}:{path}"],
                check=True,
                capture_output=True,
            )
        except (OSError, subprocess.CalledProcessError) as error:
            raise MainPublicationVerificationError(f"main_publication_missing:{path}") from error
        actual = hashlib.sha256(result.stdout).hexdigest()
        if actual != entry["payload_sha256"]:
            raise MainPublicationVerificationError(f"main_publication_digest_mismatch:{path}")
        verified.append(path)
    return verified


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify pushed publication bytes in the remote main commit.")
    parser.add_argument("--public-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    paths = verify_main_publications(args.public_root, args.manifest, args.revision)
    print(json.dumps({"verified_paths": paths, "revision": args.revision}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
