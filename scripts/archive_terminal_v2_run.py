"""Archive a terminal V2 run before removing its operational main-branch copy."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.process_v2_inbox import read_events, read_json
from scripts.validate_run import validate_event_stream, validate_run_references
from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.v2_receiver import safe_path
from scripts.v2_operational_store import OperationalStoreError

SHA = re.compile(r"^[0-9a-f]{40}$")
DIGEST = re.compile(r"^[0-9a-f]{64}$")
TERMINAL_LIFECYCLES = {"completed", "failed", "cancelled", "expired"}


class TerminalArchiveError(ValueError):
    """Terminal run archival cannot safely continue."""


def utc_now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def git_head(root: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    value = result.stdout.strip()
    if not SHA.fullmatch(value):
        raise TerminalArchiveError("invalid_git_head")
    return value


def atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    temporary.replace(path)
    if path.read_bytes() != payload:
        raise TerminalArchiveError(f"archive_readback_mismatch:{path.name}")


def json_bytes(value: dict[str, Any]) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def event_bytes(events: list[dict[str, Any]]) -> bytes:
    return "".join(
        json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"
        for event in events
    ).encode("utf-8")


def terminal_blocker(run: dict[str, Any]) -> str | None:
    lifecycle = run.get("task_lifecycle")
    if lifecycle not in TERMINAL_LIFECYCLES:
        return "task_lifecycle_not_terminal"
    if run.get("retry_state", {}).get("status") in {"scheduled", "running"}:
        return "retry_still_active"
    if run.get("producer_status") == "running":
        return "producer_still_running"
    if run.get("producer_claim", {}).get("status") == "claimed":
        return "producer_claim_active"
    if any(item.get("status") == "pending" for item in run.get("approval", []) if isinstance(item, dict)):
        return "approval_pending"
    for change in run.get("changes", []):
        if not isinstance(change, dict):
            return "invalid_change_state"
        if change.get("status") == "applied":
            return "change_verification_pending"
        if change.get("status") == "verified" and change.get("verification_status") != "passed":
            return "change_not_verified"
        if change.get("status") == "failed" and lifecycle not in {"failed", "cancelled", "expired"}:
            return "change_failed_without_terminal_run_failure"
    # A terminal task failure/cancellation/expiry may have no delivery for the
    # receiver to process. A merely pending receiver must not strand that run,
    # while an already received or validating delivery still blocks archival.
    receiver_status = run.get("receiver_status")
    if receiver_status in {"received", "validating"}:
        return "receiver_not_terminal"
    if receiver_status == "pending" and lifecycle not in {"failed", "cancelled", "expired"}:
        return "receiver_not_terminal"
    for publication in run.get("publications", []):
        if not isinstance(publication, dict):
            return "invalid_publication_state"
        status = publication.get("status")
        if status in {"requested", "pending", "validating"}:
            return "publication_not_terminal"
        if status == "published" and publication.get("verification_status") != "passed":
            return "publication_not_verified"
        if status == "failed" and lifecycle not in {"failed", "cancelled", "expired"}:
            return "publication_failed_without_terminal_run_failure"
    return None


def load_manifest(main_root: Path) -> dict[str, Any]:
    path = safe_path(main_root, "data/producer/active-task.json")
    manifest = read_json(path)
    if manifest.get("status") not in {"active", "none"}:
        raise TerminalArchiveError("invalid_active_task_status")
    return manifest


def validate_archive_record(archive_root: Path, record: dict[str, Any]) -> None:
    run_id = record.get("run_id")
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", run_id):
        raise TerminalArchiveError("archive_record_run_id_invalid")
    files = record.get("archive", {})
    if not isinstance(files, dict):
        raise TerminalArchiveError("archive_file_manifest_missing")
    expected_paths = {
        "task_snapshot": f"tasks/{run_id}/task.json",
        "run": f"runs/{run_id}/run.json",
        "events": f"runs/{run_id}/events.jsonl",
    }
    for kind, expected_path in expected_paths.items():
        item = files.get(kind)
        if not isinstance(item, dict):
            raise TerminalArchiveError(f"archive_reference_missing:{kind}")
        relative = item.get("path")
        digest = item.get("sha256")
        if relative != expected_path:
            raise TerminalArchiveError(f"archive_reference_path_invalid:{kind}")
        if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
            raise TerminalArchiveError(f"archive_reference_invalid:{kind}")
        target = safe_path(archive_root, relative)
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise TerminalArchiveError(f"archive_digest_mismatch:{kind}")


def prepare_archive(main_root: Path, archive_root: Path, now: str | None = None) -> dict[str, Any]:
    main_root, archive_root = main_root.resolve(), archive_root.resolve()
    manifest = load_manifest(main_root)
    if manifest.get("status") == "none":
        return {"status": "no_active_task"}
    if manifest.get("readiness") != "ready":
        raise TerminalArchiveError("active_task_manifest_not_ready")
    run_id = manifest.get("run_id")
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", run_id):
        raise TerminalArchiveError("invalid_active_run_id")
    task_ref = manifest.get("task_snapshot")
    run_ref = manifest.get("run")
    if not isinstance(task_ref, dict) or not isinstance(run_ref, dict):
        raise TerminalArchiveError("active_task_references_missing")
    if task_ref.get("repository") != "instance" or task_ref.get("branch") != "main":
        raise TerminalArchiveError("active_task_snapshot_reference_invalid")
    if task_ref.get("path") != f"data/producer/tasks/{run_id}/task.json":
        raise TerminalArchiveError("active_task_snapshot_path_invalid")
    if run_ref.get("repository") != "instance" or run_ref.get("branch") != "main":
        raise TerminalArchiveError("active_run_reference_invalid")
    if run_ref.get("path") != f"data/producer/runs/{run_id}/run.json":
        raise TerminalArchiveError("active_run_path_invalid")

    task_path = safe_path(main_root, task_ref["path"])
    run_path = safe_path(main_root, run_ref["path"])
    events_path = safe_path(main_root, f"data/producer/runs/{run_id}/events.jsonl")
    task_payload, run_payload, events_payload = task_path.read_bytes(), run_path.read_bytes(), events_path.read_bytes()
    if hashlib.sha256(task_payload).hexdigest() != task_ref.get("sha256"):
        raise TerminalArchiveError("main_task_snapshot_digest_mismatch")
    if hashlib.sha256(run_payload).hexdigest() != run_ref.get("sha256"):
        raise TerminalArchiveError("main_run_digest_mismatch")
    task, run = read_json(task_path), read_json(run_path)
    events = read_events(events_path)
    if task.get("run_id") != run_id or run.get("run_id") != run_id:
        raise TerminalArchiveError("active_run_identity_mismatch")
    if run.get("last_event_sequence") != len(events):
        raise TerminalArchiveError("main_event_history_incomplete")
    if validate_event_stream(events, run_id, last_event_sequence=len(events)):
        raise TerminalArchiveError("main_event_history_invalid")
    if validate_run_references(run):
        raise TerminalArchiveError("main_run_references_invalid")
    blocker = terminal_blocker(run)
    if blocker:
        return {"status": "waiting", "run_id": run_id, "reason": blocker}

    archive_record_path = f"run-archives/{run_id}/archive.json"
    existing_record_path = archive_root / archive_record_path
    source_main_revision = git_head(main_root)
    source_digests = {
        "task_snapshot": hashlib.sha256(task_payload).hexdigest(),
        "run": hashlib.sha256(run_payload).hexdigest(),
        "events": hashlib.sha256(events_payload).hexdigest(),
    }
    if existing_record_path.is_file():
        record = read_json(existing_record_path)
        if record.get("run_id") != run_id:
            raise TerminalArchiveError("existing_archive_record_source_conflict")
        recorded_main_revision = record.get("source_main_revision")
        if not isinstance(recorded_main_revision, str) or not SHA.fullmatch(recorded_main_revision):
            raise TerminalArchiveError("existing_archive_record_source_revision_invalid")
        ancestor = subprocess.run(
            ["git", "-C", str(main_root), "merge-base", "--is-ancestor", recorded_main_revision, "HEAD"],
            check=False, capture_output=True,
        )
        if ancestor.returncode != 0:
            raise TerminalArchiveError("existing_archive_source_revision_not_in_main_history")
        if record.get("source") != source_digests:
            raise TerminalArchiveError("existing_archive_record_source_digest_conflict")
        validate_archive_record(archive_root, record)
        return {"status": "archive_already_prepared", "run_id": run_id, "archive_record": archive_record_path}

    catalog, catalog_errors = load_schema_catalog()
    if catalog_errors:
        raise TerminalArchiveError("schema_catalog_invalid")
    archived_run = copy.deepcopy(run)
    archived_events = list(events)
    archived_at = now or utc_now()
    archive_event = {
        "event_id": str(uuid.uuid4()),
        "run_id": run_id,
        "sequence": len(archived_events) + 1,
        "event_type": "run_archived",
        "occurred_at": archived_at,
        "actor": {"type": "system"},
        "references": {"revision": source_main_revision},
        "details": {"path": archive_record_path, "status": "archived"},
    }
    archived_events.append(archive_event)
    archived_run["last_event_sequence"] = len(archived_events)
    archived_run["receiver_status"] = "archived"
    archived_run["updated_at"] = archived_at
    if validate_data(archived_run, ROOT / "schemas/receiver/run-v2.schema.json", catalog, "archived_run"):
        raise TerminalArchiveError("archived_run_schema_invalid")
    if validate_data(archive_event, ROOT / "schemas/receiver/event-v2.schema.json", catalog, "run_archived_event"):
        raise TerminalArchiveError("run_archived_event_schema_invalid")
    if validate_event_stream(archived_events, run_id, last_event_sequence=len(archived_events)):
        raise TerminalArchiveError("archived_event_history_invalid")
    if validate_run_references(archived_run):
        raise TerminalArchiveError("archived_run_references_invalid")

    task_archive_path = f"tasks/{run_id}/task.json"
    run_archive_path = f"runs/{run_id}/run.json"
    events_archive_path = f"runs/{run_id}/events.jsonl"
    archive_task_bytes = task_payload
    archive_run_bytes = json_bytes(archived_run)
    archive_events_bytes = event_bytes(archived_events)
    for relative, payload in (
        (task_archive_path, archive_task_bytes),
        (run_archive_path, archive_run_bytes),
        (events_archive_path, archive_events_bytes),
    ):
        destination = safe_path(archive_root, relative, must_exist=False)
        if destination.exists() and destination.read_bytes() != payload:
            raise TerminalArchiveError(f"archive_existing_file_conflict:{relative}")
        if not destination.exists():
            atomic_write(destination, payload)

    record = {
        "schema_version": "1.0.0",
        "status": "archived",
        "run_id": run_id,
        "archived_at": archived_at,
        "source_main_revision": source_main_revision,
        "source": source_digests,
        "archive": {
            "task_snapshot": {"path": task_archive_path, "sha256": hashlib.sha256(archive_task_bytes).hexdigest()},
            "run": {"path": run_archive_path, "sha256": hashlib.sha256(archive_run_bytes).hexdigest()},
            "events": {"path": events_archive_path, "sha256": hashlib.sha256(archive_events_bytes).hexdigest()},
        },
        "archived_event_id": archive_event["event_id"],
    }
    record_bytes = json_bytes(record)
    record_target = safe_path(archive_root, archive_record_path, must_exist=False)
    if record_target.exists() and record_target.read_bytes() != record_bytes:
        raise TerminalArchiveError("archive_record_immutable_conflict")
    if not record_target.exists():
        atomic_write(record_target, record_bytes)
    if record_target.read_bytes() != record_bytes:
        raise TerminalArchiveError("archive_record_readback_mismatch")
    validate_archive_record(archive_root, record)
    return {"status": "prepared", "run_id": run_id, "archive_record": archive_record_path}


def finalize_archive(
    main_root: Path,
    archive_root: Path,
    archive_revision: str,
    now: str | None = None,
) -> dict[str, Any]:
    main_root, archive_root = main_root.resolve(), archive_root.resolve()
    if not SHA.fullmatch(archive_revision) or git_head(archive_root) != archive_revision:
        raise TerminalArchiveError("archive_revision_not_checked_out")
    manifest = load_manifest(main_root)
    if manifest.get("status") == "none":
        return {"status": "already_finalized"}
    run_id = manifest.get("run_id")
    if not isinstance(run_id, str):
        raise TerminalArchiveError("active_run_id_missing")
    record_path = f"run-archives/{run_id}/archive.json"
    record_file = safe_path(archive_root, record_path)
    record = read_json(record_file)
    if record.get("run_id") != run_id or record.get("status") != "archived":
        raise TerminalArchiveError("archive_record_identity_invalid")
    validate_archive_record(archive_root, record)
    if not subprocess.run(
        ["git", "-C", str(archive_root), "merge-base", "--is-ancestor", archive_revision, "HEAD"],
        check=False, capture_output=True,
    ).returncode == 0:
        raise TerminalArchiveError("archive_revision_not_in_history")

    task_ref = manifest.get("task_snapshot", {})
    run_ref = manifest.get("run", {})
    if (
        not isinstance(task_ref, dict) or task_ref.get("repository") != "instance"
        or task_ref.get("branch") != "main"
        or task_ref.get("path") != f"data/producer/tasks/{run_id}/task.json"
        or not isinstance(run_ref, dict) or run_ref.get("repository") != "instance"
        or run_ref.get("branch") != "main"
        or run_ref.get("path") != f"data/producer/runs/{run_id}/run.json"
    ):
        raise TerminalArchiveError("active_manifest_reference_invalid_during_finalize")
    source_main_revision = record.get("source_main_revision")
    if not isinstance(source_main_revision, str) or not SHA.fullmatch(source_main_revision):
        raise TerminalArchiveError("archive_source_main_revision_invalid")
    if subprocess.run(
        ["git", "-C", str(main_root), "merge-base", "--is-ancestor", source_main_revision, "HEAD"],
        check=False, capture_output=True,
    ).returncode != 0:
        raise TerminalArchiveError("archive_source_main_revision_not_in_history")
    task_path = safe_path(main_root, task_ref["path"])
    run_path = safe_path(main_root, run_ref["path"])
    events_path = safe_path(main_root, f"data/producer/runs/{run_id}/events.jsonl")
    source = record.get("source", {})
    current_source = {
        "task_snapshot": hashlib.sha256(task_path.read_bytes()).hexdigest(),
        "run": hashlib.sha256(run_path.read_bytes()).hexdigest(),
        "events": hashlib.sha256(events_path.read_bytes()).hexdigest(),
    }
    if current_source != source:
        raise TerminalArchiveError("main_operational_state_changed_after_archive_prepare")

    receipt = {
        "schema_version": "1.0.0",
        "run_id": run_id,
        "archive_revision": archive_revision,
        "archive_record_path": record_path,
        "archive_record_sha256": hashlib.sha256(record_file.read_bytes()).hexdigest(),
        "source": source,
        "archive": record["archive"],
        "archived_at": record["archived_at"],
    }
    receipt_path = main_root / "data/producer/archive-receipts" / f"{run_id}.json"
    receipt_bytes = json_bytes(receipt)
    if receipt_path.exists():
        if receipt_path.read_bytes() != receipt_bytes:
            raise TerminalArchiveError("main_archive_receipt_conflict")
    else:
        atomic_write(receipt_path, receipt_bytes)

    for path in (task_path, run_path, events_path):
        path.unlink()
    for directory in (task_path.parent, run_path.parent):
        if directory.exists() and not any(directory.iterdir()):
            directory.rmdir()

    none_manifest = {
        "schema_version": "1.0.0",
        "status": "none",
        "readiness": "none",
        "blockers": [],
        "updated_at": now or utc_now(),
        "instance_repository": manifest["instance_repository"],
    }
    manifest_path = main_root / "data/producer/active-task.json"
    atomic_write(manifest_path, json_bytes(none_manifest))
    return {"status": "finalized", "run_id": run_id, "archive_revision": archive_revision}


def main() -> int:
    parser = argparse.ArgumentParser(description="Archive terminal V2 operational state before main cleanup.")
    parser.add_argument("--phase", choices=("prepare", "finalize"), required=True)
    parser.add_argument("--main-root", type=Path, required=True)
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--archive-revision")
    parser.add_argument("--now")
    args = parser.parse_args()
    try:
        if args.phase == "prepare":
            result = prepare_archive(args.main_root, args.archive_root, now=args.now)
        else:
            if not args.archive_revision:
                parser.error("--archive-revision is required for finalize")
            result = finalize_archive(args.main_root, args.archive_root, args.archive_revision, now=args.now)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, ValueError, OperationalStoreError, subprocess.CalledProcessError) as error:
        print(f"V2 terminal archive stopped safely: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
