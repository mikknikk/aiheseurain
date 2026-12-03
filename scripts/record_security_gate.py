"""Record a passed A16 gate against immutable publication IDs in canonical history."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import uuid
from pathlib import Path
from typing import Any
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.process_v2_inbox import read_events, read_json
from scripts.validate_run import validate_event_stream, validate_run_references
from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.v2_operational_store import persist_main_run_state
from scripts.v2_receiver import utc_now

EVENT_SCHEMA = ROOT / "schemas/receiver/event-v2.schema.json"
RUN_SCHEMA = ROOT / "schemas/receiver/run-v2.schema.json"
SHA = re.compile(r"^[0-9a-f]{40}$")
DIGEST = re.compile(r"^[0-9a-f]{64}$")


class SecurityGateError(ValueError):
    """The A16 result cannot be safely bound to canonical publication history."""


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_report(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or value.get("passed") is not True:
        raise SecurityGateError("required_security_report_missing_or_failed")
    return value


def _validate_revisions(software_revision: str, instance_revision: str,
                        branch_revisions: dict[str, Any]) -> None:
    if not SHA.fullmatch(software_revision) or not SHA.fullmatch(instance_revision):
        raise SecurityGateError("invalid_security_gate_revision")
    required = {"main", "raportit-inbox", "raportit-arkisto"}
    if not isinstance(branch_revisions, dict) or set(branch_revisions) != required:
        raise SecurityGateError("security_gate_branch_revision_set_invalid")
    if any(not isinstance(value, str) or not SHA.fullmatch(value) for value in branch_revisions.values()):
        raise SecurityGateError("security_gate_branch_revision_invalid")
    if branch_revisions["main"] != instance_revision:
        raise SecurityGateError("audited_main_revision_mismatch")


def record_gate(
    archive_root: Path,
    publication_manifest: Path,
    artifact_report_path: Path,
    repository_report_path: Path,
    configuration_report_path: Path,
    dependency_report_path: Path,
    *,
    phase: str,
    software_revision: str,
    instance_revision: str,
    main_root: Path | None = None,
) -> int:
    if phase not in {"pre_main", "pre_pages_deploy"}:
        raise SecurityGateError("invalid_security_gate_phase")
    repository_report = read_report(repository_report_path)
    artifact_report = read_report(artifact_report_path)
    if artifact_report.get("phase") != phase:
        raise SecurityGateError("artifact_scan_phase_mismatch")
    configuration_report = json.loads(configuration_report_path.read_text(encoding="utf-8"))
    dependency_report = read_report(dependency_report_path)
    if not isinstance(configuration_report, list) or {item.get("repository") for item in configuration_report if isinstance(item, dict)} != {"software", "instance"} or not all(
        isinstance(item, dict) and item.get("passed") is True for item in configuration_report
    ):
        raise SecurityGateError("configuration_audit_missing_or_failed")
    dependency_reports = dependency_report.get("reports")
    if not isinstance(dependency_reports, list) or not dependency_reports or dependency_report.get("manifest_count") != len(dependency_reports):
        raise SecurityGateError("dependency_audit_manifest_set_invalid")
    branch_revisions = repository_report.get("branch_revisions")
    _validate_revisions(software_revision, instance_revision, branch_revisions)
    if repository_report.get("blocking_findings") != 0 or set(repository_report.get("branches", [])) != set(branch_revisions):
        raise SecurityGateError("repository_scan_has_blocking_findings_or_incomplete_branches")
    if artifact_report.get("blocking_findings") != 0:
        raise SecurityGateError("artifact_scan_has_blocking_findings")
    if artifact_report.get("artifact_count") != len(artifact_report.get("artifacts", [])):
        raise SecurityGateError("artifact_scan_count_mismatch")

    manifest_bytes = publication_manifest.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    if not isinstance(manifest, list) or not manifest:
        raise SecurityGateError("publication_manifest_empty_or_invalid")
    publication_manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    artifact_manifest_sha = artifact_report.get("manifest_sha256")
    if not isinstance(artifact_manifest_sha, str) or not DIGEST.fullmatch(artifact_manifest_sha):
        raise SecurityGateError("artifact_manifest_digest_missing")
    if phase == "pre_main" and artifact_manifest_sha != publication_manifest_sha:
        raise SecurityGateError("pre_main_manifest_digest_mismatch")

    scanned_artifacts = artifact_report.get("artifacts")
    if not isinstance(scanned_artifacts, list):
        raise SecurityGateError("artifact_scan_entries_missing")
    by_publication = {
        item.get("publication_id"): item for item in scanned_artifacts
        if isinstance(item, dict) and isinstance(item.get("publication_id"), str)
    }
    by_path = {
        item.get("path"): item for item in scanned_artifacts
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }

    repository_sha = file_digest(repository_report_path)
    configuration_sha = file_digest(configuration_report_path)
    dependency_sha = file_digest(dependency_report_path)
    artifact_scan_sha = file_digest(artifact_report_path)
    now = utc_now()
    catalog, catalog_errors = load_schema_catalog()
    if catalog_errors:
        raise SecurityGateError("schema_catalog_invalid")

    changed = 0
    grouped: dict[str, list[dict[str, Any]]] = {}
    for entry in manifest:
        if not isinstance(entry, dict):
            raise SecurityGateError("invalid_publication_manifest_entry")
        required = ("run_id", "publication_id", "publication_request_id", "delivery_id",
                    "target_id", "path", "content_digest", "payload_sha256")
        if any(not isinstance(entry.get(key), str) or not entry[key] for key in required):
            raise SecurityGateError("publication_manifest_entry_incomplete")
        grouped.setdefault(entry["run_id"], []).append(entry)

    for run_id, entries in grouped.items():
        main_run_path = main_root / "data/producer/runs" / run_id / "run.json" if main_root else None
        is_main_run = main_run_path is not None and main_run_path.is_file()
        run_root = main_root if is_main_run else archive_root
        run_relative = f"data/producer/runs/{run_id}" if is_main_run else f"runs/{run_id}"
        run_path = run_root / run_relative / "run.json"
        event_path = run_root / run_relative / "events.jsonl"
        run = read_json(run_path)
        events = read_events(event_path)
        if run.get("run_id") != run_id or run.get("last_event_sequence") != len(events):
            raise SecurityGateError("canonical_event_history_incomplete")
        if validate_event_stream(events, run_id, last_event_sequence=len(events)):
            raise SecurityGateError("canonical_event_history_invalid")

        run_changed = 0
        for entry in entries:
            publication_id = entry["publication_id"]
            state = next((item for item in run.get("publications", [])
                          if item.get("publication_id") == publication_id), None)
            if (
                state is None
                or state.get("delivery_id") != entry["delivery_id"]
                or state.get("publication_request_id") != entry["publication_request_id"]
                or state.get("target_id") != entry["target_id"]
                or (state.get("published_path") is not None and state.get("published_path") != entry["path"])
            ):
                raise SecurityGateError("publication_state_missing_or_mismatched")
            if phase == "pre_main":
                staged = by_publication.get(publication_id)
                if not isinstance(staged, dict) or staged.get("sha256") != entry["payload_sha256"]:
                    raise SecurityGateError("publication_staging_not_in_passed_scan")
                # Multiple RSS publications can update one aggregate feed. The final
                # path entry is the exact byte sequence that apply_payloads writes.
                scanned = by_path.get(entry["path"])
                expected_artifact_sha = scanned.get("sha256") if isinstance(scanned, dict) else None
            else:
                prior_gate = next((
                    event for event in reversed(events)
                    if event.get("event_type") == "publication_validated"
                    and event.get("references", {}).get("publication_id") == publication_id
                    and event.get("details", {}).get("security_gate", {}).get("phase") == "pre_main"
                    and event.get("details", {}).get("security_gate", {}).get("publication_manifest_sha256") == publication_manifest_sha
                    and event.get("details", {}).get("security_gate", {}).get("software_revision") == software_revision
                    and event.get("details", {}).get("security_gate", {}).get("instance_revision") == instance_revision
                    and event.get("details", {}).get("security_gate", {}).get("branch_revisions") == branch_revisions
                    and event.get("details", {}).get("security_gate", {}).get("repository_scan_sha256") == repository_sha
                    and event.get("details", {}).get("security_gate", {}).get("configuration_scan_sha256") == configuration_sha
                    and event.get("details", {}).get("security_gate", {}).get("dependency_audit_sha256") == dependency_sha
                ), None)
                if prior_gate is None:
                    raise SecurityGateError("pre_main_security_gate_missing")
                prior = prior_gate["details"]["security_gate"]
                if (
                    prior.get("software_revision") != software_revision
                    or prior.get("instance_revision") != instance_revision
                    or prior.get("branch_revisions") != branch_revisions
                    or prior.get("publication_manifest_sha256") != publication_manifest_sha
                    or prior.get("repository_scan_sha256") != repository_sha
                    or prior.get("configuration_scan_sha256") != configuration_sha
                    or prior.get("dependency_audit_sha256") != dependency_sha
                ):
                    raise SecurityGateError("pre_main_security_gate_revision_mismatch")
                scanned = by_path.get(entry["path"])
                expected_artifact_sha = scanned.get("sha256") if isinstance(scanned, dict) else None
                if expected_artifact_sha != prior.get("artifact_sha256"):
                    raise SecurityGateError("pages_artifact_differs_from_pre_main_payload")
            if not isinstance(scanned, dict) or scanned.get("sha256") != expected_artifact_sha:
                raise SecurityGateError("publication_artifact_not_in_passed_scan")
            if not isinstance(expected_artifact_sha, str) or not DIGEST.fullmatch(expected_artifact_sha):
                raise SecurityGateError("publication_artifact_digest_invalid")

            duplicate = any(
                event.get("event_type") == "publication_validated"
                and event.get("references", {}).get("publication_id") == publication_id
                and event.get("details", {}).get("security_gate", {}).get("phase") == phase
                and event.get("details", {}).get("security_gate", {}).get("artifact_manifest_sha256") == artifact_manifest_sha
                and event.get("details", {}).get("security_gate", {}).get("publication_manifest_sha256") == publication_manifest_sha
                and event.get("details", {}).get("security_gate", {}).get("artifact_sha256") == expected_artifact_sha
                and event.get("details", {}).get("security_gate", {}).get("software_revision") == software_revision
                and event.get("details", {}).get("security_gate", {}).get("instance_revision") == instance_revision
                and event.get("details", {}).get("security_gate", {}).get("branch_revisions") == branch_revisions
                and event.get("details", {}).get("security_gate", {}).get("repository_scan_sha256") == repository_sha
                and event.get("details", {}).get("security_gate", {}).get("configuration_scan_sha256") == configuration_sha
                and event.get("details", {}).get("security_gate", {}).get("dependency_audit_sha256") == dependency_sha
                for event in events
            )
            if duplicate:
                continue

            gate = {
                "phase": phase,
                "status": "passed",
                "software_revision": software_revision,
                "instance_revision": instance_revision,
                "branch_revisions": branch_revisions,
                "repository_scan_sha256": repository_sha,
                "configuration_scan_sha256": configuration_sha,
                "dependency_audit_sha256": dependency_sha,
                "publication_manifest_sha256": publication_manifest_sha,
                "artifact_manifest_sha256": artifact_manifest_sha,
                "artifact_scan_sha256": artifact_scan_sha,
                "artifact_sha256": expected_artifact_sha,
            }
            event = {
                "event_id": str(uuid.uuid4()),
                "run_id": run_id,
                "sequence": len(events) + 1,
                "event_type": "publication_validated",
                "occurred_at": now,
                "actor": {"type": "system"},
                "references": {
                    "publication_id": publication_id,
                    "publication_request_id": entry["publication_request_id"],
                    "delivery_id": entry["delivery_id"],
                    "target_id": entry["target_id"],
                },
                "details": {
                    "path": entry["path"],
                    "content_digest": entry["content_digest"],
                    "security_gate": gate,
                },
            }
            if validate_data(event, EVENT_SCHEMA, catalog, "a16_security_gate"):
                raise SecurityGateError("security_gate_event_schema_invalid")
            events.append(event)
            changed += 1
            run_changed += 1

        if run_changed == 0:
            continue
        run["last_event_sequence"] = len(events)
        run["updated_at"] = now
        if validate_data(run, RUN_SCHEMA, catalog, "a16_security_gate_run"):
            raise SecurityGateError("security_gate_run_schema_invalid")
        if validate_run_references(run):
            raise SecurityGateError("security_gate_run_references_invalid")
        if validate_event_stream(events, run_id, last_event_sequence=len(events)):
            raise SecurityGateError("security_gate_event_history_invalid")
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
    parser = argparse.ArgumentParser(description="Persist successful A16 gate evidence in canonical V2 history.")
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--main-root", type=Path)
    parser.add_argument("--publication-manifest", type=Path, required=True)
    parser.add_argument("--artifact-report", type=Path, required=True)
    parser.add_argument("--repository-report", type=Path, required=True)
    parser.add_argument("--configuration-report", type=Path, required=True)
    parser.add_argument("--dependency-report", type=Path, required=True)
    parser.add_argument("--phase", choices=("pre_main", "pre_pages_deploy"), required=True)
    parser.add_argument("--software-revision", required=True)
    parser.add_argument("--instance-revision", required=True)
    args = parser.parse_args()
    count = record_gate(
        args.archive_root, args.publication_manifest, args.artifact_report,
        args.repository_report, args.configuration_report, args.dependency_report,
        phase=args.phase, software_revision=args.software_revision,
        instance_revision=args.instance_revision, main_root=args.main_root,
    )
    print(json.dumps({"events_recorded": count, "phase": args.phase}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, json.JSONDecodeError, SecurityGateError) as error:
        raise SystemExit("A16-portin tuloksen kirjaaminen pysäytettiin turvallisesti: " + str(error))
