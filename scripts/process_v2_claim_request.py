"""Process a ChatGPT-originated V2 claim request on the instance main branch."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.v2_producer_claim import ProducerClaimError, apply_operation, load_active, now_stamp, parse_timestamp
from scripts.v2_receiver import safe_path, validate_delivery_packet, verify_delivery_package


class ClaimRequestError(ValueError):
    """Claim request is malformed or cannot be processed safely."""


def write_atomic(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    temporary.replace(path)
    if path.read_bytes() != payload:
        raise ClaimRequestError("claim_response_readback_mismatch")


def verify_handoff_package(
    main_root: Path,
    inbox_root: Path,
    request: dict[str, Any],
) -> dict[str, Any]:
    delivery_id = request.get("delivery_id")
    revision = request.get("inbox_revision")
    delivery_path = request.get("delivery_path")
    expected_digest = request.get("delivery_sha256")
    package_prefix = f"deliveries/{delivery_id}"
    if (
        not isinstance(delivery_id, str)
        or not isinstance(revision, str)
        or not isinstance(delivery_path, str)
        or delivery_path != f"{package_prefix}/delivery.json"
    ):
        raise ProducerClaimError("delivery_handoff_reference_invalid")
    ancestor = subprocess.run(
        ["git", "-C", str(inbox_root), "merge-base", "--is-ancestor", revision, "HEAD"],
        check=False, capture_output=True,
    )
    if ancestor.returncode != 0:
        raise ProducerClaimError("inbox_revision_not_in_branch_history")
    listing = subprocess.run(
        ["git", "-C", str(inbox_root), "ls-tree", "-r", "-z", revision, "--", package_prefix],
        check=True, capture_output=True,
    ).stdout
    tree_entries: dict[str, tuple[str, str]] = {}
    for record in listing.split(b"\\0"):
        if not record:
            continue
        metadata, raw_path = record.split(b"\\t", 1)
        mode, object_type, _ = metadata.decode("ascii").split()
        tree_entries[raw_path.decode("utf-8")] = (mode, object_type)
    if delivery_path not in tree_entries:
        raise ProducerClaimError("inbox_delivery_metadata_missing")
    metadata_mode, metadata_type = tree_entries[delivery_path]
    if metadata_mode not in {"100644", "100755"} or metadata_type != "blob":
        raise ProducerClaimError("inbox_delivery_metadata_not_regular_file")
    metadata_bytes = subprocess.run(
        ["git", "-C", str(inbox_root), "show", f"{revision}:{delivery_path}"],
        check=True, capture_output=True,
    ).stdout
    try:
        delivery = json.loads(metadata_bytes.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ProducerClaimError("inbox_delivery_metadata_unreadable") from error
    if not isinstance(delivery, dict):
        raise ProducerClaimError("inbox_delivery_metadata_invalid")
    digest = hashlib.sha256(
        json.dumps(delivery, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if expected_digest is not None and digest != expected_digest:
        raise ProducerClaimError("inbox_delivery_metadata_digest_mismatch")
    manifest, task, (run, _) = load_active(main_root)
    if delivery.get("delivery_id") != delivery_id or delivery.get("run_id") != manifest.get("run_id"):
        raise ProducerClaimError("inbox_delivery_identity_mismatch")
    class_result = delivery.get("class_result")
    if not isinstance(class_result, dict) or class_result.get("result_status") != request.get("producer_result"):
        raise ProducerClaimError("producer_result_delivery_mismatch")
    artifacts = delivery.get("artifacts")
    if not isinstance(artifacts, list):
        raise ProducerClaimError("inbox_delivery_artifact_list_invalid")
    expected_paths = {delivery_path}
    for artifact in artifacts:
        artifact_path = artifact.get("path") if isinstance(artifact, dict) else None
        if not isinstance(artifact_path, str):
            raise ProducerClaimError("inbox_delivery_artifact_path_invalid")
        relative = PurePosixPath(artifact_path)
        if (
            relative.is_absolute() or ".." in relative.parts
            or not artifact_path.startswith(f"{package_prefix}/artifacts/")
            or artifact_path in expected_paths
        ):
            raise ProducerClaimError("inbox_delivery_artifact_path_invalid")
        expected_paths.add(artifact_path)
    if set(tree_entries) != expected_paths:
        raise ProducerClaimError("inbox_delivery_file_set_mismatch")
    with tempfile.TemporaryDirectory() as temp:
        extracted_root = Path(temp)
        for file_path in sorted(expected_paths):
            mode, object_type = tree_entries[file_path]
            if mode not in {"100644", "100755"} or object_type != "blob":
                raise ProducerClaimError("inbox_delivery_file_not_regular")
            payload = subprocess.run(
                ["git", "-C", str(inbox_root), "show", f"{revision}:{file_path}"],
                check=True, capture_output=True,
            ).stdout
            destination = extracted_root.joinpath(*PurePosixPath(file_path).parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(payload)
        try:
            package_errors = verify_delivery_package(delivery, extracted_root, delivery_path)
        except (OSError, ValueError) as error:
            raise ProducerClaimError("inbox_delivery_package_invalid") from error
        if package_errors:
            raise ProducerClaimError("inbox_delivery_package_invalid:" + ";".join(package_errors))
        try:
            validation = validate_delivery_packet(delivery, task, run, extracted_root)
        except (OSError, ValueError) as error:
            raise ProducerClaimError("inbox_delivery_preflight_failed") from error
        if validation.get("status") != "passed":
            raise ProducerClaimError("inbox_delivery_preflight_failed:" + ";".join(validation.get("errors", [])))
    return {
        "delivery_id": delivery_id,
        "inbox_revision": revision,
        "delivery_path": delivery_path,
        "delivery_digest": digest,
        "supersedes_delivery_id": delivery.get("supersedes_delivery_id"),
    }

def process_request(
    main_root: Path, request_id: str, processed_at: str | None = None,
    inbox_root: Path | None = None,
) -> dict[str, Any]:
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
        handoff = {}
        if request["operation"] == "handoff":
            if inbox_root is None:
                raise ProducerClaimError("inbox_checkout_unavailable")
            handoff = verify_handoff_package(main_root, inbox_root.resolve(), request)
        result = apply_operation(
            main_root,
            operation=request["operation"],
            owner_id=request["owner_id"],
            claim_id=request["claim_id"],
            now=timestamp,
            producer_result=request.get("producer_result"),
            delivery_id=handoff.get("delivery_id"),
            inbox_revision=handoff.get("inbox_revision"),
            delivery_path=handoff.get("delivery_path"),
            delivery_digest=handoff.get("delivery_digest"),
            supersedes_delivery_id=handoff.get("supersedes_delivery_id"),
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
    if result.get("delivery_id"):
        response["delivery_id"] = result["delivery_id"]
    if result.get("delivery_sha256"):
        response["delivery_sha256"] = result["delivery_sha256"]
    if result.get("inbox_revision"):
        response["inbox_revision"] = result["inbox_revision"]
    if message:
        response["message"] = message
    errors = validate_data(response, ROOT / "schemas/producer/claim-response.schema.json", catalog, "producer_claim_response")
    if errors:
        raise ClaimRequestError("claim_response_schema_invalid")
    payload = (json.dumps(response, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    write_atomic(response_path, payload)
    return response


def process_pending_requests(
    main_root: Path, processed_at: str | None = None, inbox_root: Path | None = None
) -> list[dict[str, Any]]:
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
        results.append(process_request(main_root, request_id, processed_at, inbox_root))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Process one V2 producer claim request.")
    parser.add_argument("--main-root", type=Path, required=True)
    parser.add_argument("--request-id")
    parser.add_argument("--all-pending", action="store_true")
    parser.add_argument("--processed-at")
    parser.add_argument("--inbox-root", type=Path)
    args = parser.parse_args()
    try:
        if args.all_pending:
            result = process_pending_requests(args.main_root, args.processed_at, args.inbox_root)
        elif args.request_id:
            result = process_request(args.main_root, args.request_id, args.processed_at, args.inbox_root)
        else:
            parser.error("provide --request-id or --all-pending")
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, ValueError) as error:
        print(f"V2 producer claim request stopped safely: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
