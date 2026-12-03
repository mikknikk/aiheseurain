"""V2-run-tietueiden ja append-only-tapahtumavirtojen viittaustarkistukset."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def validate_run_references(run: dict[str, Any]) -> list[str]:
    """Tarkista run-tietueen toimitus-, artefakti- ja julkaisukytkennät."""
    errors: list[str] = []
    deliveries = run.get("deliveries", [])
    delivery_by_id: dict[str, dict[str, Any]] = {}
    for index, delivery in enumerate(deliveries if isinstance(deliveries, list) else []):
        if not isinstance(delivery, dict):
            continue
        delivery_id = delivery.get("delivery_id")
        if delivery_id in delivery_by_id:
            errors.append(f"deliveries[{index}].delivery_id | duplicate_reference | toimitustunniste esiintyy useammin kuin kerran")
        elif delivery_id:
            delivery_by_id[delivery_id] = delivery

    accepted_id = run.get("accepted_delivery_id")
    superseded_delivery_ids = {
        item.get("delivery_id") for item in delivery_by_id.values()
        if item.get("status") == "superseded"
    }
    if accepted_id is not None:
        accepted = delivery_by_id.get(accepted_id)
        if accepted is None:
            errors.append("accepted_delivery_id | missing_reference | hyväksyttyä toimitusta ei löydy deliveries-taulukosta")
        elif accepted.get("status") != "accepted":
            errors.append("accepted_delivery_id | status_mismatch | hyväksytyksi osoitetun toimituksen tilan on oltava accepted")

    artifact_refs: set[tuple[str, str]] = set()
    for index, artifact in enumerate(run.get("artifacts", []) if isinstance(run.get("artifacts", []), list) else []):
        if not isinstance(artifact, dict):
            continue
        delivery_id = artifact.get("delivery_id")
        artifact_id = artifact.get("artifact_id")
        if delivery_id not in delivery_by_id:
            errors.append(f"artifacts[{index}].delivery_id | missing_reference | artefaktin toimitusta ei löydy")
        if delivery_id != accepted_id and delivery_id not in superseded_delivery_ids:
            errors.append(f"artifacts[{index}] | delivery_mismatch | artefaktin on viitattava hyväksyttyyn tai korvatuksi merkittyyn toimitukseen")
        key = (delivery_id, artifact_id)
        if key in artifact_refs:
            errors.append(f"artifacts[{index}] | duplicate_reference | sama artefaktiviittaus esiintyy useammin kuin kerran")
        artifact_refs.add(key)

    publication_ids: set[str] = set()
    request_ids: set[str] = set()
    for index, publication in enumerate(run.get("publications", []) if isinstance(run.get("publications", []), list) else []):
        if not isinstance(publication, dict):
            continue
        publication_id = publication.get("publication_id")
        request_id = publication.get("publication_request_id")
        if publication_id in publication_ids:
            errors.append(f"publications[{index}].publication_id | duplicate_reference | julkaisun tunniste esiintyy useammin kuin kerran")
        elif publication_id:
            publication_ids.add(publication_id)
        if request_id in request_ids:
            errors.append(f"publications[{index}].publication_request_id | duplicate_reference | julkaisupyynnön tunniste esiintyy useammin kuin kerran")
        elif request_id:
            request_ids.add(request_id)
        delivery_id = publication.get("delivery_id")
        if delivery_id not in delivery_by_id:
            errors.append(f"publications[{index}].delivery_id | missing_reference | julkaisun toimitusta ei löydy")
        is_superseded = publication.get("status") == "superseded"
        if delivery_id != accepted_id and not (is_superseded and delivery_id in superseded_delivery_ids):
            errors.append(f"publications[{index}].delivery_id | delivery_mismatch | julkaisun on viitattava hyväksyttyyn tai korvatuksi merkittyyn toimitukseen")
        if not is_superseded:
            for artifact_id in publication.get("artifact_ids", []):
                if (delivery_id, artifact_id) not in artifact_refs:
                    errors.append(f"publications[{index}].artifact_ids | missing_reference | julkaisu viittaa run-tietueesta puuttuvaan artefaktiin '{artifact_id}'")

    return errors


def validate_event_stream(events: list[dict[str, Any]], run_id: str | None = None,
                          last_event_sequence: int | None = None) -> list[str]:
    """Tarkista tapahtumavirran järjestys, yksilöllisyys ja ajallinen monotonisuus."""
    errors: list[str] = []
    seen_ids: set[str] = set()
    previous_time: datetime | None = None
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            errors.append(f"events[{index}] | type | tapahtuman on oltava objekti")
            continue
        event_id = event.get("event_id")
        if event_id in seen_ids:
            errors.append(f"events[{index}].event_id | duplicate_reference | tapahtumatunniste esiintyy useammin kuin kerran")
        elif event_id:
            seen_ids.add(event_id)
        expected_sequence = index + 1
        if event.get("sequence") != expected_sequence:
            errors.append(f"events[{index}].sequence | sequence_gap | tapahtumajonon järjestysnumeron on oltava {expected_sequence}")
        if run_id is not None and event.get("run_id") != run_id:
            errors.append(f"events[{index}].run_id | run_mismatch | tapahtuma kuuluu eri ajoon")
        try:
            occurred_at = datetime.fromisoformat(event["occurred_at"])
            if previous_time is not None and occurred_at < previous_time:
                errors.append(f"events[{index}].occurred_at | time_order | tapahtumien aikaleimat eivät ole nousevassa järjestyksessä")
            previous_time = occurred_at
        except (KeyError, TypeError, ValueError):
            errors.append(f"events[{index}].occurred_at | timestamp | tapahtuman aikaleima ei ole kelvollinen ISO 8601 -aikaleima")

    if last_event_sequence is not None and last_event_sequence != len(events):
        errors.append("last_event_sequence | sequence_mismatch | run-tietueen viimeinen tapahtumajärjestysnumero ei vastaa tapahtumavirran pituutta")
    return errors
