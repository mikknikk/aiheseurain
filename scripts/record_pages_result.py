"""Record public-commit and Pages verification outcomes in canonical run history."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin

# This script is invoked by path from the Pages workflow, whose working
# directory is not guaranteed to be the software repository root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.process_v2_inbox import read_events, read_json
from scripts.v2_publication import _event
from scripts.validate_run import validate_event_stream, validate_run_references
from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.v2_operational_store import persist_main_run_state
from scripts.v2_receiver import safe_path, utc_now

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
    main_root: Path | None = None,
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
        required = ("run_id", "publication_id", "publication_request_id", "delivery_id",
                    "target_id", "path", "content_digest")
        if any(not isinstance(entry.get(key), str) or not entry[key] for key in required):
            raise ValueError("publication_manifest_entry_incomplete")
        grouped.setdefault(entry["run_id"], []).append(entry)

    changed = 0
    now = utc_now()
    catalog, catalog_errors = load_schema_catalog()
    if catalog_errors:
        raise ValueError("pages_result_schema_catalog_invalid")

    for run_id, entries in grouped.items():
        main_run_path = main_root / "data/producer/runs" / run_id / "run.json" if main_root else None
        is_main_run = main_run_path is not None and main_run_path.is_file()
        run_root = main_root if is_main_run else archive_root
        run_relative = f"data/producer/runs/{run_id}" if is_main_run else f"runs/{run_id}"
        run_path = safe_path(run_root, f"{run_relative}/run.json")
        event_path = safe_path(run_root, f"{run_relative}/events.jsonl")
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
            commit_events = [
                event for event in events
                if event.get("event_type") == "publication_committed"
                and event.get("references", {}).get("publication_id") == publication_id
            ]

            if result == "committed":
                if commit_events:
                    # Preserve the original commit revision during idempotent retries.
                    continue
                event_type = "publication_committed"
                duplicate = False
            else:
                if not commit_events:
                    raise ValueError("publication_commit_event_missing")
                if result == "failed" and state.get("status") == "published":
                    # A later failed deployment cannot revoke an already verified publication.
                    continue
                event_type = "publication_verified" if result == "passed" else "publication_failed"
                duplicate = any(
                    event.get("event_type") == event_type
                    and event.get("references", {}).get("publication_id") == publication_id
                    and event.get("details", {}).get("head_sha") == main_revision
                    for event in events
                )

            path = entry["path"]
            url = urljoin(public_base_url.rstrip("/") + "/", quote(path, safe="/"))
            if result == "committed":
                state["status"] = "pending"
                state["revision"] = main_revision
                state["published_at"] = state.get("published_at") or now
                state["published_url"] = url
                state["verification_status"] = "not_run"
            elif result == "passed":
                state["status"] = "published"
                state["published_url"] = url
                state["verification_status"] = "passed"
                state["verified_at"] = now
            else:
                # A failed Pages attempt remains retryable with the same publication ID.
                state["status"] = "pending"
                state["published_url"] = url
                state["verification_status"] = "failed"

            if duplicate:
                continue
            details: dict[str, Any] = {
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
            event_errors = validate_data(event, EVENT_SCHEMA, catalog, event_type)
            if event_errors:
                raise ValueError("pages_result_event_schema_invalid")
            events.append(event)
            changed += 1

        run["last_event_sequence"] = len(events)
        run["updated_at"] = now
        if validate_data(run, RUN_SCHEMA, catalog, "pages_result_run"):
            raise ValueError("pages_result_run_schema_invalid")
        if validate_run_references(run):
            raise ValueError("pages_result_run_references_invalid")
        if validate_event_stream(events, run_id, last_event_sequence=len(events)):
            raise ValueError("pages_result_event_history_invalid")
        if is_main_run:
            persist_main_run_state(main_root, run, events)
        else:
            run_path.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            event_path.write_text(
                "".join(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n" for event in events),
                encoding="utf-8",
            )
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description="Record Pages publication state in the canonical archive.")
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--main-root", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--result", choices=("committed", "passed", "failed"), required=True)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--main-revision", required=True)
    parser.add_argument("--reason")
    args = parser.parse_args()
    count = record_result(
        args.archive_root, args.manifest, result=args.result,
        public_base_url=args.base_url, main_revision=args.main_revision,
        reason=args.reason, main_root=args.main_root,
    )
    print(json.dumps({"events_recorded": count, "result": args.result}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
