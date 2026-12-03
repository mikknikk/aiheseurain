"""V2-toimitusten turvallinen vastaanotto ja arkistoinnin apufunktiot.

Moduuli on tiedostojärjestelmäpohjainen ja tarkoitettu kutsuttavaksi
vastaanottajan sarjallistetusta Git-työnkulusta. Se ei tee Git-kirjoituksia.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import stat
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from scripts.validate_delivery import validate_delivery_references
from scripts.validate_run import validate_event_stream
from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.task_queue import schedule_retry, start_scheduled_retry, parse_time

ROOT = Path(__file__).resolve().parents[1]
DELIVERY_SCHEMA = ROOT / "schemas/delivery/delivery-metadata-v2.schema.json"
TASK_SCHEMA = ROOT / "schemas/task/task-request-v2.schema.json"
RUN_SCHEMA = ROOT / "schemas/receiver/run-v2.schema.json"
EVENT_SCHEMA = ROOT / "schemas/receiver/event-v2.schema.json"

# Nämä ovat turvallisuusrajoja, eivät aihe- tai liiketoimintakohtaisia oletuksia.
DEFAULT_LIMITS = {"max_files": 500, "max_file_bytes": 10_000_000, "max_total_bytes": 50_000_000}
SECRET_PATTERNS = (
    (re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "critical", "private_key"),
    (re.compile(rb"(?i)gh[pousr]_[A-Za-z0-9]{20,}"), "critical", "github_token"),
    (re.compile(rb"(?i)\bhttp://"), "warning", "insecure_http_url"),
    (re.compile(rb"(?i)\b(?:TODO|FIXME|TBD)\b"), "note", "placeholder_marker"),
    (re.compile(rb"(?i)github_pat_[A-Za-z0-9_]{20,}"), "critical", "github_token"),
    (re.compile(rb"(?i)AKIA[0-9A-Z]{16}"), "high", "cloud_access_key"),
    (re.compile(rb"(?i)\b(?:javascript|vbscript)\s*:"), "high", "unsafe_url_scheme"),
    (re.compile(rb"(?i)\bdata\s*:\s*text/html"), "high", "unsafe_data_url"),
    (re.compile(rb"(?i)\bfile\s*://"), "high", "file_url"),
    (re.compile(rb"(?i)(?:api[_-]?key|access[_-]?token|password|passwd|secret)\s*[:=]\s*['\"]?[^\s'\";,]{8,}"), "high", "credential_assignment"),
)
PRIVATE_FIELD_NAMES = {"email", "phone", "address", "date_of_birth", "national_id", "personal_id", "password", "api_key", "access_token", "secret"}


class ReceiverError(ValueError):
    """Toimitus pysäytetään turvallisesti."""


def utc_now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def safe_path(root: Path, relative: str, *, must_exist: bool = True) -> Path:
    """Ratkaise vain juuren sisäinen POSIX-polku; hylkää linkit ja erikoistiedostot."""
    if not isinstance(relative, str) or not relative or "\\" in relative or "\x00" in relative:
        raise ReceiverError("invalid_path")
    raw_parts = relative.split("/")
    pure = PurePosixPath(relative)
    if pure.is_absolute() or any(part in ("", ".", "..") for part in raw_parts):
        raise ReceiverError("path_traversal")
    base = root.resolve()
    candidate = base
    for part in pure.parts:
        candidate = candidate / part
        try:
            mode = candidate.lstat().st_mode
        except FileNotFoundError:
            if must_exist:
                raise ReceiverError("missing_file")
            continue
        if stat.S_ISLNK(mode):
            raise ReceiverError("symlink_not_allowed")
    resolved = candidate.resolve(strict=must_exist)
    if resolved != base and base not in resolved.parents:
        raise ReceiverError("path_escape")
    if must_exist and not resolved.is_file():
        raise ReceiverError("not_regular_file")
    return resolved


def _scan_bytes(data: bytes, path: str) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for pattern, severity, code in SECRET_PATTERNS:
        if pattern.search(data):
            findings.append({"severity": severity, "code": code, "path": path})
    return findings


def _scan_structured(value: Any, path: str = "$") -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).lower()
            if normalized in PRIVATE_FIELD_NAMES:
                findings.append({"severity": "high", "code": "private_field", "path": f"{path}.{key}"})
            findings.extend(_scan_structured(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            findings.extend(_scan_structured(child, f"{path}[{index}]"))
    return findings


def verify_artifacts(delivery: dict[str, Any], instance_root: Path,
                     limits: dict[str, int] | None = None) -> tuple[list[dict[str, Any]], list[str]]:
    """Tarkista manifestin polut, koot, SHA-256 ja sisältö ilman tiedostojen muuttamista."""
    limits = {**DEFAULT_LIMITS, **(limits or {})}
    artifacts = delivery.get("artifacts", [])
    if len(artifacts) > limits["max_files"]:
        return [], ["artifact_count_limit"]
    checks: list[dict[str, Any]] = []
    errors: list[str] = []
    total = 0
    for artifact in artifacts:
        path_text = artifact.get("path", "")
        try:
            if artifact.get("repository") != "instance":
                errors.append(f"{path_text}:unsupported_artifact_repository")
                continue
            path = safe_path(instance_root, path_text)
            size = path.stat().st_size
            total += size
            if size > limits["max_file_bytes"]:
                errors.append(f"{path_text}:file_size_limit")
                continue
            if size != artifact.get("size_bytes"):
                errors.append(f"{path_text}:size_mismatch")
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != artifact.get("sha256"):
                errors.append(f"{path_text}:sha256_mismatch")
                continue
            data = path.read_bytes()
            findings = _scan_bytes(data, path_text)
            blocking = [item for item in findings if item["severity"] in ("critical", "high")]
            warnings = [item for item in findings if item["severity"] == "warning"]
            notes = [item for item in findings if item["severity"] == "note"]
            errors.extend(f"{path_text}:{item['code']}:{item['severity']}" for item in blocking)
            errors.extend(f"{path_text}:warning:{item['code']}" for item in warnings)
            errors.extend(f"{path_text}:note:{item['code']}" for item in notes)
            if blocking:
                continue
            if artifact.get("media_type") in ("application/json", "application/ld+json"):
                try:
                    parsed = json.loads(data.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    errors.append(f"{path_text}:invalid_json")
                    continue
                structured = _scan_structured(parsed)
                if structured:
                    errors.extend(f"{path_text}:{item['code']}:{item['severity']}" for item in structured)
                    continue
            elif artifact.get("media_type") in ("application/xml", "text/xml", "image/svg+xml"):
                try:
                    ET.fromstring(data)
                except ET.ParseError:
                    errors.append(f"{path_text}:invalid_xml")
                    continue
            checks.append({"artifact_id": artifact.get("artifact_id"), "status": "passed"})
        except (OSError, ReceiverError) as error:
            errors.append(f"{path_text}:{error}")
    if total > limits["max_total_bytes"]:
        errors.append("artifact_total_size_limit")
    return checks, errors


def _event(run_id: str, sequence: int, event_type: str, occurred_at: str,
           *, delivery_id: str | None = None, proposal_id: str | None = None,
           attempt_id: str | None = None, actor: dict[str, str] | None = None,
           details: dict[str, Any] | None = None) -> dict[str, Any]:
    references = {}
    if delivery_id:
        references["delivery_id"] = delivery_id
    if proposal_id:
        references["proposal_id"] = proposal_id
    if attempt_id:
        references["attempt_id"] = attempt_id
    return {
        "event_id": str(uuid.uuid4()), "run_id": run_id, "sequence": sequence,
        "event_type": event_type, "occurred_at": occurred_at,
        "actor": actor or {"type": "system"}, "references": references, "details": details or {},
    }


def _task_reference_matches(delivery: dict[str, Any], task: dict[str, Any]) -> bool:
    task_class = task.get("task_class")
    if delivery.get("task_class") != task_class:
        return False
    if task_class == "tracking":
        expected = {key: task.get(key) for key in ("tracking_id", "topic_id", "task_type")}
    elif task_class == "production":
        expected = {key: task.get(key) for key in ("production_task_id", "task_type", "topic_id") if key in task}
    elif task_class == "maintenance":
        expected = {key: task.get(key) for key in ("maintenance_task_id", "maintenance_type_id", "scope", "trigger") if key in task}
    else:
        return False
    expected = {key: value for key, value in expected.items() if value is not None}
    actual = delivery.get("task_ref")
    if not isinstance(actual, dict):
        return False
    # The delivery carries the canonical topic identifier for publication.
    # Older immutable task snapshots may not yet contain topic_id; all fields
    # present in the snapshot must still match exactly.
    expected_keys = set(expected)
    if task_class == "production" and delivery.get("schema_version") == "2.1.0":
        expected_keys.add("topic_id")
    return set(actual) == expected_keys and all(actual.get(key) == value for key, value in expected.items())


def verify_delivery_package(delivery: dict[str, Any], inbox_root: Path,
                            delivery_path: str, limits: dict[str, int] | None = None) -> list[str]:
    """Varmista, että inbox-paketti sisältää vain manifestin ja ilmoitetut artefaktit."""
    limits = {**DEFAULT_LIMITS, **(limits or {})}
    delivery_id = delivery.get("delivery_id")
    expected_metadata_path = f"deliveries/{delivery_id}/delivery.json"
    if delivery_path != expected_metadata_path:
        return ["delivery_metadata_path_mismatch"]
    try:
        metadata_file = safe_path(inbox_root, delivery_path)
        stored = json.loads(metadata_file.read_text(encoding="utf-8"))
    except (OSError, ValueError, ReceiverError) as error:
        return [f"delivery_metadata_unreadable:{error}"]
    if stored != delivery:
        return ["delivery_metadata_content_mismatch"]
    package_root = metadata_file.parent
    expected = {delivery_path}
    for artifact in delivery.get("artifacts", []):
        path = artifact.get("path", "")
        if not path.startswith(f"deliveries/{delivery_id}/artifacts/"):
            return [f"{path}:artifact_outside_delivery_package"]
        expected.add(path)
    actual: set[str] = set()
    total = 0
    for path in package_root.rglob("*"):
        if path.is_symlink():
            return [f"{path.relative_to(inbox_root).as_posix()}:symlink_not_allowed"]
        if path.is_file():
            relative = path.relative_to(inbox_root).as_posix()
            actual.add(relative)
            total += path.stat().st_size
            if path.stat().st_size > limits["max_file_bytes"]:
                return [f"{relative}:file_size_limit"]
        elif not path.is_dir():
            return [f"{path.relative_to(inbox_root).as_posix()}:unsupported_file_type"]
    if len(actual) > limits["max_files"] + 1:
        return ["delivery_package_file_count_limit"]
    if total > limits["max_total_bytes"]:
        return ["delivery_package_total_size_limit"]
    if actual != expected:
        return ["delivery_package_manifest_mismatch"]
    return []


def validate_delivery_packet(delivery: dict[str, Any], task: dict[str, Any],
                             run: dict[str, Any], instance_root: Path,
                             *, limits: dict[str, int] | None = None) -> dict[str, Any]:
    """Yhdistä skeema-, revisio-, tehtäväluokka-, viittaus- ja artefaktitarkistukset."""
    catalog, catalog_errors = load_schema_catalog()
    errors: list[str] = []
    if catalog_errors:
        errors.extend(f"schema_catalog:{item}" for item in catalog_errors)
    errors.extend(validate_data(task, TASK_SCHEMA, catalog, "task_request"))
    errors.extend(validate_data(run, RUN_SCHEMA, catalog, "run"))
    errors.extend(validate_data(delivery, DELIVERY_SCHEMA, catalog, "delivery"))
    if delivery.get("run_id") != run.get("run_id") or delivery.get("run_id") != task.get("run_id"):
        errors.append("run_id_mismatch")
    if delivery.get("software_revision") != run.get("software_revision") or delivery.get("software_revision") != task.get("software_revision"):
        errors.append("software_revision_mismatch")
    if delivery.get("instance_revision") != run.get("instance_revision") or delivery.get("instance_revision") != task.get("instance_revision"):
        errors.append("instance_revision_mismatch")
    if not _task_reference_matches(delivery, task):
        errors.append("task_class_or_task_ref_mismatch")
    # Tehtävä–run–toimitus-revisioiden yhtäpitävyys tarkistetaan yllä kerran.
    # Tämä funktio tarkistaa sen jälkeen vain toimituksen sisäiset viittaukset.
    errors.extend(validate_delivery_references(delivery))
    artifact_checks, artifact_errors = verify_artifacts(delivery, instance_root, limits)
    artifact_warnings = [item for item in artifact_errors if ":warning:" in item]
    artifact_notes = [item for item in artifact_errors if ":note:" in item]
    artifact_blockers = [item for item in artifact_errors if ":warning:" not in item and ":note:" not in item]
    errors.extend(artifact_blockers)
    serialized = json.dumps(delivery, ensure_ascii=False, sort_keys=True).encode("utf-8")
    findings = _scan_structured(delivery) + _scan_bytes(serialized, "delivery.json")
    errors.extend(f"delivery:{item['code']}:{item['severity']}" for item in findings if item["severity"] in ("critical", "high"))
    warnings = [f"delivery:{item['code']}:{item['severity']}" for item in findings if item["severity"] == "warning"]
    warnings.extend(artifact_warnings)
    notes = [f"delivery:{item['code']}:{item['severity']}" for item in findings if item["severity"] == "note"]
    notes.extend(artifact_notes)
    artifact_failed = bool(artifact_blockers) or any(item["severity"] in ("critical", "high") for item in findings)
    return {
        "status": "passed" if not errors else "failed",
        "checks": [
            {"check_id": "delivery-schema-and-task", "status": "passed" if not errors else "failed"},
            {"check_id": "artifact-integrity-and-security", "status": "failed" if artifact_failed else "passed"},
        ],
        "artifact_checks": artifact_checks,
        "errors": errors,
        "warnings": warnings,
        "notes": notes,
    }


def receive_delivery(delivery: dict[str, Any], task: dict[str, Any], run: dict[str, Any],
                     *, delivery_path: str, delivery_revision: str, instance_root: Path,
                     prior_events: list[dict[str, Any]] | None = None,
                     all_runs: list[dict[str, Any]] | None = None,
                     received_at: str | None = None, limits: dict[str, int] | None = None,
                     require_handoff: bool = False) -> dict[str, Any]:
    """Tuota uusi run- ja tapahtumaversio. Kutsu tämä vain sarjallistetussa käsittelijässä."""
    received_at = received_at or utc_now()
    delivery_id = delivery.get("delivery_id")
    if not delivery_id:
        raise ReceiverError("missing_delivery_id")
    digest = hashlib.sha256(json.dumps(delivery, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    history = prior_events or []
    prior = next((item for item in run.get("deliveries", []) if item.get("delivery_id") == delivery_id), None)
    handoff_event = next((event for event in history
                          if event.get("event_type") == "producer_delivery_handoff"
                          and event.get("references", {}).get("delivery_id") == delivery_id), None)
    claim = run.get("producer_claim", {})
    handoff_matches = bool(
        handoff_event
        and handoff_event.get("references", {}).get("attempt_id") == claim.get("claim_id")
        and handoff_event.get("actor", {}).get("id") == claim.get("owner_id")
        and handoff_event.get("references", {}).get("revision") == delivery_revision
        and handoff_event.get("details", {}).get("head_sha") == delivery_revision
        and handoff_event.get("details", {}).get("path") == delivery_path
        and handoff_event.get("details", {}).get("content_digest") == digest
        and prior
        and prior.get("revision") == delivery_revision
        and prior.get("path") == delivery_path
        and prior.get("status") == "received"
        and prior.get("validation_status") == "pending"
    )
    if require_handoff:
        if not handoff_event and not prior:
            return {"status": "handoff_pending", "run": run, "events": [], "validation": run.get("validation", {})}
        if not handoff_event or not prior:
            raise ReceiverError("producer_handoff_receipt_inconsistent")
        if claim.get("status") != "completed" or run.get("producer_status") not in {"success", "partial"}:
            raise ReceiverError("producer_handoff_not_completed")
        if not handoff_matches or run.get("producer_status") != delivery.get("class_result", {}).get("result_status"):
            prior = {"delivery_id": delivery_id}
    if prior:
        prior_event = next((event for event in history if event.get("event_type") == "delivery_received"
                            and event.get("references", {}).get("delivery_id") == delivery_id), None)
        prior_digest = (prior_event or {}).get("details", {}).get("content_digest")
        if (
            prior_event and prior_digest == digest
            and (not require_handoff or prior_event.get("details", {}).get("head_sha") == delivery_revision)
        ):
            return {"status": "duplicate", "run": run, "events": [], "validation": run.get("validation", {})}
        if not handoff_matches:
            prior_conflict = next((event for event in history
                                   if event.get("event_type") == "delivery_conflict_detected"
                                   and event.get("references", {}).get("delivery_id") == delivery_id
                                   and event.get("details", {}).get("content_digest") == digest
                                   and event.get("details", {}).get("head_sha") == delivery_revision), None)
            if prior_conflict:
                return {"status": "conflict_duplicate", "run": run, "events": [],
                        "validation": {"status": "failed", "errors": ["delivery_id_content_conflict"]}}
            event = _event(run["run_id"], int(run.get("last_event_sequence", 0)) + 1,
                           "delivery_conflict_detected", received_at, delivery_id=delivery_id,
                           details={
                               "reason": "same_delivery_id_different_content",
                               "head_sha": delivery_revision,
                               "content_digest": digest,
                               "path": f"delivery-conflicts/{run['run_id']}/{delivery_id}/{delivery_revision}/delivery.json",
                           })
            conflicted = json.loads(json.dumps(run))
            conflicted["last_event_sequence"] = event["sequence"]
            conflicted["updated_at"] = received_at
            conflicted["validation"] = {
                "status": "failed",
                "checks": [{"check_id": "delivery-id-conflict", "status": "failed"}],
                "errors": [{"type": "delivery_conflict", "message": "Same delivery_id was received with different content."}],
            }
            if validate_data(event, EVENT_SCHEMA, load_schema_catalog()[0], "conflict_event"):
                raise ReceiverError("conflict_event_invalid")
            if validate_event_stream(history + [event], run["run_id"], last_event_sequence=event["sequence"]):
                raise ReceiverError("conflict_event_sequence_invalid")
            return {"status": "conflict", "run": conflicted, "events": [event], "validation": {"status": "failed", "errors": ["delivery_id_content_conflict"]}}

    late = parse_time(received_at) >= parse_time(run["deadline_at"]) or run.get("task_lifecycle") == "expired"
    later_runs = []
    if late:
        reference = run.get("task_ref", {})
        for candidate in all_runs or []:
            if candidate.get("run_id") == run.get("run_id"):
                continue
            if candidate.get("task_ref") == reference and parse_time(candidate.get("issued_at", run["issued_at"])) > parse_time(run["issued_at"]):
                later_runs.append(candidate)
    package_errors = verify_delivery_package(delivery, instance_root, delivery_path, limits)
    validation = validate_delivery_packet(delivery, task, run, instance_root, limits=limits)
    supersedes_delivery_id = delivery.get("supersedes_delivery_id")
    if supersedes_delivery_id and not any(
        item.get("delivery_id") == supersedes_delivery_id and item.get("status") == "accepted"
        for item in run.get("deliveries", [])
    ):
        validation["status"] = "failed"
        validation["errors"].append("supersedes_delivery_not_accepted")
    validation["errors"].extend(package_errors)
    if package_errors:
        validation["status"] = "failed"
        validation["checks"][1]["status"] = "failed"
    if late and later_runs:
        validation["status"] = "failed"
        validation["checks"][0]["status"] = "failed"
        validation["errors"].append("late_delivery_after_newer_run")
    updated = json.loads(json.dumps(run))
    events: list[dict[str, Any]] = []
    sequence = int(updated.get("last_event_sequence", 0))
    events.append(_event(run["run_id"], sequence + 1, "delivery_received", received_at,
                         delivery_id=delivery_id, details={"head_sha": delivery_revision, "content_digest": digest}))
    sequence += 1
    events.append(_event(run["run_id"], sequence + 1, "validation_started", received_at,
                         delivery_id=delivery_id))
    sequence += 1
    accepted = validation["status"] == "passed"
    needs_warning_review = accepted and bool(validation.get("warnings"))
    proposal_id = str(uuid.uuid4()) if needs_warning_review else None
    receipt = {
        "delivery_id": delivery_id, "path": f"deliveries/{run['run_id']}/{delivery_id}/delivery.json", "revision": delivery_revision,
        "received_at": received_at,
        "status": "received" if needs_warning_review else ("accepted" if accepted else "rejected"),
        "validation_status": "passed" if accepted else "failed",
        **({"supersedes_delivery_id": supersedes_delivery_id} if supersedes_delivery_id else {}),
    }
    if prior:
        receipt["received_at"] = prior.get("received_at", received_at)
        updated["deliveries"] = [
            receipt if item.get("delivery_id") == delivery_id else item
            for item in updated.get("deliveries", [])
        ]
    else:
        updated.setdefault("deliveries", []).append(receipt)
    updated["validation"] = {
        "status": validation["status"],
        "checks": validation["checks"],
        "errors": [{"type": "delivery_validation", "message": str(error)[:4000]} for error in validation["errors"]],
        "warnings": [{"type": "security_warning", "message": str(warning)[:4000]} for warning in validation.get("warnings", [])],
        "notes": [{"type": "informational_finding", "message": str(note)[:4000]} for note in validation.get("notes", [])],
    }
    updated["receiver_status"] = "received" if needs_warning_review else ("accepted" if accepted else "rejected")
    if accepted:
        producer_result = delivery.get("class_result", {}).get("result_status")
        updated["producer_status"] = producer_result
        updated.pop("retry_state", None)
        if needs_warning_review:
            updated.pop("accepted_delivery_id", None)
            updated["approval"].append({
                "proposal_id": proposal_id,
                "status": "pending",
                "content_sha256": digest,
                "revision": delivery_revision,
            })
            if late:
                updated["task_lifecycle"] = "expired"
                updated["outcome"] = "timed_out"
            else:
                updated["task_lifecycle"] = "waiting_approval"
                updated.pop("outcome", None)
                updated.pop("completed_at", None)
        else:
            if supersedes_delivery_id:
                # A run has one current accepted delivery. Preserve all prior
                # accepted receipts as superseded history when a correction
                # becomes the new accepted delivery.
                prior_ids = {
                    item.get("delivery_id")
                    for item in updated["deliveries"]
                    if item.get("delivery_id") != delivery_id
                    and item.get("status") == "accepted"
                }
                for prior_receipt in updated["deliveries"]:
                    if prior_receipt.get("delivery_id") in prior_ids:
                        prior_receipt["status"] = "superseded"
                for publication in updated.get("publications", []):
                    if publication.get("delivery_id") in prior_ids:
                        publication["status"] = "superseded"
            updated["accepted_delivery_id"] = delivery_id
            updated["artifacts"] = [
                {"delivery_id": delivery_id, "artifact_id": item["artifact_id"]}
                for item in delivery.get("artifacts", [])
            ]
            pending_approvals = (
                delivery.get("class_result", {}).get("approval", [])
                if delivery.get("task_class") == "maintenance" else []
            )
            needs_approval = any(item.get("decision") == "pending" for item in pending_approvals)
            if not late:
                updated["task_lifecycle"] = "waiting_approval" if needs_approval else "completed"
                updated["outcome"] = producer_result
                updated["completed_at"] = delivery.get("result", {}).get("completed_at")
            else:
                updated["task_lifecycle"] = "expired"
                updated["outcome"] = "timed_out"
    event_type = "validation_passed" if accepted else "validation_failed"
    events.append(_event(run["run_id"], sequence + 1, event_type, received_at, delivery_id=delivery_id,
                         details={"count": len(validation["errors"])}))
    sequence += 1
    if needs_warning_review:
        events.append(_event(
            run["run_id"], sequence + 1, "approval_requested", received_at,
            delivery_id=delivery_id, proposal_id=proposal_id,
            details={
                "message": "Security warning findings require human review before acceptance.",
                "status": "pending",
                "approval_digest": digest,
            },
        ))
    else:
        events.append(_event(run["run_id"], sequence + 1, "delivery_accepted" if accepted else "delivery_rejected",
                             received_at, delivery_id=delivery_id,
                             details={"summary": "V2 delivery accepted." if accepted else "V2 delivery rejected."}))
    sequence += 1
    updated["last_event_sequence"] = sequence
    updated["updated_at"] = received_at
    all_events = history + events
    stream_errors = validate_event_stream(all_events, run["run_id"], last_event_sequence=sequence)
    if stream_errors:
        raise ReceiverError("event_stream_invalid:" + ";".join(stream_errors))
    run_errors = validate_data(updated, RUN_SCHEMA, load_schema_catalog()[0], "updated_run")
    if run_errors:
        raise ReceiverError("updated_run_invalid:" + ";".join(run_errors))
    event_errors = [error for event in events for error in validate_data(event, EVENT_SCHEMA, load_schema_catalog()[0], "event")]
    if event_errors:
        raise ReceiverError("event_invalid:" + ";".join(event_errors))
    return {"status": "review_required" if needs_warning_review else ("accepted" if accepted else "rejected"), "run": updated, "events": events, "validation": validation}


def decide_warning_review(run: dict[str, Any], delivery: dict[str, Any],
                           prior_events: list[dict[str, Any]], *,
                           decision: str, actor_id: str, archive_revision: str,
                           decided_at: str) -> dict[str, Any]:
    """Kirjaa varoituslöydösten ihmispäätöksen append-only-tapahtumina."""
    if decision not in ("approve", "reject"):
        raise ReceiverError("invalid_warning_review_decision")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", actor_id):
        raise ReceiverError("invalid_warning_review_actor")
    if not re.fullmatch(r"[0-9a-f]{40}", archive_revision):
        raise ReceiverError("invalid_warning_review_revision")
    delivery_id = delivery.get("delivery_id")
    digest = hashlib.sha256(json.dumps(delivery, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    pending = next((item for item in run.get("approval", [])
                    if item.get("status") == "pending" and item.get("content_sha256") == digest), None)
    if not pending or not delivery_id:
        raise ReceiverError("pending_warning_review_not_found")
    receipt = next((item for item in run.get("deliveries", [])
                    if item.get("delivery_id") == delivery_id and item.get("status") == "received"), None)
    if not receipt:
        raise ReceiverError("warning_review_delivery_not_pending")
    updated = json.loads(json.dumps(run))
    state = next(item for item in updated["approval"] if item.get("proposal_id") == pending["proposal_id"])
    state.update({
        "status": "approved" if decision == "approve" else "rejected",
        "revision": archive_revision,
        "approved_by": actor_id,
        "decided_at": decided_at,
    })
    updated_receipt = next(item for item in updated["deliveries"] if item["delivery_id"] == delivery_id)
    updated_receipt["status"] = "accepted" if decision == "approve" else "rejected"
    if decision == "approve":
        supersedes_delivery_id = delivery.get("supersedes_delivery_id")
        if supersedes_delivery_id:
            prior_ids = {
                item.get("delivery_id")
                for item in updated["deliveries"]
                if item.get("delivery_id") != delivery_id
                and item.get("status") == "accepted"
            }
            for prior_receipt in updated["deliveries"]:
                if prior_receipt.get("delivery_id") in prior_ids:
                    prior_receipt["status"] = "superseded"
            for publication in updated.get("publications", []):
                if publication.get("delivery_id") in prior_ids:
                    publication["status"] = "superseded"
        updated["accepted_delivery_id"] = delivery_id
        updated["artifacts"] = [
            {"delivery_id": delivery_id, "artifact_id": item["artifact_id"]}
            for item in delivery.get("artifacts", [])
        ]
        updated["receiver_status"] = "accepted"
        if updated.get("task_lifecycle") != "expired":
            pending_other = any(item.get("status") == "pending" for item in updated.get("approval", [])
                                if item.get("proposal_id") != pending["proposal_id"])
            producer_approvals = delivery.get("class_result", {}).get("approval", [])
            pending_other = pending_other or any(item.get("decision") == "pending" for item in producer_approvals)
            updated["task_lifecycle"] = "waiting_approval" if pending_other else "completed"
            updated["outcome"] = delivery.get("class_result", {}).get("result_status")
            updated["completed_at"] = delivery.get("result", {}).get("completed_at")
    else:
        updated["receiver_status"] = "rejected"
        if updated.get("task_lifecycle") != "expired":
            updated["task_lifecycle"] = "failed"
            updated["outcome"] = "failed"

    sequence = int(updated.get("last_event_sequence", 0))
    event_type = "approval_granted" if decision == "approve" else "approval_rejected"
    events = [_event(
        run["run_id"], sequence + 1, event_type, decided_at,
        delivery_id=delivery_id, proposal_id=pending["proposal_id"],
        actor={"type": "maintainer", "id": actor_id},
        details={
            "status": state["status"],
            "approval_digest": digest,
            "summary": "Warning findings manually approved." if decision == "approve" else "Warning findings rejected.",
        },
    )]
    sequence += 1
    events.append(_event(
        run["run_id"], sequence + 1, "delivery_accepted" if decision == "approve" else "delivery_rejected",
        decided_at, delivery_id=delivery_id,
        actor={"type": "maintainer", "id": actor_id},
        details={"summary": "Manually reviewed v2 delivery accepted." if decision == "approve" else "Manually reviewed v2 delivery rejected."},
    ))
    sequence += 1
    updated["last_event_sequence"] = sequence
    updated["updated_at"] = decided_at
    catalog = load_schema_catalog()[0]
    if validate_event_stream(prior_events + events, run["run_id"], last_event_sequence=sequence):
        raise ReceiverError("warning_review_event_stream_invalid")
    if validate_data(updated, RUN_SCHEMA, catalog, "warning_review_run"):
        raise ReceiverError("warning_review_run_invalid")
    if any(validate_data(event, EVENT_SCHEMA, catalog, "warning_review_event") for event in events):
        raise ReceiverError("warning_review_event_invalid")
    return {"run": updated, "events": events, "status": "accepted" if decision == "approve" else "rejected"}


def schedule_receiver_retry(run: dict[str, Any], task: dict[str, Any], *,
                            now: str, attempt_number: int, attempt_id: str,
                            next_attempt_id: str, error_class: str, idempotent: bool,
                            prior_events: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Kytke konfiguroitu receiver-retry samaan v2-run- ja tapahtumavirtaan."""
    history = prior_events or []
    result = schedule_retry(
        run, task, phase="receiver", now=now, attempt_number=attempt_number,
        attempt_id=attempt_id, next_attempt_id=next_attempt_id,
        error_class=error_class, idempotent=idempotent,
        sequence=int(run.get("last_event_sequence", 0)) + 1,
    )
    if result["event"] is None:
        return result
    updated = result["run"]
    event = result["event"]
    updated["last_event_sequence"] = event["sequence"]
    updated["updated_at"] = now
    errors = validate_data(event, EVENT_SCHEMA, load_schema_catalog()[0], "retry_scheduled")
    run_errors = validate_data(updated, RUN_SCHEMA, load_schema_catalog()[0], "retry_run")
    if errors or run_errors:
        diagnostic = json.dumps({"event": errors, "run": run_errors}, ensure_ascii=False)
        raise ReceiverError("retry_state_invalid:" + diagnostic)
    if validate_event_stream(history + [event], run["run_id"], last_event_sequence=event["sequence"]):
        raise ReceiverError("retry_event_sequence_invalid")
    return {**result, "run": updated}


def start_receiver_retry(run: dict[str, Any], *, now: str,
                         prior_events: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Käynnistä erääntynyt tekninen yritys; ei käynnistä tuottajan tutkimustyötä."""
    history = prior_events or []
    result = start_scheduled_retry(
        run, now=now, sequence=int(run.get("last_event_sequence", 0)) + 1,
    )
    event = result.get("event")
    if event is None:
        return result
    updated = result["run"]
    updated["last_event_sequence"] = event["sequence"]
    updated["updated_at"] = now
    # task_expired voi olla retry-määräajan ylitys; sen tapahtuma on myös v2-skeeman mukainen.
    errors = validate_data(event, EVENT_SCHEMA, load_schema_catalog()[0], "retry_started")
    if errors or validate_data(updated, RUN_SCHEMA, load_schema_catalog()[0], "retry_run"):
        raise ReceiverError("retry_state_invalid")
    if validate_event_stream(history + [event], run["run_id"], last_event_sequence=event["sequence"]):
        raise ReceiverError("retry_event_sequence_invalid")
    return {**result, "run": updated}


def expire_receiver_retry(run: dict[str, Any], *, now: str, attempt_number: int,
                           attempt_id: str, prior_events: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Kirjaa määräajan ylityksen ilman uuden teknisen yrityksen käynnistämistä."""
    history = prior_events or []
    updated = json.loads(json.dumps(run))
    retry_state = updated.get("retry_state")
    if isinstance(retry_state, dict):
        retry_state["status"] = "timed_out"
    updated["task_lifecycle"] = "expired"
    updated["receiver_status"] = "timed_out"
    updated["outcome"] = "timed_out"
    sequence = int(updated.get("last_event_sequence", 0)) + 1
    event = _event(
        run["run_id"], sequence, "task_expired", now, attempt_id=attempt_id,
        details={
            "summary": "Receiver retry would exceed the task deadline.",
            "phase": "receiver",
            "attempt_number": attempt_number,
        },
    )
    updated["last_event_sequence"] = sequence
    updated["updated_at"] = now
    catalog = load_schema_catalog()[0]
    if validate_data(event, EVENT_SCHEMA, catalog, "receiver_retry_expired_event"):
        raise ReceiverError("receiver_retry_expired_event_invalid")
    if validate_data(updated, RUN_SCHEMA, catalog, "receiver_retry_expired_run"):
        raise ReceiverError("receiver_retry_expired_run_invalid")
    if validate_event_stream(history + [event], run["run_id"], last_event_sequence=sequence):
        raise ReceiverError("receiver_retry_expired_event_stream_invalid")
    return {"run": updated, "event": event, "status": "timed_out"}


def fail_receiver_retry(run: dict[str, Any], *, now: str, reason: str,
                        prior_events: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Tallenna yritysrajan saavuttaminen ilman uutta retryä ja säilytä tapahtumajälki."""
    history = prior_events or []
    updated = json.loads(json.dumps(run))
    retry_state = updated.get("retry_state")
    attempt_id = None
    if isinstance(retry_state, dict):
        retry_state["status"] = "failed"
        attempt_id = retry_state.get("attempt_id")
    updated["receiver_status"] = "failed"
    updated["task_lifecycle"] = "failed"
    updated["outcome"] = "failed"
    sequence = int(updated.get("last_event_sequence", 0)) + 1
    event = _event(
        run["run_id"], sequence, "run_failed", now, attempt_id=attempt_id,
        details={"reason": "receiver_retry_exhausted", "message": str(reason)[:4000]},
    )
    updated["last_event_sequence"] = sequence
    updated["updated_at"] = now
    catalog = load_schema_catalog()[0]
    if validate_data(event, EVENT_SCHEMA, catalog, "receiver_retry_failed_event"):
        raise ReceiverError("receiver_retry_failed_event_invalid")
    if validate_data(updated, RUN_SCHEMA, catalog, "receiver_retry_failed_run"):
        raise ReceiverError("receiver_retry_failed_run_invalid")
    if validate_event_stream(history + [event], run["run_id"], last_event_sequence=sequence):
        raise ReceiverError("receiver_retry_failed_event_stream_invalid")
    return {"run": updated, "event": event, "status": "failed"}


def _atomic_write(path: Path, payload: bytes) -> None:
    """Kirjoita samaan hakemistoon väliaikaistiedoston kautta ja vaihda atomisesti."""
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_bytes(payload)
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def archive_verified(source_root: Path, archive_root: Path, relative_paths: list[str]) -> list[str]:
    """Kopioi tiedostot arkistoon, lukee takaisin ja tarkistaa SHA-256:n.

    Lähdetiedostoja ei poisteta. Kutsuja saa poistaa inbox-toimituksen vasta,
    kun tämä funktio palauttaa onnistuneesti.
    """
    verified: list[str] = []
    for relative in relative_paths:
        source = safe_path(source_root, relative)
        destination = safe_path(archive_root, relative, must_exist=False)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if hashlib.sha256(destination.read_bytes()).digest() != hashlib.sha256(source.read_bytes()).digest():
                raise ReceiverError(f"archive_conflict:{relative}")
        else:
            _atomic_write(destination, source.read_bytes())
        if hashlib.sha256(destination.read_bytes()).digest() != hashlib.sha256(source.read_bytes()).digest():
            raise ReceiverError(f"archive_verification_failed:{relative}")
        verified.append(relative)
    return verified


def archive_delivery(inbox_root: Path, archive_root: Path, *,
                    delivery: dict[str, Any], delivery_path: str,
                    run: dict[str, Any], events: list[dict[str, Any]],
                    conflict_revision: str | None = None,
                    persist_run: bool = True) -> list[str]:
    """Arkistoi toimituspaketin ja valinnaisesti legacy-mallin run/event-kopion."""
    delivery_id = delivery["delivery_id"]
    run_id = run["run_id"]
    metadata_file = safe_path(inbox_root, delivery_path)
    source_package = metadata_file.parent
    archive_package_relative = (
        f"delivery-conflicts/{run_id}/{delivery_id}/{conflict_revision}"
        if conflict_revision else f"deliveries/{run_id}/{delivery_id}"
    )
    copied: list[tuple[str, str]] = []
    for source in sorted(source_package.rglob("*")):
        if source.is_symlink():
            raise ReceiverError("archive_source_symlink")
        if not source.is_file():
            continue
        relative_inside = source.relative_to(source_package).as_posix()
        source_relative = source.relative_to(inbox_root).as_posix()
        archive_relative = f"{archive_package_relative}/{relative_inside}"
        destination = safe_path(archive_root, archive_relative, must_exist=False)
        destination.parent.mkdir(parents=True, exist_ok=True)
        source_bytes = source.read_bytes()
        if destination.exists():
            if destination.read_bytes() != source_bytes:
                raise ReceiverError(f"archive_conflict:{archive_relative}")
        else:
            _atomic_write(destination, source_bytes)
        if destination.read_bytes() != source_bytes:
            raise ReceiverError(f"archive_verification_failed:{archive_relative}")
        copied.append((source_relative, archive_relative))

    if persist_run:
        run_relative = f"runs/{run_id}/run.json"
        events_relative = f"runs/{run_id}/events.jsonl"
        run_target = safe_path(archive_root, run_relative, must_exist=False)
        events_target = safe_path(archive_root, events_relative, must_exist=False)
        run_target.parent.mkdir(parents=True, exist_ok=True)
        run_bytes = (json.dumps(run, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        event_bytes = "".join(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"
                              for event in events).encode("utf-8")
    
        if run_target.exists():
            try:
                old_run = json.loads(run_target.read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                raise ReceiverError("archive_run_unreadable") from error
            old_sequence = int(old_run.get("last_event_sequence", 0))
            new_sequence = int(run.get("last_event_sequence", 0))
            if new_sequence < old_sequence:
                raise ReceiverError("archive_run_stale_update")
            if new_sequence == old_sequence and run_target.read_bytes() != run_bytes:
                raise ReceiverError("archive_run_same_sequence_conflict")
        _atomic_write(run_target, run_bytes)
    
        if events_target.exists():
            old_events = events_target.read_bytes()
            if not event_bytes.startswith(old_events):
                raise ReceiverError("archive_event_history_not_append_only")
        _atomic_write(events_target, event_bytes)
    
    
    for source_relative, archive_relative in copied:
        archived = safe_path(archive_root, archive_relative)
        source = safe_path(inbox_root, source_relative)
        if hashlib.sha256(archived.read_bytes()).digest() != hashlib.sha256(source.read_bytes()).digest():
            raise ReceiverError(f"archive_readback_mismatch:{source_relative}")
    if persist_run:
        if not run_target.is_file() or run_target.read_bytes() != run_bytes:
            raise ReceiverError("archive_run_readback_mismatch")
        if not events_target.is_file() or events_target.read_bytes() != event_bytes:
            raise ReceiverError("archive_events_readback_mismatch")
    return [source_relative for source_relative, _ in copied]


def archive_quarantine(inbox_root: Path, archive_root: Path, *, package_relative: str,
                      delivery_id: str, inbox_revision: str, reason: str) -> list[str]:
    """Arkistoi lukukelvottoman tai ajoon yhdistämättömän paketin muuttamatta sitä."""
    if not re.fullmatch(r"[0-9a-f]{40}", inbox_revision):
        raise ReceiverError("invalid_quarantine_revision")
    parts = PurePosixPath(package_relative).parts
    if len(parts) != 2 or parts[0] != "deliveries":
        raise ReceiverError("invalid_quarantine_package_path")
    package_root = safe_path(inbox_root, package_relative, must_exist=False)
    if not package_root.is_dir():
        raise ReceiverError("quarantine_package_missing")
    safe_id = delivery_id if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", delivery_id or "") else hashlib.sha256(package_relative.encode()).hexdigest()[:24]
    archive_relative = f"quarantine/{safe_id}/{inbox_revision}"
    copied: list[str] = []
    total_bytes = 0
    for source in sorted(package_root.rglob("*")):
        if source.is_symlink():
            raise ReceiverError("quarantine_symlink_not_allowed")
        if source.is_dir():
            continue
        if not source.is_file():
            raise ReceiverError("quarantine_unsupported_file_type")
        source_relative = source.relative_to(inbox_root).as_posix()
        safe_source = safe_path(inbox_root, source_relative)
        size = safe_source.stat().st_size
        if size > DEFAULT_LIMITS["max_file_bytes"]:
            raise ReceiverError("quarantine_file_size_limit")
        total_bytes += size
        if len(copied) >= DEFAULT_LIMITS["max_files"] or total_bytes > DEFAULT_LIMITS["max_total_bytes"]:
            raise ReceiverError("quarantine_package_size_limit")
        inside = source.relative_to(package_root).as_posix()
        target_relative = f"{archive_relative}/{inside}"
        target = safe_path(archive_root, target_relative, must_exist=False)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = safe_source.read_bytes()
        if target.exists() and target.read_bytes() != payload:
            raise ReceiverError(f"quarantine_archive_conflict:{inside}")
        if not target.exists():
            _atomic_write(target, payload)
        if target.read_bytes() != payload:
            raise ReceiverError(f"quarantine_readback_failed:{inside}")
        copied.append(source_relative)

    record_relative = f"{archive_relative}/quarantine.json"
    record = {
        "status": "quarantined",
        "delivery_id": delivery_id or None,
        "inbox_revision": inbox_revision,
        "reason": str(reason)[:2000],
        "files": [path[len(package_relative) + 1:] for path in copied],
    }
    record_path = safe_path(archive_root, record_relative, must_exist=False)
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_bytes = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if record_path.exists() and record_path.read_bytes() != record_bytes:
        raise ReceiverError("quarantine_record_conflict")
    if not record_path.exists():
        _atomic_write(record_path, record_bytes)
    if record_path.read_bytes() != record_bytes:
        raise ReceiverError("quarantine_record_readback_failed")
    return copied


def cleanup_inbox_after_archive(inbox_root: Path, verified_paths: list[str]) -> None:
    """Poista vain varmennetut inbox-tiedostot; polut tarkistetaan uudelleen."""
    for relative in verified_paths:
        if not relative.startswith("deliveries/"):
            raise ReceiverError("inbox_cleanup_outside_delivery_package")
        path = safe_path(inbox_root, relative)
        path.unlink()
    deliveries_root = inbox_root / "deliveries"
    if deliveries_root.exists():
        for directory in sorted((path for path in deliveries_root.rglob("*") if path.is_dir()), reverse=True):
            if not any(directory.iterdir()):
                directory.rmdir()
        if not any(deliveries_root.iterdir()):
            deliveries_root.rmdir()
