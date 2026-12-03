"""CAS-ready producer claim, heartbeat and completion transitions for V2 main runs."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.process_v2_inbox import read_events, read_json
from scripts.validate_run import validate_event_stream, validate_run_references
from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.v2_operational_store import persist_main_run_state
from scripts.v2_receiver import safe_path

UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


class ProducerClaimError(ValueError):
    """The producer claim cannot safely proceed."""


def parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ProducerClaimError("timestamp_must_include_offset")
    return parsed


def now_stamp(value: str | None) -> str:
    if value:
        parse_timestamp(value)
        return value
    return datetime.now().astimezone().isoformat(timespec="seconds")


def append_event(
    run: dict[str, Any],
    events: list[dict[str, Any]],
    *,
    event_type: str,
    occurred_at: str,
    owner_id: str,
    claim_id: str,
    attempt: int,
    lease_expires_at: str,
    message: str,
    delivery_id: str | None = None,
    revision: str | None = None,
    delivery_path: str | None = None,
    content_digest: str | None = None,
) -> dict[str, Any]:
    sequence = len(events) + 1
    references: dict[str, Any] = {"attempt_id": claim_id}
    if delivery_id:
        references["delivery_id"] = delivery_id
    if revision:
        references["revision"] = revision
    details: dict[str, Any] = {
        "attempt_number": attempt,
        "next_attempt_at": lease_expires_at,
        "message": message,
    }
    if delivery_path:
        details["path"] = delivery_path
    if revision:
        details["head_sha"] = revision
    if content_digest:
        details["content_digest"] = content_digest
        details["status"] = "received"
    event = {
        "event_id": str(uuid.uuid4()),
        "run_id": run["run_id"],
        "sequence": sequence,
        "event_type": event_type,
        "occurred_at": occurred_at,
        "actor": {"type": "producer", "id": owner_id},
        "references": references,
        "details": details,
    }
    events.append(event)
    run["last_event_sequence"] = sequence
    run["updated_at"] = occurred_at
    return event


def load_active(main_root: Path) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    manifest_path = safe_path(main_root, "data/producer/active-task.json")
    manifest = read_json(manifest_path)
    if manifest.get("status") != "active" or manifest.get("readiness") != "ready" or manifest.get("blockers"):
        raise ProducerClaimError("active_task_not_ready")
    run_id = manifest.get("run_id")
    if not isinstance(run_id, str) or not IDENTIFIER.fullmatch(run_id):
        raise ProducerClaimError("active_run_id_invalid")
    task_ref, run_ref = manifest.get("task_snapshot"), manifest.get("run")
    if not isinstance(task_ref, dict) or not isinstance(run_ref, dict):
        raise ProducerClaimError("active_task_references_missing")
    if (
        task_ref.get("repository") != "instance"
        or task_ref.get("branch") != "main"
        or task_ref.get("path") != f"data/producer/tasks/{run_id}/task.json"
        or run_ref.get("repository") != "instance"
        or run_ref.get("branch") != "main"
        or run_ref.get("path") != f"data/producer/runs/{run_id}/run.json"
    ):
        raise ProducerClaimError("active_task_reference_invalid")
    task_path = safe_path(main_root, task_ref["path"])
    run_path = safe_path(main_root, run_ref["path"])
    events_path = safe_path(main_root, f"data/producer/runs/{run_id}/events.jsonl")
    task_bytes, run_bytes = task_path.read_bytes(), run_path.read_bytes()
    if hashlib.sha256(task_bytes).hexdigest() != task_ref.get("sha256"):
        raise ProducerClaimError("task_snapshot_digest_mismatch")
    if hashlib.sha256(run_bytes).hexdigest() != run_ref.get("sha256"):
        raise ProducerClaimError("active_run_digest_mismatch")
    task, run = read_json(task_path), read_json(run_path)
    events = read_events(events_path)
    if task.get("run_id") != run_id or run.get("run_id") != run_id:
        raise ProducerClaimError("active_run_identity_mismatch")
    if run.get("last_event_sequence") != len(events):
        raise ProducerClaimError("active_event_sequence_mismatch")
    return manifest, task, (run, events)


def claim_policy(task: dict[str, Any]) -> tuple[int, int, int]:
    try:
        policy = task["resolved_config"]["execution_policy"]["task"]
        lease = policy["claim_lease_seconds"]
        heartbeat = policy["heartbeat_interval_seconds"]
        attempts = policy["max_claim_attempts"]
    except (KeyError, TypeError) as error:
        raise ProducerClaimError("producer_claim_policy_missing_from_snapshot") from error
    if not all(isinstance(value, int) and not isinstance(value, bool) and value > 0 for value in (lease, heartbeat, attempts)):
        raise ProducerClaimError("producer_claim_policy_invalid")
    if lease < 30 or heartbeat < 10 or heartbeat >= lease:
        raise ProducerClaimError("producer_claim_policy_inconsistent")
    return lease, heartbeat, attempts


def transition(
    run: dict[str, Any],
    events: list[dict[str, Any]],
    *,
    operation: str,
    owner_id: str,
    claim_id: str,
    now: str,
    lease_seconds: int,
    max_attempts: int,
    result: str | None = None,
    delivery_id: str | None = None,
    inbox_revision: str | None = None,
    delivery_path: str | None = None,
    delivery_digest: str | None = None,
    supersedes_delivery_id: str | None = None,
) -> dict[str, Any]:
    current = run.get("producer_claim")
    producer_status = run.get("producer_status")
    if operation == "handoff" and delivery_id:
        prior_receipt = next((item for item in run.get("deliveries", []) if item.get("delivery_id") == delivery_id), None)
        prior_event = next((event for event in events
                            if event.get("event_type") == "producer_delivery_handoff"
                            and event.get("references", {}).get("delivery_id") == delivery_id), None)
        if prior_receipt and prior_event:
            same = (
                prior_event.get("details", {}).get("content_digest") == delivery_digest
                and prior_event.get("references", {}).get("revision") == inbox_revision
                and prior_event.get("details", {}).get("path") == delivery_path
                and prior_event.get("references", {}).get("attempt_id") == claim_id
                and prior_event.get("actor", {}).get("id") == owner_id
            )
            if same:
                return {
                    "status": "already_handed_off", "run": run, "events": events,
                    "delivery_id": delivery_id, "inbox_revision": inbox_revision,
                    "delivery_sha256": delivery_digest,
                }
            raise ProducerClaimError("delivery_handoff_conflict")
        if prior_receipt or prior_event:
            raise ProducerClaimError("delivery_handoff_partial_record_conflict")
    if run.get("task_lifecycle") in {"completed", "failed", "cancelled", "expired"}:
        return {"status": "task_terminal", "run": run, "events": events}
    if producer_status in {"success", "partial", "failed"} or (
        isinstance(current, dict) and current.get("status") in {"completed", "failed"}
    ):
        return {"status": "producer_already_finished", "run": run, "events": events}

    if operation == "claim":
        if current and current.get("status") == "claimed":
            expiry = parse_timestamp(current["lease_expires_at"])
            if parse_timestamp(now) < expiry:
                if current.get("claim_id") == claim_id and current.get("owner_id") == owner_id:
                    return {"status": "already_claimed", "run": run, "events": events}
                return {"status": "busy", "run": run, "events": events}
            append_event(
                run, events, event_type="producer_lease_expired", occurred_at=now,
                owner_id=owner_id, claim_id=current["claim_id"], attempt=current["attempt"],
                lease_expires_at=current["lease_expires_at"],
                message="Aiemman tuottajavarauksen lease ehti vanhentua.",
            )
        previous_attempt = current.get("attempt", 0) if isinstance(current, dict) else 0
        attempt = previous_attempt + 1
        if attempt > max_attempts:
            expired_claim_id = current.get("claim_id", claim_id) if isinstance(current, dict) else claim_id
            run["producer_claim"] = {
                "status": "failed",
                "claim_id": expired_claim_id,
                "owner_id": owner_id,
                "attempt": previous_attempt or 1,
                "claimed_at": current.get("claimed_at", now) if isinstance(current, dict) else now,
                "heartbeat_at": now,
                "lease_expires_at": current.get("lease_expires_at", now) if isinstance(current, dict) else now,
                "completed_at": now,
                "failure_reason": "producer_claim_attempt_limit_reached",
            }
            run["producer_status"] = "failed"
            run["task_lifecycle"] = "failed"
            run["outcome"] = "failed"
            run["completed_at"] = now
            append_event(
                run, events, event_type="producer_failed", occurred_at=now,
                owner_id=owner_id, claim_id=expired_claim_id, attempt=previous_attempt or 1,
                lease_expires_at=now, message="Tuottajavarauksen yritysraja täyttyi.",
            )
            return {"status": "claim_attempt_limit_reached", "run": run, "events": events}
        expiry = (parse_timestamp(now) + timedelta(seconds=lease_seconds)).isoformat(timespec="seconds")
        run["producer_claim"] = {
            "status": "claimed",
            "claim_id": claim_id,
            "owner_id": owner_id,
            "attempt": attempt,
            "claimed_at": now,
            "heartbeat_at": now,
            "lease_expires_at": expiry,
        }
        run["producer_status"] = "running"
        run["task_lifecycle"] = "running"
        run.setdefault("started_at", now)
        append_event(
            run, events,
            event_type="producer_claimed" if attempt == 1 else "producer_claim_recovered",
            occurred_at=now, owner_id=owner_id, claim_id=claim_id, attempt=attempt,
            lease_expires_at=expiry,
            message="Tuottajalle myönnettiin yksinoikeudellinen lease.",
        )
        return {"status": "claimed", "run": run, "events": events, "lease_expires_at": expiry, "attempt": attempt}

    if not isinstance(current, dict) or current.get("status") != "claimed":
        return {"status": "claim_not_active", "run": run, "events": events}
    if current.get("claim_id") != claim_id or current.get("owner_id") != owner_id:
        return {"status": "claim_owner_mismatch", "run": run, "events": events}
    expiry = parse_timestamp(current["lease_expires_at"])
    if parse_timestamp(now) >= expiry:
        current["status"] = "expired"
        current["heartbeat_at"] = now
        append_event(
            run, events, event_type="producer_lease_expired", occurred_at=now,
            owner_id=owner_id, claim_id=claim_id, attempt=current["attempt"],
            lease_expires_at=current["lease_expires_at"],
            message="Tuottajan lease vanhentui ennen tilasiirtymää.",
        )
        return {"status": "lease_expired", "run": run, "events": events}

    if operation == "heartbeat":
        new_expiry = (parse_timestamp(now) + timedelta(seconds=lease_seconds)).isoformat(timespec="seconds")
        current["heartbeat_at"] = now
        current["lease_expires_at"] = new_expiry
        append_event(
            run, events, event_type="producer_heartbeat", occurred_at=now,
            owner_id=owner_id, claim_id=claim_id, attempt=current["attempt"],
            lease_expires_at=new_expiry,
            message="Tuottajan lease uusittiin.",
        )
        return {"status": "heartbeat", "run": run, "events": events, "lease_expires_at": new_expiry}

    if operation == "handoff":
        if (
            result not in {"success", "partial"}
            or not delivery_id or not UUID4.fullmatch(delivery_id)
            or not inbox_revision or not re.fullmatch(r"[0-9a-f]{40}", inbox_revision)
            or not delivery_path or delivery_path != f"deliveries/{delivery_id}/delivery.json"
            or not delivery_digest or not re.fullmatch(r"[0-9a-f]{64}", delivery_digest)
        ):
            raise ProducerClaimError("delivery_handoff_reference_invalid")
        receipt = {
            "delivery_id": delivery_id,
            "path": delivery_path,
            "revision": inbox_revision,
            "received_at": now,
            "status": "received",
            "validation_status": "pending",
        }
        if supersedes_delivery_id:
            if not UUID4.fullmatch(supersedes_delivery_id):
                raise ProducerClaimError("supersedes_delivery_id_invalid")
            receipt["supersedes_delivery_id"] = supersedes_delivery_id
        run.setdefault("deliveries", []).append(receipt)
        current["status"] = "completed"
        current["completed_at"] = now
        current["heartbeat_at"] = now
        run["producer_status"] = result
        run["task_lifecycle"] = "running"
        run.pop("outcome", None)
        run.pop("completed_at", None)
        append_event(
            run, events, event_type="producer_delivery_handoff", occurred_at=now,
            owner_id=owner_id, claim_id=claim_id, attempt=current["attempt"],
            lease_expires_at=current["lease_expires_at"],
            message="Tuottajan toimituspaketti luovutettiin inbox-haaraan.",
            delivery_id=delivery_id, revision=inbox_revision,
            delivery_path=delivery_path, content_digest=delivery_digest,
        )
        return {
            "status": "handed_off", "run": run, "events": events,
            "delivery_id": delivery_id, "inbox_revision": inbox_revision,
            "delivery_sha256": delivery_digest,
        }

    if operation == "complete":
        if result != "failed":
            raise ProducerClaimError("producer_result_invalid")
        current["status"] = "failed" if result == "failed" else "completed"
        current["completed_at"] = now
        current["heartbeat_at"] = now
        run["producer_status"] = result
        if result == "failed":
            run["task_lifecycle"] = "failed"
            run["outcome"] = "failed"
            run["completed_at"] = now
        append_event(
            run, events, event_type="producer_failed" if result == "failed" else "producer_claim_completed",
            occurred_at=now, owner_id=owner_id, claim_id=claim_id, attempt=current["attempt"],
            lease_expires_at=current["lease_expires_at"],
            message=f"Tuottajan työ päättyi tulokseen {result}.",
        )
        return {"status": "completed" if result != "failed" else "failed", "run": run, "events": events}

    raise ProducerClaimError("claim_operation_invalid")


def apply_operation(
    main_root: Path,
    *,
    operation: str,
    owner_id: str,
    claim_id: str | None = None,
    now: str | None = None,
    producer_result: str | None = None,
    delivery_id: str | None = None,
    inbox_revision: str | None = None,
    delivery_path: str | None = None,
    delivery_digest: str | None = None,
    supersedes_delivery_id: str | None = None,
) -> dict[str, Any]:
    if not IDENTIFIER.fullmatch(owner_id):
        raise ProducerClaimError("owner_id_invalid")
    timestamp = now_stamp(now)
    manifest, task, (run, events) = load_active(main_root)
    lease_seconds, heartbeat_seconds, max_attempts = claim_policy(task)
    active_claim_id = claim_id or str(uuid.uuid4())
    if not UUID4.fullmatch(active_claim_id):
        raise ProducerClaimError("claim_id_must_be_uuid4")
    result = transition(
        run, events, operation=operation, owner_id=owner_id, claim_id=active_claim_id,
        now=timestamp, lease_seconds=lease_seconds, max_attempts=max_attempts,
        result=producer_result, delivery_id=delivery_id, inbox_revision=inbox_revision,
        delivery_path=delivery_path, delivery_digest=delivery_digest,
        supersedes_delivery_id=supersedes_delivery_id,
    )
    if result["status"] in {"claimed", "heartbeat", "completed", "failed", "handed_off", "lease_expired", "claim_attempt_limit_reached"}:
        validate_run_state(result["run"], result["events"])
        persist_main_run_state(main_root, result["run"], result["events"])
    result["run_id"] = manifest["run_id"]
    result["claim_id"] = active_claim_id
    result["heartbeat_interval_seconds"] = heartbeat_seconds
    return result


def validate_run_state(run: dict[str, Any], events: list[dict[str, Any]]) -> None:
    catalog, errors = load_schema_catalog()
    if errors:
        raise ProducerClaimError("schema_catalog_invalid")
    run_errors = validate_data(run, ROOT / "schemas/receiver/run-v2.schema.json", catalog, "producer_claim_run")
    event_errors = [
        error for event in events
        for error in validate_data(event, ROOT / "schemas/receiver/event-v2.schema.json", catalog, "producer_claim_event")
    ]
    event_stream_errors = validate_event_stream(events, run["run_id"], last_event_sequence=len(events))
    reference_errors = validate_run_references(run)
    if run_errors or event_errors or event_stream_errors or reference_errors:
        raise ProducerClaimError(
            "producer_claim_state_validation_failed:"
            f"run={run_errors};events={event_errors};stream={event_stream_errors};references={reference_errors}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply a V2 producer claim/lease transition to the main operational state.")
    parser.add_argument("--main-root", type=Path, required=True)
    parser.add_argument("--operation", choices=("claim", "heartbeat", "handoff", "complete"), required=True)
    parser.add_argument("--owner-id", required=True)
    parser.add_argument("--claim-id")
    parser.add_argument("--producer-result", choices=("success", "partial", "failed"))
    parser.add_argument("--now")
    args = parser.parse_args()
    try:
        result = apply_operation(
            args.main_root, operation=args.operation, owner_id=args.owner_id,
            claim_id=args.claim_id, now=args.now, producer_result=args.producer_result,
        )
        print(json.dumps({key: value for key, value in result.items() if key not in {"run", "events"}}, ensure_ascii=False))
        return 0
    except (OSError, ValueError) as error:
        print(f"V2 producer claim stopped safely: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
