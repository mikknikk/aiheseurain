"""Process a ChatGPT-originated V2 claim request on the instance main branch."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.v2_producer_claim import ProducerClaimError, apply_operation, now_stamp, parse_timestamp
from scripts.v2_receiver import safe_path


class ClaimRequestError(ValueError):
    """Claim request is malformed or cannot be processed safely."""


def write_atomic(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    temporary.replace(path)
    if path.read_bytes() != payload:
        raise ClaimRequestError("claim_response_readback_mismatch")


def process_request(main_root: Path, request_id: str, processed_at: str | None = None) -> dict[str, Any]:
    main_root = main_root.resolve()
    request_path = safe_path(main_root, f"data/producer/claim-requests/{request_id}.json")
    response_path = safe_path(main_root, f"data/producer/claim-responses/{request_id}.json", must_exist=False)
    if response_path.is_file():
        existing = json.loads(response_path.read_text(encoding="utf-8"))
        if existing.get("request_id") != request_id:
            raise ClaimRequestError("claim_response_identity_conflict")
        return existing

    try:
        request = json.loads(request_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ClaimRequestError("claim_request_unreadable") from error
    catalog, catalog_errors = load_schema_catalog()
    if catalog_errors:
        raise ClaimRequestError("schema_catalog_invalid")
    errors = validate_data(request, ROOT / "schemas/producer/claim-request.schema.json", catalog, "producer_claim_request")
    if errors:
        raise ClaimRequestError("claim_request_schema_invalid")
    if request.get("request_id") != request_id:
        raise ClaimRequestError("claim_request_identity_mismatch")

    timestamp = processed_at or now_stamp(None)
    try:
        manifest_path = safe_path(main_root, "data/producer/active-task.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("status") != "active" or manifest.get("run_id") != request["run_id"]:
            raise ProducerClaimError("claim_request_run_mismatch")
        result = apply_operation(
            main_root,
            operation=request["operation"],
            owner_id=request["owner_id"],
            claim_id=request["claim_id"],
            now=timestamp,
            producer_result=request.get("producer_result"),
        )
        status = result["status"]
        message = None
    except ProducerClaimError as error:
        result = {}
        status = "blocked"
        message = str(error)

    response: dict[str, Any] = {
        "schema_version": "1.0.0",
        "request_id": request_id,
        "run_id": request["run_id"],
        "claim_id": request["claim_id"],
        "status": status,
        "processed_at": timestamp,
    }
    if result.get("lease_expires_at"):
        response["lease_expires_at"] = result["lease_expires_at"]
    if result.get("heartbeat_interval_seconds"):
        response["heartbeat_interval_seconds"] = result["heartbeat_interval_seconds"]
    if result.get("attempt"):
        response["attempt"] = result["attempt"]
    if message:
        response["message"] = message
    errors = validate_data(response, ROOT / "schemas/producer/claim-response.schema.json", catalog, "producer_claim_response")
    if errors:
        raise ClaimRequestError("claim_response_schema_invalid")
    payload = (json.dumps(response, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    write_atomic(response_path, payload)
    return response


def process_pending_requests(main_root: Path, processed_at: str | None = None) -> list[dict[str, Any]]:
    main_root = main_root.resolve()
    requests_root = safe_path(main_root, "data/producer/claim-requests", must_exist=False)
    if not requests_root.exists():
        return []
    requests: list[tuple[datetime, str]] = []
    for path in sorted(requests_root.glob("*.json")):
        try:
            request = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ClaimRequestError(f"claim_request_unreadable:{path.name}") from error
        request_id = request.get("request_id") if isinstance(request, dict) else None
        requested_at = request.get("requested_at", "") if isinstance(request, dict) else ""
        if not isinstance(request_id, str) or path.name != f"{request_id}.json":
            raise ClaimRequestError(f"claim_request_filename_mismatch:{path.name}")
        response_path = safe_path(main_root, f"data/producer/claim-responses/{request_id}.json", must_exist=False)
        if not response_path.is_file():
            requests.append((parse_timestamp(requested_at), request_id))
    results = []
    for _, request_id in sorted(requests):
        results.append(process_request(main_root, request_id, processed_at))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Process one V2 producer claim request.")
    parser.add_argument("--main-root", type=Path, required=True)
    parser.add_argument("--request-id")
    parser.add_argument("--all-pending", action="store_true")
    parser.add_argument("--processed-at")
    args = parser.parse_args()
    try:
        if args.all_pending:
            result = process_pending_requests(args.main_root, args.processed_at)
        elif args.request_id:
            result = process_request(args.main_root, args.request_id, args.processed_at)
        else:
            parser.error("provide --request-id or --all-pending")
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, ValueError) as error:
        print(f"V2 producer claim request stopped safely: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
