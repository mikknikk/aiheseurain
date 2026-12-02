"""Record public-commit and Pages verification outcomes in canonical run history."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin
from uuid import uuid4

from scripts.process_v2_inbox import read_events, read_json
from scripts.v2_publication import _event
from scripts.validate_run import validate_event_stream, validate_run_references
from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.v2_receiver import utc_now

RUN_SCHEMA = Path(__file__).resolve().parents[1] / "schemas/receiver/run-v2.schema.json"
EVENT_SCHEMA = Path(__file__).resolve().parents[1] / "schemas/receiver/event-v2.schema.json"


def record_result(
    archive_root: Path,
    manifest_path: Path,
    *,
    result: str,
    public_base_url: str,
    main_revision: str,
    reason: str | None = None,
) -> int:
    if result not in {"committed", "passed", "failed"}:
        raise ValueError("invalid_pages_result")
    if len(main_revision) != 40 or any(char not in "0123456789abcdef" for char in main_revision):
        raise ValueError("invalid_main_revision")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, list):
        raise ValueError("invalid_publication_manifest")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for entry in manifest:
        if not isinstance(entry, dict):
            raise ValueError("invalid_publication_manifest_entry")
        run_id = entry.get("run_id")
        if not isinstance(run_id, str):
            raise ValueError("publication_run_id_missing")
        grouped.setdefault(run_id, []).append(entry)

    changed = 0
    now = utc_now()
    for run_id, entries in grouped.items():
        run_path = archive_root / "runs" / run_id / "run.json"
        event_path = archive_root / "runs" / run_id / "events.jsonl"
        run = read_json(run_path)
        events = read_events(event_path)
        if len(events) != int(run.get("last_event_sequence", 0)):
            raise ValueError("event_history_incomplete")
        for entry in entries:
            publication_id = entry["publication_id"]
            state = next((item for item in run.get("publications", [])
                          if item.get("publication_id") == publication_id), None)
            if state is None:
                raise ValueError("publication_state_missing")
            existing_commits = [
                event for event in events
                if event.get("event_type") == "publication_committed"
                and event.get("references", {}).get("publication_id") == publication_id
            ]
            if result == "committed":
                if existing_commits:
                    continue
                path = entry["path"]
                url = urljoin(public_base_url.rstrip("/") + "/", quote(path, safe="/"))
                event = _event(
                    run_id, len(events) + 1, "publication_committed", now,
                    publication_id=publication_id,
                    publication_request_id=entry["publication_request_id"],
                    delivery_id=entry["delivery_id"],
                    target_id=entry["target_id"],
                    details={
                        "path": path,
                        "head_sha": main_revision,
                        "content_digest": entry["content_digest"],
                        "url": url,
                    },
                )
                state["status"] = "pending"
                state["revision"] = main_revision
                state["published_at"] = now
                state["published_url"] = url
                state["verification_status"] = "not_run"
            else:
                commit_event = existing_commits[-1] if existing_commits else None
                if commit_event is None:
                    raise ValueError("publication_commit_event_missing")
                path = entry["path"]
                url = urljoin(public_base_url.rstrip("/") + "/", quote(path, safe="/"))
                event_type = "publication_verified" if result == "passed" else "publication_failed"
                details = {
                    "path": path,
                    "head_sha": main_revision,
                    "content_digest": entry["content_digest"],
                    "url": url,
                }
                if result == "failed":
                    details["reason"] = (reason or "pages_verification_failed")[:4000]
                event = _event(
                    run_id, len(events) + 1, event_type, now,
                    publication_id=publication_id,
                    publication_request_id=entry["publication_request_id"],
                    delivery_id=entry["delivery_id"],
                    target_id=entry["target_id"],
                    details=details,
                )
                if result == "passed":
                    state["status"] = "published"
                    state["verification_status"] = "passed"
                    state["verified_at"] = now
                else:
                    # Keep it pending so a later Pages retry can verify the same publication.
                    state["status"] = "pending"
                    state["verification_status"] = "failed"
        if result == "committed" and not existing_commits:
            pass
        # Append events one at a time; each has the next canonical sequence.
        for entry in entries:
            publication_id = entry["publication_id"]
            if result == "committed":
                already = any(
                    event.get("event_type") == "publication_committed"
                    and event.get("references", {}).get("publication_id") == publication_id
                    for event in events
                )
            else:
                expected_type = "publication_verified" if result == "passed" else "publication_failed"
                already = any(
                    event.get("event_type") == expected_type
                    and event.get("references", {}).get("publication_id") == publication_id
                    and event.get("details", {}).get("head_sha") == main_revision
                    for event in events
                )
            if already:
                continue
            state = next(item for item in run["publications"] if item.get("publication_id") == publication_id)
            if result == "committed":
                event_type = "publication_committed"
            else:
                event_type = "publication_verified" if result == "passed" else "publication_failed"
            path = entry["path"]
            url = urljoin(public_base_url.rstrip("/") + "/", quote(path, safe="/"))
            details = {
                "path": path,
                "head_sha": main_revision,
                "content_digest": entry["content_digest"],
                "url": url,
            }
            if result == "failed":
                details["reason"] = (reason or "pages_verification_failed")[:4000]
            event = _event(
                run_id, len(events) + 1, event_type, now,
                publication_id=publication_id,
                publication_request_id=entry["publication_request_id"],
                delivery_id=entry["delivery_id"],
                target_id=entry["target_id"],
                details=details,
            )
            events.append(event)
            changed += 1
        run["last_event_sequence"] = len(events)
        run["updated_at"] = now
        catalog, catalog_errors = load_schema_catalog()
        if catalog_errors or validate_data(run, RUN_SCHEMA, catalog, "pages_result_run"):
            raise ValueError("pages_result_run_schema_invalid")
        if validate_run_references(run):
            raise ValueError("pages_result_run_references_invalid")
        if validate_event_stream(events, run_id, last_event_sequence=len(events)):
            raise ValueError("pages_result_event_history_invalid")
        event_errors = []
        for event in events:
            event_errors.extend(validate_data(event, EVENT_SCHEMA, catalog, event["event_type"]))
        if event_errors:
            raise ValueError("pages_result_event_schema_invalid")
        run_path.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        event_path.write_text(
            "".join(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n" for event in events),
            encoding="utf-8",
        )
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description="Record Pages publication state in the canonical archive.")
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--result", choices=("committed", "passed", "failed"), required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--main-revision", required=True)
    parser.add_argument("--reason")
    args = parser.parse_args()
    count = record_result(
        args.archive_root, args.manifest, result=args.result,
        public_base_url=args.base_url, main_revision=args.main_revision,
        reason=args.reason,
    )
    print(json.dumps({"events_recorded": count, "result": args.result}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
