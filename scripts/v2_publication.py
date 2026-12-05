"""V2:n yleinen julkaisupyyntöjen validointi, tyypitetyt artefaktit ja adapterireititys.

Moduuli muodostaa pysyvän julkaisuaikeen tiedot ja deterministisen payloadin.
Se ei tee Git-kirjoituksia: kutsuvan työnkulun on tallennettava palautettu run
ja tapahtumat samaan arkisto-haaran CAS-commitiin ennen main-haaran
muuttamista.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

from jsonschema import Draft202012Validator, ValidationError, SchemaError, FormatChecker

from scripts.v2_receiver import ReceiverError, safe_path, SECRET_PATTERNS
from scripts.validate_run import validate_event_stream, validate_run_references
from scripts.validate_schemas import load_schema_catalog, validate_data
from scripts.v2_receiver import utc_now

RUN_SCHEMA = Path(__file__).resolve().parents[1] / "schemas/receiver/run-v2.schema.json"
EVENT_SCHEMA = Path(__file__).resolve().parents[1] / "schemas/receiver/event-v2.schema.json"
RESERVED_PUBLIC_ROOTS = {
    ".github", ".git", "config", "data", "deliveries", "delivery-conflicts",
    "runs", "tasks", "schemas", "scripts", "tests", "docs",
}


class PublicationError(ValueError):
    """Julkaisupyyntö tai julkaisuaie hylätään turvallisesti."""


@dataclass(frozen=True)
class ArtifactInput:
    manifest: dict[str, Any]
    content: bytes
    parsed_json: Any | None = None


@dataclass(frozen=True)
class PublicationPayload:
    path: str
    content: bytes
    media_type: str
    # Stable digest of the logical publication unit. For RSS this is the item,
    # not the aggregate feed file, which can change during concurrent appends.
    content_digest: str | None = None
    # True only when an adapter found and verified this publication's existing logical unit.
    existing_publication_verified: bool = False


@dataclass(frozen=True)
class PublicationPlan:
    publication_id: str
    publication_request_id: str
    delivery_id: str
    target_id: str
    format: str
    artifact_ids: tuple[str, ...]
    payload: PublicationPayload
    content_digest: str
    payload_digest: str
    is_retry: bool
    already_published: bool
    findings: tuple[dict[str, str], ...] = ()


class PublicationAdapter(Protocol):
    def prepare(
        self,
        *,
        publication_id: str,
        request: dict[str, Any],
        target: dict[str, Any],
        artifacts: dict[str, ArtifactInput],
        existing_content: bytes | None = None,
    ) -> PublicationPayload:
        """Muodosta julkinen sisältö kirjoittamatta sitä repositorioon."""


class AdapterRegistry:
    """Formaattitunnisteisiin perustuva adapterirekisteri."""

    def __init__(self) -> None:
        self._adapters: dict[str, PublicationAdapter] = {}

    def register(self, format_id: str, adapter: PublicationAdapter) -> None:
        if not isinstance(format_id, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", format_id):
            raise PublicationError("invalid_adapter_format")
        if format_id in self._adapters:
            raise PublicationError("duplicate_adapter")
        if not callable(getattr(adapter, "prepare", None)):
            raise PublicationError("invalid_adapter")
        self._adapters[format_id] = adapter

    def resolve(self, format_id: str) -> PublicationAdapter:
        adapter = self._adapters.get(format_id)
        if adapter is None:
            raise PublicationError("unknown_publication_adapter")
        return adapter


def _validate_inline_schema(schema: dict[str, Any]) -> Draft202012Validator:
    if not isinstance(schema, dict):
        raise PublicationError("artifact_schema_missing_or_invalid")
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        raise PublicationError("unsupported_artifact_schema_version")
    def inspect_refs(value: Any) -> None:
        if isinstance(value, dict):
            ref = value.get("$ref")
            if ref is not None and (not isinstance(ref, str) or not ref.startswith("#/")):
                raise PublicationError("external_artifact_schema_ref_not_allowed")
            for child in value.values():
                inspect_refs(child)
        elif isinstance(value, list):
            for child in value:
                inspect_refs(child)
    inspect_refs(schema)
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as error:
        raise PublicationError("invalid_artifact_schema") from error
    return Draft202012Validator(schema, format_checker=FormatChecker())


def _load_artifacts(
    delivery: dict[str, Any],
    run: dict[str, Any],
    task: dict[str, Any],
    instance_root: Path,
    required_artifact_ids: set[str],
) -> dict[str, ArtifactInput]:
    delivery_id = delivery.get("delivery_id")
    accepted_id = run.get("accepted_delivery_id")
    if not delivery_id or accepted_id != delivery_id:
        raise PublicationError("delivery_not_accepted")
    delivery_receipt = next(
        (item for item in run.get("deliveries", []) if item.get("delivery_id") == delivery_id),
        None,
    )
    if not delivery_receipt or delivery_receipt.get("status") != "accepted":
        raise PublicationError("delivery_not_accepted")
    run_refs = {
        (item.get("delivery_id"), item.get("artifact_id"))
        for item in run.get("artifacts", [])
        if isinstance(item, dict)
    }
    schemas = task.get("resolved_config", {}).get("artifact_schemas", {})
    artifacts: dict[str, ArtifactInput] = {}
    for manifest in delivery.get("artifacts", []):
        artifact_id = manifest.get("artifact_id")
        if not artifact_id or artifact_id in artifacts:
            raise PublicationError("duplicate_or_missing_artifact_id")
        if manifest.get("repository") != "instance":
            raise PublicationError("unsupported_artifact_repository")
        if (delivery_id, artifact_id) not in run_refs:
            raise PublicationError("artifact_not_registered_in_run")
        try:
            path = safe_path(instance_root, manifest.get("path", ""))
            content = path.read_bytes()
        except (OSError, ReceiverError) as error:
            raise PublicationError("artifact_unavailable") from error
        if len(content) != manifest.get("size_bytes"):
            raise PublicationError("artifact_size_mismatch")
        if hashlib.sha256(content).hexdigest() != manifest.get("sha256"):
            raise PublicationError("artifact_digest_mismatch")
        parsed = None
        media_type = manifest.get("media_type", "").lower()
        # Every artifact is integrity-checked, but only artifacts explicitly
        # selected for publication need a task-snapshot schema. Auxiliary
        # evidence datasets remain archived and must not block publication of
        # a different artifact merely because their schema was not part of an
        # older immutable task snapshot.
        if media_type in ("application/json", "application/ld+json") and artifact_id in required_artifact_ids:
            try:
                parsed = json.loads(content.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise PublicationError("invalid_json_artifact") from error
            artifact_type = manifest.get("artifact_type")
            schema = schemas.get(artifact_type) if isinstance(schemas, dict) else None
            validator = _validate_inline_schema(schema)
            try:
                validator.validate(parsed)
            except ValidationError as error:
                raise PublicationError("json_artifact_schema_validation_failed") from error
        public_fields = (
            "artifact_id", "artifact_type", "media_type", "title",
            "description", "created_at", "derived_from",
        )
        public_manifest = {
            key: manifest[key] for key in public_fields if key in manifest
        }
        artifacts[artifact_id] = ArtifactInput(
            manifest=public_manifest, content=content, parsed_json=parsed
        )
    return artifacts


def _validate_public_path(path: str) -> str:
    if not isinstance(path, str) or not path or "\\" in path or "\x00" in path:
        raise PublicationError("invalid_publication_path")
    pure = PurePosixPath(path)
    if pure.is_absolute() or any(part in ("", ".", "..") for part in path.split("/")):
        raise PublicationError("unsafe_publication_path")
    if pure.parts[0].lower() in RESERVED_PUBLIC_ROOTS:
        raise PublicationError("reserved_publication_path")
    return pure.as_posix()


def _validate_payload(payload: PublicationPayload) -> tuple[str, tuple[dict[str, str], ...]]:
    if not isinstance(payload, PublicationPayload) or not isinstance(payload.content, bytes):
        raise PublicationError("invalid_adapter_payload")
    if not isinstance(payload.media_type, str) or "/" not in payload.media_type:
        raise PublicationError("invalid_publication_media_type")
    if not payload.content:
        raise PublicationError("empty_publication_payload")
    if payload.content_digest is not None and not re.fullmatch(r"[0-9a-f]{64}", payload.content_digest):
        raise PublicationError("invalid_publication_content_digest")
    path = _validate_public_path(payload.path)
    findings: list[dict[str, str]] = []
    for pattern, severity, code in SECRET_PATTERNS:
        if pattern.search(payload.content):
            findings.append({"severity": severity, "code": code, "path": path})
    if any(item["severity"] in ("critical", "high") for item in findings):
        raise PublicationError("public_content_security_block")
    return path, tuple(findings)


def _event(
    run_id: str,
    sequence: int,
    event_type: str,
    occurred_at: str,
    *,
    publication_id: str,
    publication_request_id: str,
    delivery_id: str,
    target_id: str,
    details: dict[str, Any],
) -> dict[str, Any]:
    return {
        "event_id": str(uuid.uuid4()),
        "run_id": run_id,
        "sequence": sequence,
        "event_type": event_type,
        "occurred_at": occurred_at,
        "actor": {"type": "system"},
        "references": {
            "publication_id": publication_id,
            "publication_request_id": publication_request_id,
            "delivery_id": delivery_id,
            "target_id": target_id,
        },
        "details": details,
    }


def prepare_publications(
    delivery: dict[str, Any],
    task: dict[str, Any],
    run: dict[str, Any],
    instance_root: Path,
    adapters: AdapterRegistry,
    *,
    prior_events: list[dict[str, Any]] | None = None,
    existing_content_by_target: dict[str, bytes] | None = None,
    existing_content_by_publication: dict[str, bytes] | None = None,
    superseded_publications_by_delivery: dict[str, dict[str, str]] | None = None,
    occurred_at: str | None = None,
) -> dict[str, Any]:
    """Validoi julkaisut ja muodosta arkistoon tallennettavat intentiot ja payloadit.

    Palauttaa uuden run-tietueen, vain uudet tapahtumat ja payload-suunnitelmat.
    Kutsujan on tallennettava run+events atomisesti arkistohaaraan ennen main-kirjoitusta.
    """
    occurred_at = occurred_at or utc_now()
    history = list(prior_events or [])
    if len(history) != int(run.get("last_event_sequence", 0)):
        raise PublicationError("event_history_incomplete")
    errors = validate_run_references(run)
    if errors:
        raise PublicationError("run_references_invalid")
    requests = delivery.get("publication_requests", [])
    if not isinstance(requests, list):
        raise PublicationError("invalid_publication_requests")
    required_artifact_ids: set[str] = set()
    for request in requests:
        if not isinstance(request, dict):
            raise PublicationError("invalid_publication_request")
        artifact_ids = request.get("artifact_ids")
        if not isinstance(artifact_ids, list) or not artifact_ids:
            raise PublicationError("invalid_publication_artifact_ids")
        if any(not isinstance(artifact_id, str) or not artifact_id for artifact_id in artifact_ids):
            raise PublicationError("invalid_publication_artifact_ids")
        required_artifact_ids.update(artifact_ids)
    artifacts = _load_artifacts(delivery, run, task, instance_root, required_artifact_ids)
    resolved = task.get("resolved_config", {})
    target_list = resolved.get("publication_targets", [])
    if not isinstance(target_list, list):
        raise PublicationError("invalid_publication_targets")
    targets: dict[str, dict[str, Any]] = {}
    for target in target_list:
        if not isinstance(target, dict) or not isinstance(target.get("id"), str):
            raise PublicationError("invalid_publication_target")
        if target["id"] in targets:
            raise PublicationError("duplicate_publication_target")
        targets[target["id"]] = target

    existing = {item.get("publication_request_id"): item for item in run.get("publications", [])}
    seen_requests: set[str] = set()
    updated_run = copy.deepcopy(run)
    new_events: list[dict[str, Any]] = []
    plans: list[PublicationPlan] = []
    working_content_by_target = dict(existing_content_by_target or {})
    sequence = int(updated_run.get("last_event_sequence", 0))

    for request in requests:
        if not isinstance(request, dict):
            raise PublicationError("invalid_publication_request")
        request_id = request.get("publication_request_id")
        if not isinstance(request_id, str) or request_id in seen_requests:
            raise PublicationError("duplicate_or_missing_publication_request_id")
        seen_requests.add(request_id)
        target_id = request.get("target_id")
        target = targets.get(target_id)
        if target is None:
            raise PublicationError("unknown_publication_target")
        if target.get("enabled") is not True:
            raise PublicationError("publication_target_disabled")
        format_id = target.get("format")
        adapter = adapters.resolve(format_id)
        target_bytes = json.dumps(target, ensure_ascii=False, sort_keys=True).encode("utf-8")
        if any(pattern.search(target_bytes) and severity in ("critical", "high")
               for pattern, severity, _ in SECRET_PATTERNS):
            raise PublicationError("publication_target_secret_detected")
        artifact_ids = request.get("artifact_ids")
        if not isinstance(artifact_ids, list) or not artifact_ids or len(set(artifact_ids)) != len(artifact_ids):
            raise PublicationError("invalid_publication_artifact_ids")
        if any(artifact_id not in artifacts for artifact_id in artifact_ids):
            raise PublicationError("publication_artifact_missing")
        selected = {artifact_id: artifacts[artifact_id] for artifact_id in artifact_ids}
        prior = existing.get(request_id)
        is_retry = prior is not None
        if prior:
            if (prior.get("delivery_id") != delivery.get("delivery_id")
                    or prior.get("target_id") != target_id
                    or prior.get("artifact_ids") != artifact_ids):
                raise PublicationError("publication_request_conflict")
            publication_id = prior["publication_id"]
            requested_publication_id = request.get("publication_id")
            if requested_publication_id is not None and requested_publication_id != publication_id:
                raise PublicationError("publication_request_id_conflict")
        else:
            duplicate_delivery_publication = next((
                item for item in updated_run.get("publications", [])
                if item.get("delivery_id") == delivery.get("delivery_id")
                and item.get("target_id") == target_id
                and item.get("artifact_ids") == artifact_ids
            ), None)
            if duplicate_delivery_publication:
                raise PublicationError("duplicate_delivery_publication")
            requested_publication_id = request.get("publication_id")
            if requested_publication_id is not None:
                if (not isinstance(requested_publication_id, str)
                        or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", requested_publication_id)
                        or len(requested_publication_id) > 120):
                    raise PublicationError("invalid_publication_id")
                if any(item.get("publication_id") == requested_publication_id
                       for item in updated_run.get("publications", [])):
                    raise PublicationError("duplicate_publication_id")
                publication_id = requested_publication_id
            else:
                publication_id = str(uuid.uuid4())
        request_context = dict(request)
        task_ref = delivery.get("task_ref", {})
        if not isinstance(task_ref, dict):
            raise PublicationError("delivery_task_ref_invalid")
        request_context["topic_id"] = task_ref.get("topic_id")
        request_context["task_type"] = task_ref.get("task_type")
        first_artifact = selected[artifact_ids[0]]
        request_context.setdefault(
            "published_at",
            first_artifact.manifest.get("created_at") or run.get("issued_at"),
        )
        supersedes_delivery_id = delivery.get("supersedes_delivery_id")
        if supersedes_delivery_id:
            superseded_by_target = (superseded_publications_by_delivery or {}).get(
                supersedes_delivery_id, {}
            )
            previous_publication_id = superseded_by_target.get(target_id)
            if previous_publication_id and previous_publication_id != publication_id:
                request_context["supersedes_publication_id"] = previous_publication_id
        accumulates_target_content = bool(getattr(adapter, "accumulates_existing_content", False))
        existing_content = (
            working_content_by_target.get(target_id)
            if accumulates_target_content
            else (existing_content_by_publication or {}).get(publication_id)
        )
        payload = adapter.prepare(
            publication_id=publication_id,
            request=request_context,
            target=copy.deepcopy(target),
            artifacts=selected,
            existing_content=existing_content,
        )
        prior_event = next((
            event for event in history
            if event.get("event_type") == "publication_started"
            and event.get("references", {}).get("publication_id") == publication_id
        ), None)
        path, findings = _validate_payload(payload)
        payload_digest = hashlib.sha256(payload.content).hexdigest()
        digest = payload.content_digest or payload_digest
        if prior_event:
            prior_digest = prior_event.get("details", {}).get("content_digest")
            prior_path = prior_event.get("details", {}).get("path")
            if prior_path != path:
                raise PublicationError("publication_payload_conflict")
            if prior_digest != digest:
                # Preserve an immutable historical digest only when the adapter
                # independently verified the already-published logical item.
                if not (
                    prior.get("status") == "published"
                    and payload.existing_publication_verified
                ):
                    raise PublicationError("publication_payload_conflict")
                digest = prior_digest
        else:
            if is_retry:
                raise PublicationError("publication_intent_missing")
            sequence += 1
            event = _event(
                run["run_id"], sequence, "publication_started", occurred_at,
                publication_id=publication_id,
                publication_request_id=request_id,
                delivery_id=delivery["delivery_id"],
                target_id=target_id,
                details={
                    "content_digest": digest,
                    "path": path,
                    "media_type": payload.media_type,
                },
            )
            catalog, catalog_errors = load_schema_catalog()
            event_errors = validate_data(event, EVENT_SCHEMA, catalog, "publication_started")
            if catalog_errors or event_errors:
                diagnostic = "; ".join((catalog_errors + event_errors)[:5])
                raise PublicationError("publication_event_invalid:" + diagnostic)
            new_events.append(event)
            updated_run["publications"].append({
                "publication_id": publication_id,
                "publication_request_id": request_id,
                "delivery_id": delivery["delivery_id"],
                "target_id": target_id,
                "artifact_ids": list(artifact_ids),
                "status": "pending",
                "published_path": path,
                "verification_status": "not_run",
            })
        plans.append(PublicationPlan(
            publication_id=publication_id,
            publication_request_id=request_id,
            delivery_id=delivery["delivery_id"],
            target_id=target_id,
            format=format_id,
            artifact_ids=tuple(artifact_ids),
            payload=PublicationPayload(path=path, content=payload.content, media_type=payload.media_type),
            content_digest=digest,
            payload_digest=payload_digest,
            is_retry=is_retry,
            already_published=bool(prior and prior.get("status") == "published"),
            findings=findings,
        ))
        if accumulates_target_content:
            working_content_by_target[target_id] = payload.content

    updated_run["last_event_sequence"] = sequence
    if new_events:
        updated_run["updated_at"] = occurred_at
    catalog, catalog_errors = load_schema_catalog()
    if catalog_errors or validate_data(updated_run, RUN_SCHEMA, catalog, "publication_run"):
        raise PublicationError("publication_run_invalid")
    if validate_run_references(updated_run):
        raise PublicationError("publication_run_references_invalid")
    if validate_event_stream(history + new_events, run["run_id"], last_event_sequence=sequence):
        raise PublicationError("publication_event_sequence_invalid")
    return {"run": updated_run, "events": new_events, "plans": plans}
