"""Yhteisen seuranta- ja ylläpitojonon deterministiset valintasäännöt.

Tämä moduuli ei tee GitHub-kirjoituksia eikä muuta instanssin määrityksiä.
Se käsittelee ohjauskerroksen jo kelpoisuustarkistetut ehdokkaat ja tarjoaa
testattavat säännöt valintaan, maintenance-triggerien tunnistamiseen sekä
määräaikojen ja rajattujen teknisten uudelleenyritysten laskentaan.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


CLASSES = ("tracking", "maintenance")


def parse_time(value: str) -> datetime:
    """Lue yksiselitteinen ISO 8601 -aikaleima, jossa on UTC-offset."""
    if not isinstance(value, str):
        raise ValueError("Aikaleiman on oltava merkkijono.")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Aikaleimasta puuttuu UTC-offset.")
    return parsed.astimezone(timezone.utc)


def format_time(value: datetime) -> str:
    """Muodosta ISO 8601 -aikaleima offsetin kanssa."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Aikaleiman on oltava aikavyöhyketietoinen.")
    return value.isoformat(timespec="seconds")


def maintenance_trigger_is_eligible(
    trigger: dict[str, Any],
    *,
    scheduled_due: bool = False,
    event: dict[str, Any] | None = None,
    manual_request: dict[str, Any] | None = None,
    consumed_event_ids: set[str] | None = None,
) -> tuple[bool, str]:
    """Tarkista scheduled-, event- tai manual-trigger ilman oletuskäynnistystä."""
    mode = trigger.get("mode")
    consumed = consumed_event_ids or set()
    if mode == "scheduled":
        return (scheduled_due, "scheduled_due" if scheduled_due else "not_due")
    if mode == "event":
        if not trigger.get("event_type") or not event:
            return False, "event_missing"
        event_id = event.get("event_id")
        if event.get("event_type") != trigger["event_type"] or not event_id:
            return False, "event_mismatch"
        if event_id in consumed:
            return False, "duplicate_event"
        return True, "event_match"
    if mode == "manual":
        requester = trigger.get("requester_id")
        if not requester or not manual_request:
            return False, "manual_request_missing"
        if manual_request.get("maintenance_task_id") != trigger.get("maintenance_task_id"):
            return False, "manual_task_mismatch"
        if manual_request.get("requester_id") != requester or not manual_request.get("request_id"):
            return False, "manual_request_invalid"
        return True, "manual_request_match"
    return False, "unknown_trigger"


def select_candidate(
    candidates: list[dict[str, Any]],
    *,
    now: str,
    last_task_class: str | None,
    consecutive_count: int,
    max_consecutive_same_class: int,
) -> dict[str, Any]:
    """Valitse yksi kelpoinen tehtävä yhteisestä jonosta.

    Vanhentuneet ehdokkaat palautetaan expired-listassa. Luokkien välillä
    suositaan vuorottelua: jos edellinen luokka on saavuttanut konfiguroidun
    peräkkäisrajan ja toisessa luokassa on ehdokkaita, luokkaa vaihdetaan.
    Muulloin vanhin kelpoinen ehdokas ratkaisee luokan. Luokan sisällä
    vanhin due_at voittaa; tasatilanne ratkaistaan vakaalla candidate_id:llä.
    """
    current = parse_time(now)
    if max_consecutive_same_class < 1:
        raise ValueError("max_consecutive_same_class on oltava vähintään 1.")
    if last_task_class not in (None, *CLASSES):
        raise ValueError("Tuntematon last_task_class.")
    if consecutive_count < 0:
        raise ValueError("consecutive_count ei voi olla negatiivinen.")

    expired: list[str] = []
    eligible: dict[str, list[dict[str, Any]]] = {name: [] for name in CLASSES}
    rejected: list[dict[str, str]] = []
    for candidate in candidates:
        candidate_id = str(candidate.get("candidate_id", ""))
        task_class = candidate.get("task_class")
        if not candidate_id or task_class not in CLASSES:
            rejected.append({"candidate_id": candidate_id, "reason": "invalid_identity"})
            continue
        try:
            due = parse_time(candidate["due_at"])
            expiry = parse_time(candidate["expires_at"]) if candidate.get("expires_at") else None
        except (KeyError, TypeError, ValueError):
            rejected.append({"candidate_id": candidate_id, "reason": "invalid_time"})
            continue
        if expiry is not None and current >= expiry:
            expired.append(candidate_id)
            continue
        if due > current or candidate.get("eligible") is not True:
            continue
        normalized = dict(candidate)
        normalized["_due"] = due
        eligible[task_class].append(normalized)

    for values in eligible.values():
        values.sort(key=lambda item: (item["_due"], item["candidate_id"]))

    available = [name for name in CLASSES if eligible[name]]
    if not available:
        return {"selected": None, "expired": sorted(expired), "rejected": rejected}

    if len(available) == 2 and last_task_class in CLASSES:
        other = "maintenance" if last_task_class == "tracking" else "tracking"
        if consecutive_count >= max_consecutive_same_class:
            selected_class = other
        else:
            selected_class = min(
                available,
                key=lambda name: (eligible[name][0]["_due"], name),
            )
    else:
        selected_class = min(
            available,
            key=lambda name: (eligible[name][0]["_due"], name),
        )

    selected = dict(eligible[selected_class][0])
    selected.pop("_due", None)
    return {
        "selected": selected,
        "selected_class": selected_class,
        "expired": sorted(expired),
        "rejected": rejected,
    }


def deadline_state(*, now: str, deadline_at: str) -> str:
    """Palauta active tai timed_out tehtävän toimitusmääräajan perusteella."""
    return "timed_out" if parse_time(now) >= parse_time(deadline_at) else "active"


def retry_decision(
    *,
    now: str,
    deadline_at: str,
    attempt_number: int,
    max_attempts: int,
    initial_delay_seconds: int,
    multiplier: float,
    max_delay_seconds: int,
    jitter_percent: int,
    error_class: str,
    idempotent: bool,
    run_id: str,
    attempt_id: str,
) -> dict[str, Any]:
    """Laske konfiguroitu, deterministisesti jitteröity tekninen retry.

    max_attempts sisältää alkuperäisen yrityksen. Vain tilapäinen, idempotentti
    tekninen virhe voi saada automaattisen retry-päätöksen.
    """
    if min(attempt_number, max_attempts, initial_delay_seconds, max_delay_seconds) < 1:
        raise ValueError("Yritys- ja viivearvojen on oltava positiivisia.")
    if multiplier < 1 or not 0 <= jitter_percent <= 100:
        raise ValueError("Virheellinen retry multiplier tai jitter.")
    if error_class != "transient" or not idempotent:
        return {"retry": False, "reason": "not_retryable"}
    if attempt_number >= max_attempts:
        return {"retry": False, "reason": "attempt_limit"}
    now_dt = parse_time(now)
    deadline = parse_time(deadline_at)
    if now_dt >= deadline:
        return {"retry": False, "reason": "deadline_reached"}

    raw_delay = initial_delay_seconds * (multiplier ** (attempt_number - 1))
    delay = min(max_delay_seconds, int(raw_delay))
    seed = hashlib.sha256(f"{run_id}:{attempt_id}:{attempt_number}".encode()).digest()
    fraction = int.from_bytes(seed[:4], "big") / (2**32 - 1)
    spread = delay * jitter_percent / 100
    adjusted = max(1, int(round(delay + ((fraction * 2) - 1) * spread)))
    next_time = now_dt + timedelta(seconds=adjusted)
    if next_time >= deadline:
        return {"retry": False, "reason": "retry_after_deadline"}
    return {
        "retry": True,
        "delay_seconds": adjusted,
        "next_attempt_at": format_time(next_time),
        "reason": "transient_idempotent_error",
    }


def main() -> int:
    """Validoi normalisoidun ehdokastiedoston ja tulosta valintapäätös."""
    parser = argparse.ArgumentParser(description="Valitse yksi yhteisen jonon ehdokas.")
    parser.add_argument("--candidates", required=True, help="Normalisoitujen ehdokkaiden JSON-tiedosto.")
    parser.add_argument("--now", required=True, help="Offsetillinen ISO 8601 -aikaleima.")
    parser.add_argument("--last-task-class", choices=CLASSES)
    parser.add_argument("--consecutive-count", type=int, default=0)
    parser.add_argument("--max-consecutive-same-class", type=int, required=True)
    args = parser.parse_args()
    candidates = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
    if not isinstance(candidates, list):
        parser.error("Ehdokastiedoston juuren on oltava JSON-taulukko.")
    result = select_candidate(
        candidates,
        now=args.now,
        last_task_class=args.last_task_class,
        consecutive_count=args.consecutive_count,
        max_consecutive_same_class=args.max_consecutive_same_class,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
