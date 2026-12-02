"""Verify deployed GitHub Pages files against the private build manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urljoin, urlsplit


class PagesVerificationError(ValueError):
    """Deployed public content does not match the expected publication."""


def verify_pages(
    base_url: str,
    manifest_path: Path,
    *,
    timeout: int = 20,
    attempts: int = 12,
    retry_delay: float = 10,
) -> list[str]:
    parsed_base = urlsplit(base_url)
    if parsed_base.scheme != "https" or not parsed_base.netloc or parsed_base.query or parsed_base.fragment:
        raise PagesVerificationError("invalid_pages_base_url")
    if attempts < 1 or retry_delay < 0:
        raise PagesVerificationError("invalid_retry_policy")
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
        if not isinstance(path, str) or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise PagesVerificationError("invalid_manifest_entry")
        relative = PurePosixPath(path)
        if relative.is_absolute() or "\\" in path or "\x00" in path or any(
            part in ("", ".", "..") or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", part)
            for part in path.split("/")
        ):
            raise PagesVerificationError("unsafe_manifest_path")
        url = urljoin(base_url.rstrip("/") + "/", quote(relative.as_posix(), safe="/"))
        request = urllib.request.Request(url, headers={"User-Agent": "Aiheseurain-Pages-verifier/1.0"})
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    if response.status != 200:
                        raise PagesVerificationError(f"pages_http_status:{path}:{response.status}")
                    content = response.read()
                if hashlib.sha256(content).hexdigest() != expected:
                    raise PagesVerificationError(f"pages_content_digest_mismatch:{path}")
                last_error = None
                break
            except PagesVerificationError:
                raise
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                last_error = error
                if attempt + 1 < attempts:
                    time.sleep(retry_delay)
        if last_error is not None:
            raise PagesVerificationError(f"pages_fetch_failed:{path}") from last_error
        verified.append(path)
    return verified


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify deployed Pages content.")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--attempts", type=int, default=12)
    parser.add_argument("--retry-delay", type=float, default=10)
    args = parser.parse_args()
    paths = verify_pages(
        args.base_url, args.manifest,
        attempts=args.attempts, retry_delay=args.retry_delay,
    )
    print(f"Varmennettu {len(paths)} julkaisutiedostoa.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
