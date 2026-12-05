"""Prepare immutable publication intents and payloads before any public write.

The workflow commits the updated run/event state to arkisto first.
Only after that CAS commit succeeds may it apply the staged payloads to main.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

# This file is also executed directly from an external working directory in CI.
# Add the software repository root so its internal `scripts` package is importable.
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.publication_adapters import register_html_adapter, register_rss_adapter
from scripts.v2_publication import AdapterRegistry, PublicationError, prepare_publications
from scripts.process_v2_inbox import read_events, read_json
from scripts.v2_operational_store import persist_main_run_state
from scripts.v2_receiver import ReceiverError, safe_path, utc_now


def default_registry() -> AdapterRegistry:
    registry = AdapterRegistry()
    register_html_adapter(registry)
    register_rss_adapter(registry)
    return registry


def _copy_archived_delivery(archive_root: Path, delivery: dict[str, Any], run_id: str, temp_root: Path) -> Path:
    delivery_id = delivery.get("delivery_id")
    if not isinstance(delivery_id, str):
        raise PublicationError("delivery_id_missing")
    archived = archive_root / "deliveries" / run_id / delivery_id
    if not archived.is_dir() or archived.is_symlink():
        raise PublicationError("archived_delivery_missing")
    staging = temp_root / "deliveries" / delivery_id
    for artifact in delivery.get("artifacts", []):
        relative = artifact.get("path")
        prefix = f"deliveries/{delivery_id}/"
        if not isinstance(relative, str) or not relative.startswith(prefix):
            raise PublicationError("artifact_path_not_in_delivery")
        suffix = relative[len(prefix):]
        source = safe_path(archived, suffix)
        destination = staging / suffix
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    return temp_root


def persist_publication_intent(archive_root: Path, entry: dict[str, Any]) -> None:
    """Persist an immutable publication intent without archiving the active run."""
    publication_id = entry.get("publication_id")
    if not isinstance(publication_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", publication_id):
        raise PublicationError("invalid_publication_id")
    record = {
        "schema_version": "1.0.0",
        "run_id": entry["run_id"],
        "publication_id": publication_id,
        "publication_request_id": entry["publication_request_id"],
        "delivery_id": entry["delivery_id"],
        "target_id": entry["target_id"],
        "format": entry["format"],
        "path": entry["path"],
        "payload_sha256": entry["payload_sha256"],
        "payload_digest": entry["payload_digest"],
        "content_digest": entry["content_digest"],
    }
    relative = f"publication-intents/{publication_id}.json"
    destination = safe_path(archive_root, relative, must_exist=False)
    destination.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if destination.exists():
        existing_bytes = destination.read_bytes()
        try:
            existing = json.loads(existing_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise PublicationError("publication_intent_invalid") from error
        # An RSS intent identifies one immutable GUID item, while its staged
        # payload is the complete feed. The feed digest necessarily changes
        # when later items are appended, so only the logical item digest and
        # publication identity are immutable for RSS.
        immutable_fields = (
            "schema_version", "run_id", "publication_id",
            "publication_request_id", "delivery_id", "target_id",
            "format", "path", "content_digest",
        )
        if any(existing.get(field) != record.get(field) for field in immutable_fields):
            raise PublicationError("publication_intent_immutable_conflict")
        if record["format"] != "rss" and any(
            existing.get(field) != record.get(field)
            for field in ("payload_sha256", "payload_digest")
        ):
            raise PublicationError("publication_intent_immutable_conflict")
        expected_bytes = existing_bytes
    else:
        destination.write_bytes(encoded)
        expected_bytes = encoded
    if destination.read_bytes() != expected_bytes:
        raise PublicationError("publication_intent_readback_mismatch")


def prepare_all(
    archive_root: Path,
    public_root: Path,
    payload_root: Path,
    manifest_path: Path,
    main_root: Path | None = None,
) -> list[dict[str, Any]]:
    registry = default_registry()
    payload_root.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, Any]] = []
    working_content_by_target: dict[str, bytes] = {}
    working_content_by_publication: dict[str, bytes] = {}
    superseded_by_delivery: dict[str, dict[str, str]] = {}
    archive_run_paths = sorted((archive_root / "runs").glob("*/run.json"))
    main_run_paths = sorted((main_root / "data/producer/runs").glob("*/run.json")) if main_root else []
    run_paths = archive_run_paths + main_run_paths
    main_run_path_set = set(main_run_paths)
    def run_root_for(path: Path) -> Path:
        return main_root if main_root is not None and path in main_run_path_set else archive_root
    # Seed adapter state from all existing public publication records, not only
    # the current run. This is required for RSS feeds accumulated across runs.
    for historical_path in run_paths:
        historical = read_json(historical_path)
        for state in historical.get("publications", []):
            target_id = state.get("target_id")
            publication_id = state.get("publication_id")
            delivery_ref = state.get("delivery_id")
            path = state.get("published_path")
            if isinstance(delivery_ref, str) and isinstance(target_id, str) and isinstance(publication_id, str):
                superseded_by_delivery.setdefault(delivery_ref, {})[target_id] = publication_id
            if not isinstance(path, str):
                continue
            try:
                current_content = safe_path(public_root, path).read_bytes()
            except (ReceiverError, OSError):
                continue
            if isinstance(target_id, str):
                working_content_by_target[target_id] = current_content
            if isinstance(publication_id, str):
                working_content_by_publication[publication_id] = current_content

    for run_path in run_paths:
        run_root = run_root_for(run_path)
        safe_path(run_root, run_path.relative_to(run_root).as_posix())
        run = read_json(run_path)
        run_id = run.get("run_id")
        delivery_id = run.get("accepted_delivery_id")
        if not isinstance(run_id, str) or run_id != run_path.parent.name:
            raise PublicationError("run_directory_id_mismatch")
        if not isinstance(delivery_id, str):
            continue
        receipt = next(
            (item for item in run.get("deliveries", [])
             if item.get("delivery_id") == delivery_id and item.get("status") == "accepted"),
            None,
        )
        if receipt is None:
            continue
        delivery_dir = archive_root / "deliveries" / run_id / delivery_id
        try:
            delivery_file = safe_path(archive_root, f"deliveries/{run_id}/{delivery_id}/delivery.json")
        except ReceiverError as error:
            raise PublicationError("archived_delivery_metadata_missing") from error
        delivery = read_json(delivery_file)
        if delivery.get("delivery_id") != delivery_id or delivery.get("run_id") != run_id:
            raise PublicationError("archived_delivery_run_reference_mismatch")
        if not delivery.get("publication_requests"):
            continue
        task_ref = run.get("task_request", {})
        if (
            not isinstance(task_ref, dict)
            or task_ref.get("repository") != "instance"
            or task_ref.get("path") != "data/producer/tehtava.json"
        ):
            raise PublicationError("task_snapshot_reference_invalid")
        task_path = (
            "data/producer/tehtava.json" if run_root is main_root
            else f"tasks/{run_id}/task.json"
        )
        task_file = safe_path(run_root, task_path)
        task = read_json(task_file)
        if task.get("run_id") != run_id:
            raise PublicationError("task_snapshot_run_id_mismatch")
        event_relative = (
            f"data/producer/runs/{run_id}/events.jsonl" if run_root is main_root
            else f"runs/{run_id}/events.jsonl"
        )
        event_path = safe_path(run_root, event_relative, must_exist=False)
        events = read_events(event_path)
        existing_by_target = dict(working_content_by_target)
        existing_by_publication = dict(working_content_by_publication)

        with tempfile.TemporaryDirectory(prefix="aiheseurain-publication-") as temp:
            artifact_root = _copy_archived_delivery(archive_root, delivery, run_id, Path(temp))
            result = prepare_publications(
                delivery, task, run, artifact_root, registry,
                prior_events=events,
                existing_content_by_target=existing_by_target,
                existing_content_by_publication=existing_by_publication,
                superseded_publications_by_delivery=superseded_by_delivery,
                occurred_at=utc_now(),
            )
        if result["events"]:
            full_events = events + result["events"]
            if run_root is main_root:
                persist_main_run_state(main_root, result["run"], full_events)
            else:
                run_path.write_text(json.dumps(result["run"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                event_path.write_text(
                    "".join(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"
                            for event in full_events),
                    encoding="utf-8",
                )
        for plan in result["plans"]:
            payload_file = payload_root / f"{plan.publication_id}.payload"
            payload_file.write_bytes(plan.payload.content)
            entry = {
                "run_id": run_id,
                "publication_id": plan.publication_id,
                "publication_request_id": plan.publication_request_id,
                "delivery_id": plan.delivery_id,
                "target_id": plan.target_id,
                "format": plan.format,
                "path": plan.payload.path,
                "payload_file": str(payload_file),
                "payload_sha256": hashlib.sha256(plan.payload.content).hexdigest(),
                "payload_digest": plan.payload_digest,
                "content_digest": plan.content_digest,
                "already_published": plan.already_published,
            }
            manifest.append(entry)
            persist_publication_intent(archive_root, entry)
            if getattr(registry.resolve(plan.format), "accumulates_existing_content", False):
                working_content_by_target[plan.target_id] = plan.payload.content
            else:
                working_content_by_publication[plan.publication_id] = plan.payload.content

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def apply_payloads(manifest_path: Path, payload_root: Path, public_root: Path) -> list[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    final_by_path: dict[str, dict[str, Any]] = {}
    for entry in manifest:
        final_by_path[entry["path"]] = entry
    written: list[str] = []
    for path, entry in sorted(final_by_path.items()):
        source = Path(entry["payload_file"])
        if source.parent.resolve() != payload_root.resolve():
            raise PublicationError("payload_file_outside_staging")
        content = source.read_bytes()
        if hashlib.sha256(content).hexdigest() != entry["payload_sha256"]:
            raise PublicationError("staged_payload_digest_mismatch")
        destination = safe_path(public_root, path, must_exist=False)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and destination.read_bytes() == content:
            continue
        destination.write_bytes(content)
        if destination.read_bytes() != content:
            raise PublicationError("public_write_readback_mismatch")
        written.append(path)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare and apply V2 public publication payloads.")
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--main-root", type=Path)
    parser.add_argument("--public-root", type=Path, required=True)
    parser.add_argument("--payload-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.apply:
        paths = apply_payloads(args.manifest, args.payload_root, args.public_root)
        print(json.dumps({"written_paths": paths}))
    else:
        entries = prepare_all(args.archive_root, args.public_root, args.payload_root, args.manifest, main_root=args.main_root)
        print(json.dumps({"publication_count": len(entries)}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, ReceiverError) as error:
        raise SystemExit(f"Julkaisun valmistelu pysäytettiin turvallisesti: {error}")
