"""Build a GitHub Pages site from explicitly approved public publications.

The private manifest stays outside the Pages output. Only HTML and RSS/XML
files referenced by canonical publication intents are copied.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

# This script is invoked by path from the Pages workflow; add the software
# repository root so its internal `scripts` package is importable.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.v2_receiver import ReceiverError, SECRET_PATTERNS, safe_path

RESERVED_ROOTS = {
    ".git", ".github", "config", "data", "deliveries", "delivery-conflicts",
    "docs", "runs", "schemas", "scripts", "tasks", "tests",
    "index.html", "publication-manifest.json",
}
ALLOWED_SUFFIXES = {".html", ".htm", ".xml"}
SAFE_PATH_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")


class PagesBuildError(ValueError):
    """Public site cannot be built safely."""


def _safe_relative_path(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise PagesBuildError("invalid_publication_path")
    candidate = Path(value)
    if candidate.is_absolute() or "\\" in value or "\x00" in value:
        raise PagesBuildError("unsafe_publication_path")
    parts = value.split("/")
    if any(part in ("", ".", "..") or not SAFE_PATH_PART.fullmatch(part) for part in parts):
        raise PagesBuildError("unsafe_publication_path")
    if parts[0].lower() in RESERVED_ROOTS:
        raise PagesBuildError("reserved_publication_path")
    if candidate.suffix.lower() not in ALLOWED_SUFFIXES:
        raise PagesBuildError("unsupported_publication_media")
    return candidate.as_posix()


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise PagesBuildError(f"invalid_archive_json:{path}") from error
    if not isinstance(value, dict):
        raise PagesBuildError(f"invalid_archive_record:{path}")
    return value


def collect_publications(archive_root: Path, main_root: Path | None = None) -> list[dict[str, str]]:
    archive_runs = sorted((archive_root / "runs").glob("*/run.json"))
    main_runs = sorted((main_root / "data/producer/runs").glob("*/run.json")) if main_root else []
    main_run_set = set(main_runs)
    run_paths = archive_runs + main_runs
    publications: dict[str, dict[str, str]] = {}
    for run_path in run_paths:
        run_root = main_root if main_root is not None and run_path in main_run_set else archive_root
        safe_run_path = safe_path(run_root, run_path.relative_to(run_root).as_posix())
        run = _read_json(safe_run_path)
        run_id = run.get("run_id")
        if not isinstance(run_id, str):
            raise PagesBuildError(f"missing_run_id:{run_path}")
        event_relative = f"data/producer/runs/{run_id}/events.jsonl" if run_root is main_root else f"runs/{run_id}/events.jsonl"
        event_path = safe_path(run_root, event_relative, must_exist=False)
        events: dict[str, dict[str, dict[str, Any]]] = {"publication_started": {}, "publication_committed": {}}
        if event_path.exists():
            for line in event_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    raise PagesBuildError(f"empty_event_line:{event_path}")
                try:
                    event = json.loads(line)
                except json.JSONDecodeError as error:
                    raise PagesBuildError(f"invalid_event_json:{event_path}") from error
                refs = event.get("references", {})
                publication_id = refs.get("publication_id") if isinstance(refs, dict) else None
                event_type = event.get("event_type")
                if publication_id and event_type in events:
                    events[event_type][publication_id] = event
        for item in run.get("publications", []):
            if not isinstance(item, dict) or item.get("status") not in {"pending", "published"}:
                continue
            publication_id = item.get("publication_id")
            path = _safe_relative_path(item.get("published_path"))
            intent = events["publication_started"].get(publication_id)
            committed = events["publication_committed"].get(publication_id)
            if not intent or intent.get("details", {}).get("path") != path:
                raise PagesBuildError("publication_intent_missing_or_mismatched")
            if not committed:
                # A public file is not eligible for Pages until its main commit
                # has been recorded in the canonical run history.
                continue
            if committed.get("details", {}).get("path") != path:
                raise PagesBuildError("publication_commit_path_mismatch")
            if item.get("revision") and committed.get("details", {}).get("head_sha") != item.get("revision"):
                raise PagesBuildError("publication_commit_revision_mismatch")
            publications[path] = {"path": path, "publication_id": publication_id, "run_id": run_id}
    return [publications[path] for path in sorted(publications)]


def build_pages(
    public_root: Path,
    archive_root: Path,
    output_root: Path,
    manifest_path: Path | None = None,
    main_root: Path | None = None,
) -> list[dict[str, str]]:
    entries = collect_publications(archive_root, main_root=main_root)
    if output_root.exists():
        shutil.rmtree(output_root)
    output_root.mkdir(parents=True)
    manifest: list[dict[str, str]] = []
    for entry in entries:
        try:
            source = safe_path(public_root, entry["path"])
        except (ReceiverError, OSError) as error:
            raise PagesBuildError(f"published_file_missing_or_unsafe:{entry['path']}") from error
        content = source.read_bytes()
        for pattern, severity, code in SECRET_PATTERNS:
            if severity in {"critical", "high"} and pattern.search(content):
                raise PagesBuildError(f"public_content_security_block:{code}:{entry['path']}")
        destination = output_root / entry["path"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        manifest.append({
            "path": entry["path"],
            "sha256": hashlib.sha256(content).hexdigest(),
            "size_bytes": str(len(content)),
        })
    links = "\n".join(
        f'<li><a href="{html.escape(entry["path"], quote=True)}">{html.escape(entry["path"])}</a></li>'
        for entry in manifest
    )
    index_content = (
        "<!doctype html>\n<html lang=\"fi\">\n<head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>Aiheseurain – julkaisut</title></head>\n<body>\n"
        "<main><h1>Aiheseurain – julkaisut</h1><ul>" + links +
        "</ul></main></body></html>\n"
    ).encode("utf-8")
    (output_root / "index.html").write_bytes(index_content)
    manifest.append({
        "path": "index.html",
        "sha256": hashlib.sha256(index_content).hexdigest(),
        "size_bytes": str(len(index_content)),
    })
    if manifest_path is not None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the allowlisted Aiheseurain Pages site.")
    parser.add_argument("--public-root", type=Path, required=True)
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--main-root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    build_pages(args.public_root, args.archive_root, args.output, args.manifest, main_root=args.main_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
