"""V2-toimituksen sisäisten artefakti- ja julkaisupyynnön viittausten tarkistus."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def validate_delivery_references(delivery: dict[str, Any], delivery_revision: str | None = None, expected_software_revision: str | None = None, expected_instance_revision: str | None = None) -> list[str]:
    """Tarkista viittaukset ja aikajärjestys skeemavalidoinnin lisäksi."""
    errors: list[str] = []
    delivery_id = delivery.get("delivery_id")
    if expected_software_revision and delivery.get("software_revision") != expected_software_revision:
        errors.append("software_revision | revision_mismatch | toimituksen ohjelmistorevisio ei vastaa run-tietueen revisiota")
    if expected_instance_revision and delivery.get("instance_revision") != expected_instance_revision:
        errors.append("instance_revision | revision_mismatch | toimituksen instanssirevisio ei vastaa run-tietueen revisiota")
    if delivery.get("supersedes_delivery_id") == delivery_id and delivery_id is not None:
        errors.append("supersedes_delivery_id | self_reference | toimitus ei voi korvata itseään")

    result = delivery.get("result", {})
    try:
        started = datetime.fromisoformat(result["started_at"])
        completed = datetime.fromisoformat(result["completed_at"])
        if completed <= started:
            errors.append("result.completed_at | time_order | valmistumisajan on oltava aloitusaikaa myöhempi")
    except (KeyError, TypeError, ValueError):
        errors.append("result | timestamp | toimituksen aloitus- ja valmistumisajat eivät ole kelvollisia ISO 8601 -aikaleimoja")

    artifacts = delivery.get("artifacts", [])
    artifact_ids: set[str] = set()
    artifact_paths: set[tuple[str, str]] = set()
    for index, artifact in enumerate(artifacts if isinstance(artifacts, list) else []):
        if not isinstance(artifact, dict):
            continue
        artifact_id = artifact.get("artifact_id")
        if artifact_id in artifact_ids:
            errors.append(f"artifacts[{index}].artifact_id | duplicate_reference | artifact_id esiintyy useammin kuin kerran")
        elif artifact_id:
            artifact_ids.add(artifact_id)

        repository = artifact.get("repository")
        path = artifact.get("path")
        if repository and path:
            key = (repository, path)
            if key in artifact_paths:
                errors.append(f"artifacts[{index}].path | duplicate_reference | sama artefaktipolku esiintyy useammin kuin kerran")
            artifact_paths.add(key)
        if delivery_revision and artifact.get("revision") != delivery_revision:
            errors.append(f"artifacts[{index}].revision | revision_mismatch | artefaktin revisio ei vastaa toimituscommitin revisiota")

    for index, artifact in enumerate(artifacts if isinstance(artifacts, list) else []):
        if not isinstance(artifact, dict):
            continue
        artifact_id = artifact.get("artifact_id")
        for derived_id in artifact.get("derived_from", []):
            if derived_id == artifact_id:
                errors.append(f"artifacts[{index}].derived_from | self_reference | artefakti ei voi johtaa itseensä")
            elif derived_id not in artifact_ids:
                errors.append(f"artifacts[{index}].derived_from | missing_reference | johdannaisviittaus osoittaa puuttuvaan artefaktiin '{derived_id}'")

    request_ids: set[str] = set()
    for index, request in enumerate(delivery.get("publication_requests", []) if isinstance(delivery.get("publication_requests", []), list) else []):
        if not isinstance(request, dict):
            continue
        request_id = request.get("publication_request_id")
        if request_id in request_ids:
            errors.append(f"publication_requests[{index}].publication_request_id | duplicate_reference | julkaisupyynnön tunniste esiintyy useammin kuin kerran")
        elif request_id:
            request_ids.add(request_id)
        for artifact_id in request.get("artifact_ids", []):
            if artifact_id not in artifact_ids:
                errors.append(f"publication_requests[{index}].artifact_ids | missing_reference | julkaisupyyntö viittaa puuttuvaan artefaktiin '{artifact_id}'")

    return errors
