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
import uuid
import calendar
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pathlib import Path
from typing import Any


CLASSES = ("tracking", "production", "maintenance")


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
        if not manual_request:
            return False, "manual_request_missing"
        if manual_request.get("maintenance_task_id") != trigger.get("maintenance_task_id"):
            return False, "manual_task_mismatch"
        if not manual_request.get("requester_id") or not manual_request.get("request_id"):
            return False, "manual_request_invalid"
        return True, "manual_request_match"
    return False, "unknown_trigger"



def production_trigger_is_eligible(
    execution: dict[str, Any],
    *,
    scheduled_due: bool = False,
    event: dict[str, Any] | None = None,
    manual_request: dict[str, Any] | None = None,
    consumed_event_ids: set[str] | None = None,
) -> tuple[bool, str]:
    """Tarkista production-määrityksen triggeri ja sen eksplisiittinen syöte."""
    mode = execution.get("mode")
    consumed = consumed_event_ids or set()
    if mode == "scheduled":
        return (scheduled_due, "scheduled_due" if scheduled_due else "not_due")
    if mode == "event":
        if not execution.get("event_type") or not event:
            return False, "event_missing"
        event_id = event.get("event_id")
        if event.get("event_type") != execution["event_type"] or not event_id:
            return False, "event_mismatch"
        if event_id in consumed:
            return False, "duplicate_event"
        return True, "event_match"
    if mode == "manual":
        if not manual_request:
            return False, "manual_request_missing"
        if manual_request.get("production_task_id") is None or not manual_request.get("request_id"):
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

    if len(available) > 1 and last_task_class in available and consecutive_count >= max_consecutive_same_class:
        alternatives = [name for name in available if name != last_task_class]
        selected_class = min(
            alternatives,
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



def _cron_values(field: str, minimum: int, maximum: int, *, sunday_alias: bool = False) -> set[int]:
    """Jäsennä cron-kentän numerot, listat, välit ja askelvälit."""
    values: set[int] = set()
    for part in field.split(","):
        if not part:
            raise ValueError("Cron-kentässä on tyhjä listaosa.")
        base, slash, step_text = part.partition("/")
        step = int(step_text) if slash else 1
        if step < 1:
            raise ValueError("Cron-askeleen on oltava positiivinen.")
        if base == "*":
            start, end = minimum, maximum
        elif "-" in base:
            left, right = base.split("-", 1)
            start, end = int(left), int(right)
        else:
            start = int(base)
            end = maximum if slash else start
        if start < minimum or end > maximum or start > end:
            raise ValueError("Cron-kentän arvo on sallitun alueen ulkopuolella.")
        values.update(range(start, end + 1, step))
    if sunday_alias and 7 in values:
        values.add(0)
        values.discard(7)
    return values


def parse_cron(expression: str) -> tuple[set[int], set[int], set[int], set[int], set[int]]:
    """Tarkista ja jäsennä viisikenttäinen numeerinen cron-lauseke."""
    if not isinstance(expression, str):
        raise ValueError("Cron-lausekkeen on oltava merkkijono.")
    fields = expression.split()
    if len(fields) != 5:
        raise ValueError("Cron-lausekkeessa on oltava viisi kenttää.")
    return (
        _cron_values(fields[0], 0, 59),
        _cron_values(fields[1], 0, 23),
        _cron_values(fields[2], 1, 31),
        _cron_values(fields[3], 1, 12),
        _cron_values(fields[4], 0, 7, sunday_alias=True),
    )


def cron_matches(expression: str, local_time: datetime) -> bool:
    """Tarkista cron-osuma paikallisessa IANA-aikavyöhykkeessä."""
    minute, hour, day, month, weekday = parse_cron(expression)
    if local_time.minute not in minute or local_time.hour not in hour or local_time.month not in month:
        return False
    cron_weekday = (local_time.weekday() + 1) % 7
    day_match = local_time.day in day
    weekday_match = cron_weekday in weekday
    fields = expression.split()
    day_wild = fields[2].startswith("*")
    weekday_wild = fields[4].startswith("*")
    calendar_match = day_match and weekday_match if day_wild or weekday_wild else day_match or weekday_match
    return calendar_match


def latest_cron_occurrence(
    expression: str,
    *,
    now: str,
    timezone_name: str,
    not_before: str | None = None,
    search_days: int = 146097,
) -> str | None:
    """Etsi viimeisin cron-erääntyminen; ei muodosta väliin jääneistä ajoista jonoa."""
    zone = ZoneInfo(timezone_name)
    current = parse_time(now).astimezone(zone)
    lower = parse_time(not_before).astimezone(zone) if not_before else current - timedelta(days=search_days)
    minutes, hours, days, months, weekdays = parse_cron(expression)
    cursor_date = current.date()
    while cursor_date >= lower.date():
        cron_weekday = (cursor_date.weekday() + 1) % 7
        day_match = cursor_date.day in days
        weekday_match = cron_weekday in weekdays
        fields = expression.split()
        day_wild = fields[2] == "*"
        weekday_wild = fields[4] == "*"
        calendar_match = day_match and weekday_match if day_wild or weekday_wild else day_match or weekday_match
        if cursor_date.month in months and calendar_match:
            # Tarkista saman päivän mahdolliset kellonajat uusimmasta vanhimpaan.
            for hour in sorted(hours, reverse=True):
                for minute in sorted(minutes, reverse=True):
                    candidates = []
                    for fold in (1, 0):
                        local_candidate = datetime(
                            cursor_date.year, cursor_date.month, cursor_date.day,
                            hour, minute, tzinfo=zone, fold=fold,
                        )
                        normalized = local_candidate.astimezone(timezone.utc).astimezone(zone)
                        # DST-aukon olematonta paikallista kellonaikaa ei ajeta.
                        if (normalized.hour, normalized.minute) != (hour, minute):
                            continue
                        if normalized.astimezone(timezone.utc) <= current.astimezone(timezone.utc) and normalized.astimezone(timezone.utc) >= lower.astimezone(timezone.utc):
                            candidates.append(normalized)
                    if candidates:
                        return format_time(max(candidates, key=lambda value: value.astimezone(timezone.utc)))
        cursor_date -= timedelta(days=1)
    return None

def add_interval(value: datetime, interval: dict[str, Any]) -> datetime:
    """Lisää kalenteri- tai kellovälin säilyttäen alkuperäisen aikatauluankkurin."""
    amount = interval.get("value")
    unit = interval.get("unit")
    if type(amount) is not int or amount < 1:
        raise ValueError("Suoritusvälin arvon on oltava positiivinen kokonaisluku.")
    if unit == "minute":
        return value + timedelta(minutes=amount)
    if unit == "hour":
        return value + timedelta(hours=amount)
    if unit == "day":
        return value + timedelta(days=amount)
    if unit == "week":
        return value + timedelta(weeks=amount)
    if unit == "month":
        month_index = value.year * 12 + value.month - 1 + amount
        year, month_zero = divmod(month_index, 12)
        month = month_zero + 1
        day = min(value.day, calendar.monthrange(year, month)[1])
        return value.replace(year=year, month=month, day=day)
    raise ValueError("Tuntematon suoritusvälin yksikkö.")


def latest_interval_due(
    initial_due_at: str,
    interval: dict[str, Any],
    *,
    now: str,
    timezone_name: str | None = None,
) -> str | None:
    """Laske viimeisin suunniteltu erääntymishetki alkuperäisestä paikallisesta ankkurista.

    Minuutit ja tunnit ovat kuluneita aikoja. Päivät, viikot ja kuukaudet ovat
    paikallisen kalenterin välejä, joten kellonaika säilyy kesä-/talviajan yli.
    """
    anchor = datetime.fromisoformat(initial_due_at)
    current_utc = parse_time(now)
    if anchor.tzinfo is None or anchor.utcoffset() is None:
        raise ValueError("initial_due_at tarvitsee UTC-offsetin.")
    zone = ZoneInfo(timezone_name) if timezone_name else anchor.tzinfo
    anchor_local = anchor.astimezone(zone)
    current_local = current_utc.astimezone(zone)
    if anchor_local.astimezone(timezone.utc) > current_utc:
        return None
    unit, amount = interval.get("unit"), interval.get("value")
    if type(amount) is not int or amount < 1:
        raise ValueError("Virheellinen interval-arvo.")
    if unit in {"minute", "hour"}:
        seconds = {"minute": 60, "hour": 3600}[unit] * amount
        elapsed = (current_utc - anchor_local.astimezone(timezone.utc)).total_seconds()
        steps = int(elapsed // seconds)
        due = anchor_local.astimezone(timezone.utc) + timedelta(seconds=steps * seconds)
        return format_time(due.astimezone(zone))
    if unit in {"day", "week"}:
        days = amount * (7 if unit == "week" else 1)
        elapsed_days = (current_local.date() - anchor_local.date()).days
        steps = max(0, elapsed_days // days)
        while steps >= 0:
            due = anchor_local + timedelta(days=steps * days)
            # Round-trip normalisoi paikalliset ajat, jotka osuvat DST-aukkoon.
            due = due.astimezone(timezone.utc).astimezone(zone)
            if due.astimezone(timezone.utc) <= current_utc:
                return format_time(due)
            steps -= 1
        return None
    if unit == "month":
        month_delta = (current_local.year - anchor_local.year) * 12 + current_local.month - anchor_local.month
        steps = max(0, month_delta // amount)
        while steps >= 0:
            month_index = anchor_local.year * 12 + anchor_local.month - 1 + steps * amount
            year, month_zero = divmod(month_index, 12)
            month = month_zero + 1
            day = min(anchor_local.day, calendar.monthrange(year, month)[1])
            due = datetime(year, month, day, anchor_local.hour, anchor_local.minute,
                           anchor_local.second, tzinfo=zone, fold=anchor_local.fold)
            due = due.astimezone(timezone.utc).astimezone(zone)
            if due.astimezone(timezone.utc) <= current_utc:
                return format_time(due)
            steps -= 1
        return None
    raise ValueError("Tuntematon suoritusvälin yksikkö.")


def retry_from_task_policy(
    task_request: dict[str, Any],
    *,
    phase: str,
    now: str,
    deadline_at: str,
    attempt_number: int,
    attempt_id: str,
    error_class: str,
    idempotent: bool,
) -> dict[str, Any]:
    """Sovella tehtäväpyynnön muuttumatonta vaihekohtaista retry-snapshotia."""
    resolved = task_request.get("resolved_config", {})
    execution = resolved.get("execution_policy", {}) if isinstance(resolved, dict) else {}
    policy = execution.get(phase) if isinstance(execution, dict) else None
    if not isinstance(policy, dict) or not isinstance(policy.get("retry"), dict):
        raise ValueError(f"Tehtäväpyynnöstä puuttuu {phase}-vaiheen retry-politiikka.")
    retry = policy["retry"]
    return retry_decision(
        now=now,
        deadline_at=deadline_at,
        attempt_number=attempt_number,
        max_attempts=retry["max_attempts"],
        initial_delay_seconds=retry["initial_delay_seconds"],
        multiplier=retry["multiplier"],
        max_delay_seconds=retry["max_delay_seconds"],
        jitter_percent=retry["jitter_percent"],
        error_class=error_class,
        idempotent=idempotent,
        run_id=task_request["run_id"],
        attempt_id=attempt_id,
    )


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



def schedule_retry(
    run_record: dict[str, Any],
    task_request: dict[str, Any],
    *,
    phase: str,
    now: str,
    attempt_number: int,
    attempt_id: str,
    next_attempt_id: str,
    error_class: str,
    idempotent: bool,
    sequence: int,
    event_id: str | None = None,
) -> dict[str, Any]:
    """Tallenna retry-päätös samaan run-tietueeseen ja tapahtumajälkeen.

    Tämä rajapinta ei käynnistä vastaanottajaa itse. Se tallentaa seuraavan
    yrityksen ajoituksen ja palauttaa tapahtuman, jonka kutsuva vastaanotto-
    tai käsittelytyönkulku liittää samaan atomiseen run-päivitykseen.
    """
    if run_record.get("run_id") != task_request.get("run_id"):
        raise ValueError("Retry-päätöksen run_id ei vastaa tehtäväpyyntöä.")
    decision = retry_from_task_policy(
        task_request,
        phase=phase,
        now=now,
        deadline_at=run_record["deadline_at"],
        attempt_number=attempt_number,
        attempt_id=attempt_id,
        error_class=error_class,
        idempotent=idempotent,
    )
    if not decision["retry"]:
        return {"decision": decision, "run": dict(run_record), "event": None}

    retry_policy = task_request["resolved_config"]["execution_policy"][phase]["retry"]
    next_number = attempt_number + 1
    updated = dict(run_record)
    updated["retry_state"] = {
        "phase": phase,
        "status": "scheduled",
        "attempt_number": next_number,
        "max_attempts": retry_policy["max_attempts"],
        "attempt_id": next_attempt_id,
        "next_attempt_at": decision["next_attempt_at"],
        "error_class": "transient",
        "idempotent": True,
        "reason": decision["reason"],
    }
    occurred_at = format_time(parse_time(now))
    event = {
        "event_id": event_id or str(uuid.uuid4()),
        "run_id": run_record["run_id"],
        "sequence": sequence,
        "event_type": "retry_scheduled",
        "occurred_at": occurred_at,
        "actor": {"type": "system"},
        "references": {"attempt_id": next_attempt_id},
        "details": {
            "summary": "Tekninen uudelleenyritys ajastettiin hyväksytyn retry-politiikan perusteella.",
            "phase": phase,
            "attempt_number": next_number,
            "next_attempt_at": decision["next_attempt_at"],
            "error_class": "transient",
        },
    }
    return {"decision": decision, "run": updated, "event": event}


def start_scheduled_retry(
    run_record: dict[str, Any],
    *,
    now: str,
    sequence: int,
    event_id: str | None = None,
) -> dict[str, Any]:
    """Merkitse erääntynyt retry käynnistettäväksi ja palauta retry_started-tapahtuma."""
    state = run_record.get("retry_state")
    if not isinstance(state, dict) or state.get("status") != "scheduled":
        raise ValueError("Ajolle ei ole odottavaa retry-yritystä.")
    if parse_time(now) < parse_time(state["next_attempt_at"]):
        return {"status": "not_due", "run": dict(run_record), "event": None}
    if parse_time(now) >= parse_time(run_record["deadline_at"]):
        updated = dict(run_record)
        updated["retry_state"] = {**state, "status": "timed_out"}
        updated["task_lifecycle"] = "expired"
        updated["receiver_status"] = "timed_out"
        updated["outcome"] = "timed_out"
        event = {
            "event_id": event_id or str(uuid.uuid4()),
            "run_id": run_record["run_id"],
            "sequence": sequence,
            "event_type": "task_expired",
            "occurred_at": format_time(parse_time(now)),
            "actor": {"type": "system"},
            "references": {"attempt_id": state["attempt_id"]},
            "details": {
                "summary": "Retry-yritys ei ehtinyt alkaa ennen tehtävän määräaikaa.",
                "phase": state["phase"],
                "attempt_number": state["attempt_number"],
            },
        }
        return {"status": "timed_out", "run": updated, "event": event}

    updated = dict(run_record)
    updated["retry_state"] = {**state, "status": "running"}
    occurred_at = format_time(parse_time(now))
    event = {
        "event_id": event_id or str(uuid.uuid4()),
        "run_id": run_record["run_id"],
        "sequence": sequence,
        "event_type": "retry_started",
        "occurred_at": occurred_at,
        "actor": {"type": "system"},
        "references": {"attempt_id": state["attempt_id"]},
        "details": {
            "summary": "Ajastettu tekninen uudelleenyritys käynnistettiin.",
            "phase": state["phase"],
            "attempt_number": state["attempt_number"],
            "next_attempt_at": state["next_attempt_at"],
            "error_class": state["error_class"],
        },
    }
    return {"status": "started", "run": updated, "event": event}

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
