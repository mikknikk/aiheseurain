"""Verify deployed GitHub Pages files against the build manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urljoin


class PagesVerificationError(ValueError):
    """Deployed public content does not match the expected publication."""


def verify_pages(base_url: str, manifest_path: Path, *, timeout: int = 20) -> list[str]:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise PagesVerificationError("invalid_publication_manifest") from error
    if not isinstance(manifest, list):
        raise PagesVerificationError("invalid_publication_manifest")
    verified: list[str] = []
    for entry in manifest:
        path = entry.get("path") if isinstance(entry, dict) else None
        expected = entry.get("sha256") if isinstance(entry, dict) else None
        if not isinstance(path, str) or not isinstance(expected, str):
            raise PagesVerificationError("invalid_manifest_entry")
        url = urljoin(base_url.rstrip("/") + "/", quote(path, safe="/"))
        request = urllib.request.Request(url, headers={"User-Agent": "Aiheseurain-Pages-verifier/1.0"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise PagesVerificationError(f"pages_http_status:{path}:{response.status}")
                content = response.read()
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise PagesVerificationError(f"pages_fetch_failed:{path}") from error
        if hashlib.sha256(content).hexdigest() != expected:
            raise PagesVerificationError(f"pages_content_digest_mismatch:{path}")
        verified.append(path)
    return verified


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify deployed Pages content.")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    paths = verify_pages(args.base_url, args.manifest)
    print(f"Varmennettu {len(paths)} julkaisutiedostoa.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
