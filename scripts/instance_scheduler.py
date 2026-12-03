"""Muodosta instanssin seuraava tehtäväpyyntö deterministisesti.

Skripti lukee vain yhden instanssirevision aineistoa. Se ei kutsu ulkoisia
palveluja eikä tee Git-kirjoituksia: GitHub Actions tekee lopuksi yhden
CAS-suojatun commitin. Virheellinen tai puutteellinen lähdeaineisto pysäyttää
valinnan, jotta pyyntöjä tai tapahtumia ei kuluteta vahingossa kahdesti.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

try:
    from .validate_instance_configs import validate_instance_configs
    from .task_queue import (
        deadline_state,
        latest_cron_occurrence,
        latest_interval_due,
        maintenance_trigger_is_eligible,
        production_trigger_is_eligible,
        parse_time,
        select_candidate,
    )
except ImportError:  # Suora suoritus GitHub Actionsissa.
    from validate_instance_configs import validate_instance_configs
    from task_queue import (
        deadline_state,
        latest_cron_occurrence,
        latest_interval_due,
        maintenance_trigger_is_eligible,
        parse_time,
        select_candidate,
    )


SHA = re.compile(r"^[0-9a-f]{40}$")


def read_json(path: Path) -> dict[str, Any]:
    """Lue JSON-objekti ja pysäytä käsittely, jos kanoninen tieto on virheellinen."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"{path}: JSON-tiedoston lukeminen epäonnistui: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"{path}: juuren on oltava JSON-objekti.")
    return value


def write_json(path: Path, value: dict[str, Any]) -> None:
    """Kirjoita JSON luettavaan muotoon ja varmista hakemiston olemassaolo."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Yhdistä sisäkkäiset asetukset hyväksytyssä järjestyksessä."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def local_stamp(value: datetime, zone: ZoneInfo) -> str:
    """Muodosta tallennettava paikallinen ISO-aikaleima UTC-offsetin kanssa."""
    return value.astimezone(zone).isoformat(timespec="seconds")


def load_history(root: Path, archive_root: Path | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Lue V1-ajohistoria main-haarasta ja V2-ajohistoria arkistohaarasta."""
    runs: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    roots = [root]
    if archive_root is not None and archive_root.resolve() != root.resolve():
        roots.append(archive_root)
    seen_runs: set[str] = set()
    seen_events: set[str] = set()
    for history_root in roots:
        run_root = history_root / "runs"
        if not run_root.exists():
            continue
        for run_path in sorted(run_root.glob("*/run.json")):
            run = read_json(run_path)
            if run.get("run_id") != run_path.parent.name:
                raise ValueError(f"{run_path}: run_id ei vastaa hakemiston nimeä.")
            if run["run_id"] not in seen_runs:
                runs.append(run)
                seen_runs.add(run["run_id"])
            event_path = run_path.parent / "events.jsonl"
            if event_path.exists():
                for line_number, line in enumerate(event_path.read_text(encoding="utf-8").splitlines(), 1):
                    if not line.strip():
                        continue
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError as error:
                        raise ValueError(f"{event_path}:{line_number}: virheellinen tapahtumarivi: {error}") from error
                    if not isinstance(event, dict) or not event.get("event_id") or not event.get("event_type"):
                        raise ValueError(f"{event_path}:{line_number}: tapahtumalta puuttuu tunniste tai tyyppi.")
                    if event["event_id"] not in seen_events:
                        events.append(event)
                        seen_events.add(event["event_id"])
    return runs, events


def candidate_validation_errors(root: Path) -> dict[str, list[str]]:
    """Erota yksittäiset aihe-, ylläpitotehtävä- ja pyyntövirheet yleisistä estävistä virheistä."""
    errors = validate_instance_configs(root)
    candidate_paths = [
        path for folder in (
            "config/topics", "config/maintenance-tasks", "config/production-tasks", "data/maintenance-requests", "data/production-requests"
        )
        for path in sorted((root / folder).glob("*.json"))
    ]
    invalid: dict[str, list[str]] = {}
    for path in candidate_paths:
        relative = path.relative_to(root).as_posix()
        matching = [error for error in errors if error.startswith(relative)]
        if matching:
            invalid[relative] = matching
    blocking = [
        error for error in errors
        if not any(error.startswith(path) for path in invalid)
    ]
    if blocking:
        raise ValueError("Instanssin yleinen validointi epäonnistui: " + " | ".join(blocking))
    return invalid


def invalid_candidate_records(invalid: dict[str, list[str]]) -> list[dict[str, str]]:
    """Muodosta pysyvästi kirjattavat syyt yksittäisten ehdokastiedostojen ohituksille."""
    return [
        {
            "candidate_id": Path(path).stem,
            "source_path": path,
            "reason": "invalid_configuration",
            "message": "; ".join(messages)[:1000],
        }
        for path, messages in sorted(invalid.items())
    ]


def load_manual_requests(root: Path, invalid_paths: set[str] | None = None) -> list[dict[str, Any]]:
    """Lue eksplisiittiset, pysyvät manuaalipyynnöt poistamatta niitä."""
    requests: list[dict[str, Any]] = []
    directory = root / "data/maintenance-requests"
    if not directory.exists():
        return requests
    invalid_paths = invalid_paths or set()
    for path in sorted(directory.glob("*.json")):
        if path.relative_to(root).as_posix() in invalid_paths:
            continue
        request = read_json(path)
        required = {"schema_version", "request_id", "maintenance_task_id", "requester_id", "requested_at", "reason"}
        if set(request) != required or request.get("schema_version") != "1.0.0":
            raise ValueError(f"{path}: manuaalipyyntö ei vastaa maintenance-request-sopimusta.")
        if path.stem != request["request_id"] or not isinstance(request["request_id"], str):
            raise ValueError(f"{path}: tiedostonimi ei vastaa request_id-tunnistetta.")
        if not isinstance(request["reason"], str) or not request["reason"].strip():
            raise ValueError(f"{path}: pyynnön perustelu puuttuu.")
        parse_time(request["requested_at"])
        requests.append(request)
    return requests



def load_manual_production_requests(root: Path, invalid_paths: set[str] | None = None) -> list[dict[str, Any]]:
    """Lue ihmiskäyttäjän muuttumattomat V2-production-jonopyynnöt."""
    requests: list[dict[str, Any]] = []
    directory = root / "data/production-requests"
    invalid_paths = invalid_paths or set()
    if not directory.exists():
        return requests
    required = {"schema_version", "request_id", "production_task_id", "requester_id", "requested_at", "reason"}
    for path in sorted(directory.glob("*.json")):
        if path.relative_to(root).as_posix() in invalid_paths:
            continue
        request = read_json(path)
        if set(request) != required or request.get("schema_version") != "1.0.0":
            raise ValueError(f"{path}: manuaalipyyntö ei vastaa production-request-sopimusta.")
        if path.stem != request["request_id"]:
            raise ValueError(f"{path}: tiedostonimi ei vastaa request_id-tunnistetta.")
        if not isinstance(request.get("reason"), str) or not request["reason"].strip():
            raise ValueError(f"{path}: pyynnön perustelu puuttuu.")
        parse_time(request["requested_at"])
        requests.append(request)
    return requests


def load_configurations(root: Path, invalid_paths: set[str] | None = None) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict], dict[str, dict], dict[str, dict]]:
    """Lue tehtävätyypit, profiilit, aiheet sekä production- ja ylläpitotehtävät."""
    invalid_paths = invalid_paths or set()
    def collect(folder: str, key: str) -> dict[str, dict]:
        result: dict[str, dict] = {}
        directory = root / folder
        if directory.exists():
            for path in sorted(directory.glob("*.json")):
                if path.relative_to(root).as_posix() in invalid_paths:
                    continue
                value = read_json(path)
                identifier = value.get(key)
                if not isinstance(identifier, str) or identifier in result:
                    raise ValueError(f"{path}: puuttuva tai duplikaatti {key}.")
                value["_path"] = path.relative_to(root).as_posix()
                result[identifier] = value
        return result

    return (
        collect("config/task-types", "id"),
        collect("config/profiles", "id"),
        collect("config/topics", "topic_id"),
        collect("config/maintenance-tasks", "maintenance_task_id"),
        collect("config/production-tasks", "production_task_id"),
    )


def tracking_candidates(
    root: Path,
    topics: dict[str, dict],
    task_types: dict[str, dict],
    runs: list[dict[str, Any]],
    *,
    now: str,
    timezone_name: str,
) -> list[dict[str, Any]]:
    """Muodosta enintään yksi viimeisin erääntynyt ehdokas kutakin aihetta kohti."""
    candidates: list[dict[str, Any]] = []
    for topic_id, topic in topics.items():
        if topic.get("enabled") is not True:
            continue
        task_type_id = topic.get("task_type")
        if task_type_id not in task_types:
            raise ValueError(f"{topic_id}: tehtävätyyppiä {task_type_id} ei löydy.")
        due_at = latest_interval_due(
            topic["initial_due_at"], topic["interval"], now=now, timezone_name=timezone_name
        )
        if due_at is None:
            continue
        already_issued = any(
            run.get("task_class") == "tracking"
            and isinstance(run.get("task"), dict)
            and run["task"].get("tracking_id") == topic.get("tracking_id")
            and run.get("scheduled_due_at") == due_at
            for run in runs
        )
        if already_issued:
            continue
        candidates.append({
            "candidate_id": topic["tracking_id"],
            "task_class": "tracking",
            "due_at": due_at,
            "eligible": True,
            "payload": {"topic_id": topic_id, "task_type": task_type_id, "scheduled_due_at": due_at},
        })
    return candidates


def maintenance_candidates(
    root: Path,
    maintenance_tasks: dict[str, dict],
    production_tasks: dict[str, dict],
    runs: list[dict[str, Any]],
    events: list[dict[str, Any]],
    requests: list[dict[str, Any]],
    consumed_requests: set[str],
    consumed_events: set[str],
    scheduled_slots: dict[str, str],
    *,
    now: str,
    timezone_name: str,
) -> list[dict[str, Any]]:
    """Muodosta ajastetut, tapahtuma- ja manuaalitriggerit yhteiseen jonoon."""
    candidates: list[dict[str, Any]] = []
    for maintenance_id, definition in maintenance_tasks.items():
        if definition.get("enabled") is not True:
            continue
        trigger = dict(definition.get("trigger", {}))
        trigger["maintenance_task_id"] = maintenance_id
        mode = trigger.get("mode")
        if mode == "scheduled":
            last_slot = scheduled_slots.get(maintenance_id)
            not_before = None
            if last_slot:
                not_before = local_stamp(parse_time(last_slot) + timedelta(minutes=1), ZoneInfo(timezone_name))
            scheduled_at = latest_cron_occurrence(
                trigger.get("schedule", ""),
                now=now,
                timezone_name=timezone_name,
                not_before=not_before,
            )
            if scheduled_at and maintenance_trigger_is_eligible(trigger, scheduled_due=True)[0]:
                candidates.append({
                    "candidate_id": f"{maintenance_id}:scheduled:{scheduled_at}",
                    "task_class": "maintenance",
                    "due_at": scheduled_at,
                    "eligible": True,
                    "payload": {"maintenance_task_id": maintenance_id, "trigger": {
                        "mode": "scheduled", "schedule": trigger["schedule"],
                        "scheduled_at": scheduled_at,
                    }},
                })
        elif mode == "event":
            matching = [
                event for event in events
                if event.get("event_type") == trigger.get("event_type")
                and event.get("event_id") not in consumed_events
                and isinstance(event.get("occurred_at"), str)
                and parse_time(event["occurred_at"]) <= parse_time(now)
            ]
            matching.sort(key=lambda event: (parse_time(event["occurred_at"]), event["event_id"]))
            if matching:
                event = matching[0]
                eligible, _ = maintenance_trigger_is_eligible(trigger, event=event, consumed_event_ids=consumed_events)
                if eligible:
                    candidates.append({
                        "candidate_id": f"{maintenance_id}:event:{event['event_id']}",
                        "task_class": "maintenance",
                        "due_at": event["occurred_at"],
                        "eligible": True,
                        "payload": {"maintenance_task_id": maintenance_id, "trigger": {
                            "mode": "event", "event_type": trigger["event_type"],
                            "event_id": event["event_id"], "source_run_id": event["run_id"],
                        }},
                    })
        elif mode == "manual":
            matching = [
                request for request in requests
                if request.get("maintenance_task_id") == maintenance_id
                and request.get("request_id") not in consumed_requests
                and parse_time(request["requested_at"]) <= parse_time(now)
            ]
            matching.sort(key=lambda request: (parse_time(request["requested_at"]), request["request_id"]))
            if matching:
                request = matching[0]
                eligible, _ = maintenance_trigger_is_eligible(trigger, manual_request=request)
                if eligible:
                    candidates.append({
                        "candidate_id": f"{maintenance_id}:manual:{request['request_id']}",
                        "task_class": "maintenance",
                        "due_at": request["requested_at"],
                        "eligible": True,
                        "payload": {"maintenance_task_id": maintenance_id, "request": request, "trigger": {
                            "mode": "manual", "requester_id": request["requester_id"],
                            "request_id": request["request_id"],
                        }},
                    })
    return candidates



def production_candidates(
    production_tasks: dict[str, dict],
    requests: list[dict[str, Any]],
    events: list[dict[str, Any]],
    consumed_requests: set[str],
    consumed_events: set[str],
    scheduled_slots: dict[str, str],
    *,
    now: str,
    timezone_name: str,
) -> list[dict[str, Any]]:
    """Muodosta production-tehtävien manual-, scheduled- ja event-ehdokkaat."""
    candidates: list[dict[str, Any]] = []
    current = parse_time(now)
    for production_id, definition in production_tasks.items():
        if definition.get("enabled") is not True:
            continue
        execution = dict(definition.get("execution", {}))
        mode = execution.get("mode")
        if mode == "manual":
            matching = [
                request for request in requests
                if request.get("production_task_id") == production_id
                and request.get("request_id") not in consumed_requests
                and parse_time(request["requested_at"]) <= current
            ]
            matching.sort(key=lambda item: (parse_time(item["requested_at"]), item["request_id"]))
            if matching:
                request = matching[0]
                eligible, _ = production_trigger_is_eligible(execution, manual_request=request)
                if eligible:
                    candidates.append({
                        "candidate_id": f"{production_id}:manual:{request['request_id']}",
                        "task_class": "production",
                        "due_at": request["requested_at"],
                        "eligible": True,
                        "payload": {"production_task_id": production_id, "trigger": {
                            "mode": "manual", "request_id": request["request_id"],
                            "requester_id": request["requester_id"],
                        }},
                    })
        elif mode == "scheduled":
            last_slot = scheduled_slots.get(production_id)
            not_before = None
            if last_slot:
                not_before = local_stamp(parse_time(last_slot) + timedelta(minutes=1), ZoneInfo(timezone_name))
            scheduled_at = latest_cron_occurrence(
                execution.get("schedule", ""), now=now, timezone_name=timezone_name,
                not_before=not_before,
            )
            if scheduled_at and production_trigger_is_eligible(execution, scheduled_due=True)[0]:
                candidates.append({
                    "candidate_id": f"{production_id}:scheduled:{scheduled_at}",
                    "task_class": "production",
                    "due_at": scheduled_at,
                    "eligible": True,
                    "payload": {"production_task_id": production_id, "trigger": {
                        "mode": "scheduled", "schedule": execution["schedule"],
                        "scheduled_at": scheduled_at,
                    }},
                })
        elif mode == "event":
            matching = [
                event for event in events
                if event.get("event_type") == execution.get("event_type")
                and event.get("event_id") not in consumed_events
                and isinstance(event.get("occurred_at"), str)
                and parse_time(event["occurred_at"]) <= current
            ]
            matching.sort(key=lambda item: (parse_time(item["occurred_at"]), item["event_id"]))
            if matching:
                event = matching[0]
                if production_trigger_is_eligible(execution, event=event, consumed_event_ids=consumed_events)[0]:
                    candidates.append({
                        "candidate_id": f"{production_id}:event:{event['event_id']}",
                        "task_class": "production",
                        "due_at": event["occurred_at"],
                        "eligible": True,
                        "payload": {"production_task_id": production_id, "trigger": {
                            "mode": "event", "event_type": execution["event_type"],
                            "event_id": event["event_id"], "source_run_id": event["run_id"],
                        }},
                    })
    return candidates


def consecutive_class_state(runs: list[dict[str, Any]]) -> tuple[str | None, int]:
    """Johda viimeisimmän valinnan tehtäväluokka ja peräkkäisten valintojen määrä."""
    ordered = sorted(
        (run for run in runs if isinstance(run.get("issued_at"), str)),
        key=lambda run: (parse_time(run["issued_at"]), run.get("run_id", "")),
    )
    if not ordered:
        return None, 0
    last_class = ordered[-1].get("task_class")
    count = 0
    for run in reversed(ordered):
        if run.get("task_class") != last_class:
            break
        count += 1
    return last_class, count


def make_run_id(now: datetime, task_class: str, identifier: str, existing: set[str], zone: ZoneInfo) -> str:
    """Muodosta hyväksytty run_id ja vältä saman sekunnin tunnistetörmäys."""
    local = now.astimezone(zone).replace(microsecond=0)
    while True:
        offset_minutes = int(local.utcoffset().total_seconds() // 60)
        sign = "p" if offset_minutes >= 0 else "m"
        absolute = abs(offset_minutes)
        offset = f"{sign}{absolute // 60:02d}{absolute % 60:02d}"
        prefix = local.strftime("%Y%m%d-%H%M%S") + f"-{offset}"
        suffix = f"{identifier}" if task_class == "tracking" else f"{task_class}-{identifier}"
        run_id = f"{prefix}-{suffix}"
        if run_id not in existing:
            return run_id
        local += timedelta(seconds=1)


def build_task(
    root: Path,
    selected: dict[str, Any],
    task_types: dict[str, dict],
    profiles: dict[str, dict],
    topics: dict[str, dict],
    maintenance_tasks: dict[str, dict],
    runs: list[dict[str, Any]],
    *,
    now: datetime,
    software_revision: str,
    instance_revision: str,
    timezone_name: str,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    """Luo tehtäväpyyntö, kanonisen ajotietueen ja sen aloitustapahtumat."""
    zone = ZoneInfo(timezone_name)
    issued_at = local_stamp(now, zone)
    task_class = selected["task_class"]
    if task_class == "tracking":
        payload = selected["payload"]
        topic_id, task_type_id = payload["topic_id"], payload["task_type"]
        topic, task_type = topics[topic_id], task_types[task_type_id]
        tracking_id = topic["tracking_id"]
        profiles_in_order = [profiles[profile_id] for profile_id in topic.get("profiles", [])]
        merged: dict[str, Any] = copy.deepcopy(task_type.get("defaults", {}))
        for profile in profiles_in_order:
            merged = merge(merged, profile.get("settings", {}))
        merged = merge(merged, topic.get("settings", {}))
        resolved = merge(merged, {"timezone": timezone_name, "execution_policy": task_type["execution_policy"]})
        run_id = make_run_id(now, "tracking", f"{topic_id}-{task_type_id}", {run["run_id"] for run in runs}, zone)
        deadline = now.astimezone(timezone.utc) + timedelta(seconds=task_type["execution_policy"]["task"]["deadline_seconds"])
        deadline_at = local_stamp(deadline, zone)
        previous = [
            run for run in runs if run.get("task_class") == "tracking"
            and run.get("outcome") in {"success", "partial", "no_report", "completed"}
            and isinstance(run.get("task"), dict) and run["task"].get("tracking_id") == tracking_id
        ]
        previous.sort(key=lambda run: parse_time(run["issued_at"]))
        period_from = previous[-1]["issued_at"] if previous else topic["initial_due_at"]
        request = {
            "schema_version": "1.0.0", "task_class": "tracking", "run_id": run_id,
            "software_revision": software_revision, "instance_revision": instance_revision,
            "issued_at": issued_at, "deadline_at": deadline_at,
            "inputs": [
                {"id": "topic-config", "kind": "topic_config", "repository": "instance",
                 "path": topic["_path"], "revision": instance_revision},
                {"id": "source-registry", "kind": "source_registry", "repository": "instance",
                 "path": "data/sources/registry.json", "revision": instance_revision},
            ],
            "instructions": [],
            "resolved_config": resolved,
            "tracking_id": tracking_id, "topic_id": topic_id, "task_type": task_type_id,
            "period": {"from": period_from, "to": None},
            "history": {"repository": "instance", "path": f"feeds/{topic_id}/{task_type_id}.xml", "revision": instance_revision},
            "profiles": [],
            "scheduled_due_at": payload["scheduled_due_at"],
        }
        request["instructions"].append({
            "id": f"{task_type_id}-instructions", "repository": "instance",
            "path": task_type["instruction"], "revision": instance_revision,
        })
        for profile in profiles_in_order:
            profile_id = profile["id"]
            request["profiles"].append({
                "id": profile_id, "repository": "instance",
                "path": profile["_path"], "revision": instance_revision,
            })
            request["instructions"].append({
                "id": f"{profile_id}-instructions", "repository": "instance",
                "path": profile["instruction"], "revision": instance_revision,
            })
        request["instructions"].append({
            "id": f"{topic_id}-instructions", "repository": "instance",
            "path": topic["instruction"], "revision": instance_revision,
        })
        run_task = {"tracking_id": tracking_id, "topic_id": topic_id, "task_type": task_type_id}
        run = {
            "schema_version": "1.0.0", "run_id": run_id, "task_class": "tracking",
            "task": run_task, "software_revision": software_revision,
            "instance_revision": instance_revision, "issued_at": issued_at,
            "scheduled_due_at": payload["scheduled_due_at"],
            "deadline_at": deadline_at, "task_lifecycle": "pending", "receiver_status": "pending",
            "validation": {"status": "not_run", "checks": []},
            "publication": {"status": "not_required"},
            "created_at": issued_at, "updated_at": issued_at,
        }
    elif task_class == "production":
        payload = selected["payload"]
        production_id = payload["production_task_id"]
        definition = production_tasks[production_id]
        task_type_id = definition["task_type"]
        task_type = task_types[task_type_id]
        topic_id = definition.get("topic_id")
        topic = topics.get(topic_id) if topic_id else None
        if topic_id and (topic is None or topic.get("task_type") != task_type_id):
            raise ValueError(f"{production_id}: topic_id puuttuu tai sen task_type ei vastaa production-määritystä.")
        profile_ids = definition.get("profiles", [])
        profiles_in_order = [profiles[profile_id] for profile_id in profile_ids]
        execution_policy = definition["execution_policy"]
        period_requirement = task_type.get("processing", {}).get("period_requirement")
        if period_requirement == "required":
            raise ValueError(f"{production_id}: tehtävätyyppi edellyttää period-arvoa, jota production-määritys ei vielä tue.")
        merged = copy.deepcopy(task_type.get("defaults", {}))
        for profile in profiles_in_order:
            merged = merge(merged, profile.get("settings", {}))
        merged = merge(merged, definition.get("settings", {}))
        resolved = merge(merged, {
            "timezone": timezone_name,
            "execution_policy": execution_policy,
            "publication_targets": copy.deepcopy(definition.get("publication_targets", [])),
        })
        run_id = make_run_id(now, "production", production_id, {item["run_id"] for item in runs}, zone)
        deadline = now.astimezone(timezone.utc) + timedelta(seconds=execution_policy["task"]["deadline_seconds"])
        deadline_at = local_stamp(deadline, zone)
        trigger = dict(payload["trigger"])
        trigger["observed_at"] = issued_at
        input_refs = []
        for item in definition.get("inputs", []):
            reference = copy.deepcopy(item)
            reference["revision"] = software_revision if item["repository"] == "software" else instance_revision
            input_refs.append(reference)
        instructions = [{
            "id": f"{task_type_id}-instructions", "repository": "instance",
            "path": task_type["instruction"], "revision": instance_revision,
        }]
        profile_refs = []
        for profile in profiles_in_order:
            profile_id = profile["id"]
            profile_refs.append({
                "id": profile_id, "repository": "instance",
                "path": profile["_path"], "revision": instance_revision,
            })
            instructions.append({
                "id": f"{profile_id}-instructions", "repository": "instance",
                "path": profile["instruction"], "revision": instance_revision,
            })
        if topic is not None:
            instructions.append({
                "id": f"{topic_id}-instructions", "repository": "instance",
                "path": topic["instruction"], "revision": instance_revision,
            })
        instructions.append({
            "id": f"production-{production_id}-instructions", "repository": "instance",
            "path": definition["instruction"], "revision": instance_revision,
        })
        request = {
            "schema_version": "2.0.0", "task_class": "production", "run_id": run_id,
            "software_revision": software_revision, "instance_revision": instance_revision,
            "issued_at": issued_at, "deadline_at": deadline_at,
            "inputs": input_refs, "instructions": instructions,
            "resolved_config": resolved, "trigger": trigger,
            "production_task_id": production_id, "task_type": task_type_id,
            "profiles": profile_refs,
        }
        if topic_id:
            request["topic_id"] = topic_id
        run_task_ref = {"production_task_id": production_id, "task_type": task_type_id}
        if topic_id:
            run_task_ref["topic_id"] = topic_id
        run = {
            "schema_version": "2.0.0", "task_class": "production", "run_id": run_id,
            "task_request": {
                "schema_version": "2.0.0", "repository": "instance",
                "path": f"tasks/{run_id}/task.json", "revision": "0" * 40,
            },
            "software_revision": software_revision, "instance_revision": instance_revision,
            "issued_at": issued_at, "deadline_at": deadline_at, "trigger": trigger,
            "task_lifecycle": "pending", "receiver_status": "pending",
            "deliveries": [], "validation": {"status": "not_run", "checks": [], "errors": []},
            "artifacts": [], "approval": [], "changes": [], "publications": [],
            "task_ref": run_task_ref, "producer_status": "not_started",
            "created_at": issued_at, "updated_at": issued_at,
        }
    else:
        payload = selected["payload"]
        maintenance_id = payload["maintenance_task_id"]
        definition = maintenance_tasks[maintenance_id]
        execution_policy = definition["execution_policy"]
        resolved = merge(definition.get("settings", {}), {
            "timezone": timezone_name, "execution_policy": execution_policy,
        })
        run_id = make_run_id(now, "maintenance", maintenance_id, {run["run_id"] for run in runs}, zone)
        deadline = now.astimezone(timezone.utc) + timedelta(seconds=execution_policy["task"]["deadline_seconds"])
        deadline_at = local_stamp(deadline, zone)
        trigger = dict(payload["trigger"])
        trigger["observed_at"] = issued_at
        request = {
            "schema_version": "1.0.0", "task_class": "maintenance", "run_id": run_id,
            "software_revision": software_revision, "instance_revision": instance_revision,
            "issued_at": issued_at, "deadline_at": deadline_at,
            "inputs": [],
            "instructions": [{
                "id": f"{maintenance_id}-instructions", "repository": "instance",
                "path": definition["instruction"], "revision": instance_revision,
            }],
            "resolved_config": resolved,
            "maintenance_task_id": maintenance_id, "maintenance_type_id": definition["maintenance_type_id"],
            "scope": definition["scope"], "trigger": trigger,
        }
        run_task = {
            "maintenance_task_id": maintenance_id,
            "maintenance_type_id": definition["maintenance_type_id"],
            "scope": definition["scope"],
        }
        consumption = {"mode": trigger["mode"], "observed_at": issued_at}
        if trigger["mode"] == "manual":
            consumption["request_id"] = trigger["request_id"]
        elif trigger["mode"] == "event":
            consumption["event_id"] = trigger["event_id"]
            consumption["event_type"] = trigger["event_type"]
            consumption["source_run_id"] = trigger["source_run_id"]
        else:
            consumption["scheduled_at"] = trigger["scheduled_at"]
            consumption["schedule"] = trigger["schedule"]
        run = {
            "schema_version": "1.0.0", "run_id": run_id, "task_class": "maintenance",
            "task": run_task, "software_revision": software_revision,
            "instance_revision": instance_revision, "issued_at": issued_at,
            "deadline_at": deadline_at, "trigger_consumption": consumption,
            "task_lifecycle": "pending", "receiver_status": "pending",
            "validation": {"status": "not_run", "checks": []},
            "publication": {"status": "not_required"},
            "created_at": issued_at, "updated_at": issued_at,
        }

    events = []
    for sequence, event_type, summary in (
        (1, "task_created", "Tehtäväpyyntö muodostettiin yhteisestä jonosta."),
        (2, "task_issued", "Tehtäväpyyntö asetettiin raportintuottajan noudettavaksi."),
    ):
        events.append({
            "event_id": str(uuid.uuid4()), "run_id": run_id, "sequence": sequence,
            "event_type": event_type, "occurred_at": issued_at,
            "actor": {"type": "system"}, "references": {}, "details": {"summary": summary},
        })
    return request, run, events



def append_queue_check(
    root: Path,
    *,
    observed_at: str,
    trigger_type: str,
    status: str,
    result: str,
    software_revision: str,
    instance_revision: str,
    check_interval_minutes: int,
    rejected_candidates: list[dict[str, str]] | None = None,
    task_class: str | None = None,
    run_id: str | None = None,
    released_run_id: str | None = None,
    workflow_run_id: str | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    """Lisää erillisen tarkistustietueen raportointiajoista riippumattomaan historiaan."""
    history_path = root / "data/queue-checks.jsonl"
    previous_success: str | None = None
    if history_path.exists():
        for number, line in enumerate(history_path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                raise ValueError(f"{history_path}:{number}: tyhjä rivi ei ole sallittu.")
            try:
                entry = json.loads(line)
            except json.JSONDecodeError as parse_error:
                raise ValueError(f"{history_path}:{number}: virheellinen JSON.") from parse_error
            if entry.get("status") == "success":
                value = entry.get("observed_at")
                if isinstance(value, str) and (
                    previous_success is None or parse_time(value) > parse_time(previous_success)
                ):
                    previous_success = value
    gap_detected = bool(
        previous_success
        and (parse_time(observed_at) - parse_time(previous_success)).total_seconds()
        > check_interval_minutes * 60
    )
    record: dict[str, Any] = {
        "schema_version": "1.0.0",
        "check_id": str(uuid.uuid4()),
        "trigger": trigger_type,
        "observed_at": observed_at,
        "status": status,
        "result": result,
        "software_revision": software_revision,
        "instance_revision": instance_revision,
        "gap_detected": gap_detected,
    }
    if previous_success:
        record["last_successful_check_at"] = previous_success
    if rejected_candidates:
        record["rejected_candidates"] = rejected_candidates
    if task_class:
        record["task_class"] = task_class
    if run_id:
        record["run_id"] = run_id
    if released_run_id:
        record["released_run_id"] = released_run_id
    if workflow_run_id:
        record["workflow_run_id"] = workflow_run_id
    if error:
        record["error"] = error[:4000]
    history_path.parent.mkdir(parents=True, exist_ok=True)
    with history_path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    return record


def process_instance(
    root: Path,
    *,
    now: str,
    software_revision: str,
    instance_revision: str,
    trigger_type: str = "manual",
    workflow_run_id: str | None = None,
    archive_root: Path | None = None,
) -> dict[str, Any]:
    """Valitse yksi tehtävä; V2-production kirjoitetaan arkistohaaran stagingiin."""
    if not SHA.fullmatch(software_revision) or not SHA.fullmatch(instance_revision):
        raise ValueError("Ohjelmisto- ja instanssirevision on oltava 40-merkkisiä commit-SHA-tunnisteita.")
    instance = read_json(root / "config/instance.json")
    timezone_name = instance["timezone"]
    check_interval = instance["queue_policy"]["check_interval_minutes"]
    if trigger_type not in {"scheduled", "manual"}:
        raise ValueError("Tarkistuksen trigger_type on oltava scheduled tai manual.")
    zone = ZoneInfo(timezone_name)
    now_dt = parse_time(now).astimezone(zone)
    now_stamp = local_stamp(now_dt, zone)
    invalid = candidate_validation_errors(root)
    invalid_paths = set(invalid)
    rejected_candidates = invalid_candidate_records(invalid)
    task_types, profiles, topics, maintenance_tasks, production_tasks = load_configurations(root, invalid_paths)
    runs, events = load_history(root, archive_root)
    requests = load_manual_requests(root, invalid_paths)
    production_requests = load_manual_production_requests(root, invalid_paths)
    consumed_requests, consumed_events, scheduled_slots = consumed_trigger_ids(runs)

    active_v2 = [
        run for run in runs
        if run.get("schema_version") == "2.0.0"
        and run.get("task_lifecycle") in {"pending", "running", "waiting_approval"}
    ]
    if active_v2:
        active_v2.sort(key=lambda item: (parse_time(item["issued_at"]), item["run_id"]))
        active_run = active_v2[0]
        append_queue_check(
            root, observed_at=now_stamp, trigger_type=trigger_type, status="success",
            result="active_task_exists", software_revision=software_revision,
            instance_revision=instance_revision, check_interval_minutes=check_interval,
            run_id=active_run["run_id"], workflow_run_id=workflow_run_id,
            rejected_candidates=rejected_candidates,
        )
        return {"status": "active_task_exists", "run_id": active_run["run_id"], "created": False}

    active_path = root / "data/tehtava.json"
    released_run_id = None
    if active_path.exists():
        active = read_json(active_path)
        active_run_id = active.get("run_id")
        run_path = root / "runs" / str(active_run_id) / "run.json"
        if not run_path.exists():
            raise ValueError("Aktiivisella tehtäväpyynnöllä ei ole kanonista ajotietuetta; jono pysäytettiin.")
        active_run = read_json(run_path)
        lifecycle = active_run.get("task_lifecycle")
        if lifecycle in {"pending", "running"}:
            deadline = active_run.get("deadline_at")
            if not isinstance(deadline, str):
                raise ValueError("Aktiiviselta tehtävältä puuttuu määräaika; jono pysäytettiin.")
            if deadline_state(now=now_stamp, deadline_at=deadline) == "timed_out":
                # Määräajan saavuttanut ajo merkitään vanhentuneeksi ennen kuin jono vapautetaan.
                active_run["task_lifecycle"] = "expired"
                active_run["outcome"] = "timed_out"
                active_run["receiver_status"] = "timed_out"
                active_run["completed_at"] = now_stamp
                active_run["updated_at"] = now_stamp
                write_json(run_path, active_run)
                event_path = run_path.parent / "events.jsonl"
                previous_events = [
                    json.loads(line) for line in event_path.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ] if event_path.exists() else []
                next_sequence = max((event.get("sequence", 0) for event in previous_events), default=0) + 1
                expired_event = {
                    "event_id": str(uuid.uuid4()), "run_id": active_run_id,
                    "sequence": next_sequence, "event_type": "task_expired",
                    "occurred_at": now_stamp, "actor": {"type": "system"},
                    "references": {}, "details": {
                        "reason": "task_deadline_reached",
                        "summary": "Tehtävän määräaika saavutettiin; aktiivinen tehtävä vapautettiin jonosta.",
                    },
                }
                with event_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(expired_event, ensure_ascii=False, separators=(",", ":")) + "\n")
                lifecycle = "expired"
            else:
                result = {"status": "active_task_exists", "run_id": active_run_id, "created": False}
                append_queue_check(
                    root, observed_at=now_stamp, trigger_type=trigger_type, status="success",
                    result="active_task_exists", software_revision=software_revision,
                    instance_revision=instance_revision, check_interval_minutes=check_interval,
                    run_id=active_run_id, rejected_candidates=rejected_candidates,
                )
                return result
        if lifecycle not in {"waiting_approval", "completed", "failed", "cancelled", "expired"}:
            raise ValueError(f"Aktiivisen ajon tuntematon elinkaaritila: {lifecycle}")
        active_path.unlink()
        released_run_id = active_run_id

    tracking = tracking_candidates(
        root, topics, task_types, runs, now=now_stamp, timezone_name=timezone_name
    )
    maintenance = maintenance_candidates(
        root, maintenance_tasks, runs, events, requests,
        consumed_requests, consumed_events, scheduled_slots,
        now=now_stamp, timezone_name=timezone_name,
    )
    production = production_candidates(
        production_tasks, production_requests, events,
        consumed_requests, consumed_events, scheduled_slots,
        now=now_stamp, timezone_name=timezone_name,
    )

    policy = instance.get("queue_policy", {}).get("fairness", {})
    maximum = policy.get("max_consecutive_same_class")
    if type(maximum) is not int or maximum < 1:
        raise ValueError("queue_policy.fairness.max_consecutive_same_class puuttuu tai on virheellinen.")
    last_class, consecutive = consecutive_class_state(runs)
    decision = select_candidate(
        tracking + maintenance + production, now=now_stamp, last_task_class=last_class,
        consecutive_count=consecutive, max_consecutive_same_class=maximum,
    )
    selected = decision.get("selected")
    if selected is None:
        result = {
            "status": "empty_queue", "created": False,
            "released_run_id": released_run_id, "rejected": decision.get("rejected", []),
        }
        append_queue_check(
            root, observed_at=now_stamp, trigger_type=trigger_type, status="success",
            result="empty_queue", software_revision=software_revision,
            instance_revision=instance_revision, check_interval_minutes=check_interval,
            released_run_id=released_run_id, workflow_run_id=workflow_run_id,
            rejected_candidates=rejected_candidates,
        )
        return result

    request, run, new_events = build_task(
        root, selected, task_types, profiles, topics, maintenance_tasks, production_tasks, runs,
        now=now_dt, software_revision=software_revision,
        instance_revision=instance_revision, timezone_name=timezone_name,
    )
    if run["task_class"] == "production":
        if archive_root is None:
            raise ValueError("V2-production-tehtävän jonotus edellyttää raportit-arkisto-haaran checkoutia.")
        task_path = archive_root / "tasks" / run["run_id"] / "task.json"
        if task_path.exists():
            existing = read_json(task_path)
            if existing != request:
                raise ValueError(f"{task_path}: saman run_id-tunnisteen tehtäväpyyntö on jo olemassa eri sisällöllä.")
        else:
            write_json(task_path, request)
        staging = {
            "schema_version": "1.0.0",
            "run": run,
            "events": new_events,
            "task_sha256": hashlib.sha256(task_path.read_bytes()).hexdigest(),
        }
        write_json(archive_root / ".queue-staging" / f"{run['run_id']}.json", staging)
    else:
        write_json(active_path, request)
        run_dir = root / "runs" / run["run_id"]
        write_json(run_dir / "run.json", run)
        (run_dir / "events.jsonl").write_text(
            "".join(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n" for event in new_events),
            encoding="utf-8",
        )
    result = {
        "status": "task_created", "created": True, "run_id": run["run_id"],
        "task_class": run["task_class"], "candidate_id": selected["candidate_id"],
        "released_run_id": released_run_id, "rejected": decision.get("rejected", []),
        "rejected_candidates": rejected_candidates,
    }
    append_queue_check(
        root, observed_at=now_stamp, trigger_type=trigger_type, status="success",
        result="task_created", software_revision=software_revision,
        instance_revision=instance_revision, check_interval_minutes=check_interval,
        task_class=run["task_class"], run_id=run["run_id"],
        released_run_id=released_run_id, workflow_run_id=workflow_run_id,
        rejected_candidates=rejected_candidates,
    )
    return result


def main() -> int:
    """Suorita yksi jonotarkistus; varsinainen commit tehdään työnkulussa."""
    parser = argparse.ArgumentParser(description="Muodosta seuraava Aiheseuraimen tehtäväpyyntö.")
    parser.add_argument("--instance-root", type=Path, required=True)
    parser.add_argument("--software-revision", required=True)
    parser.add_argument("--instance-revision", required=True)
    parser.add_argument("--now", help="Offsetillinen ISO 8601 -aikaleima testaukseen.")
    parser.add_argument("--trigger", choices=("scheduled", "manual"), default="manual")
    parser.add_argument("--workflow-run-id")
    parser.add_argument("--archive-root", type=Path, help="raportit-arkisto-haaran checkout V2-production-tehtäville.")
    args = parser.parse_args()
    now = args.now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        result = process_instance(
            args.instance_root, now=now,
            software_revision=args.software_revision,
            instance_revision=args.instance_revision,
            trigger_type=args.trigger,
            workflow_run_id=args.workflow_run_id,
            archive_root=args.archive_root,
        )
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(f"Virhe: jonotarkistus keskeytettiin turvallisesti: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())def consumed_trigger_ids(runs: list[dict[str, Any]]) -> tuple[set[str], set[str], dict[str, str]]:
    """Johda kulutetut manuaali-/tapahtumatunnisteet ja ajastuspaikat historiasta."""
    request_ids: set[str] = set()
    event_ids: set[str] = set()
    scheduled: dict[str, str] = {}
    for run in runs:
        consumed = run.get("trigger_consumption", {})
        trigger = run.get("trigger", {})
        if not isinstance(consumed, dict):
            consumed = {}
        if not isinstance(trigger, dict):
            trigger = {}
        for source in (consumed, trigger):
            if isinstance(source.get("request_id"), str):
                request_ids.add(source["request_id"])
            if isinstance(source.get("event_id"), str):
                event_ids.add(source["event_id"])
        task = run.get("task", {})
        maintenance_id = task.get("maintenance_task_id") if isinstance(task, dict) else None
        task_ref = run.get("task_ref", {})
        production_id = task_ref.get("production_task_id") if isinstance(task_ref, dict) else None
        identifier = production_id or maintenance_id
        if trigger.get("mode") == "scheduled" or consumed.get("mode") == "scheduled":
            value = trigger.get("scheduled_at") or consumed.get("scheduled_at")
            if isinstance(identifier, str) and isinstance(value, str):
                if identifier not in scheduled or parse_time(value) > parse_time(scheduled[identifier]):
                    scheduled[identifier] = value
    return request_ids, event_ids, scheduled


def candidate_validation_errors(root: Path) -> dict[str, list[str]]:
    """Erota yksittäiset aihe-, ylläpitotehtävä- ja pyyntövirheet yleisistä estävistä virheistä."""
    errors = validate_instance_configs(root)
    candidate_paths = [
        path for folder in (
            "config/topics", "config/maintenance-tasks", "data/maintenance-requests"
        )
        for path in sorted((root / folder).glob("*.json"))
    ]
    invalid: dict[str, list[str]] = {}
    for path in candidate_paths:
        relative = path.relative_to(root).as_posix()
        matching = [error for error in errors if error.startswith(relative)]
        if matching:
            invalid[relative] = matching
    blocking = [
        error for error in errors
        if not any(error.startswith(path) for path in invalid)
    ]
    if blocking:
        raise ValueError("Instanssin yleinen validointi epäonnistui: " + " | ".join(blocking))
    return invalid


def invalid_candidate_records(invalid: dict[str, list[str]]) -> list[dict[str, str]]:
    """Muodosta pysyvästi kirjattavat syyt yksittäisten ehdokastiedostojen ohituksille."""
    return [
        {
            "candidate_id": Path(path).stem,
            "source_path": path,
            "reason": "invalid_configuration",
            "message": "; ".join(messages)[:1000],
        }
        for path, messages in sorted(invalid.items())
    ]


def load_manual_requests(root: Path, invalid_paths: set[str] | None = None) -> list[dict[str, Any]]:
    """Lue eksplisiittiset, pysyvät manuaalipyynnöt poistamatta niitä."""
    requests: list[dict[str, Any]] = []
    directory = root / "data/maintenance-requests"
    if not directory.exists():
        return requests
    invalid_paths = invalid_paths or set()
    for path in sorted(directory.glob("*.json")):
        if path.relative_to(root).as_posix() in invalid_paths:
            continue
        request = read_json(path)
        required = {"schema_version", "request_id", "maintenance_task_id", "requester_id", "requested_at", "reason"}
        if set(request) != required or request.get("schema_version") != "1.0.0":
            raise ValueError(f"{path}: manuaalipyyntö ei vastaa maintenance-request-sopimusta.")
        if path.stem != request["request_id"] or not isinstance(request["request_id"], str):
            raise ValueError(f"{path}: tiedostonimi ei vastaa request_id-tunnistetta.")
        if not isinstance(request["reason"], str) or not request["reason"].strip():
            raise ValueError(f"{path}: pyynnön perustelu puuttuu.")
        parse_time(request["requested_at"])
        requests.append(request)
    return requests


def load_configurations(root: Path, invalid_paths: set[str] | None = None) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict], dict[str, dict]]:
    """Lue tehtävätyypit, profiilit, aiheet ja ylläpitotehtävät."""
    invalid_paths = invalid_paths or set()
    def collect(folder: str, key: str) -> dict[str, dict]:
        result: dict[str, dict] = {}
        directory = root / folder
        if directory.exists():
            for path in sorted(directory.glob("*.json")):
                if path.relative_to(root).as_posix() in invalid_paths:
                    continue
                value = read_json(path)
                identifier = value.get(key)
                if not isinstance(identifier, str) or identifier in result:
                    raise ValueError(f"{path}: puuttuva tai duplikaatti {key}.")
                value["_path"] = path.relative_to(root).as_posix()
                result[identifier] = value
        return result

    return (
        collect("config/task-types", "id"),
        collect("config/profiles", "id"),
        collect("config/topics", "topic_id"),
        collect("config/maintenance-tasks", "maintenance_task_id"),
    )


def tracking_candidates(
    root: Path,
    topics: dict[str, dict],
    task_types: dict[str, dict],
    runs: list[dict[str, Any]],
    *,
    now: str,
    timezone_name: str,
) -> list[dict[str, Any]]:
    """Muodosta enintään yksi viimeisin erääntynyt ehdokas kutakin aihetta kohti."""
    candidates: list[dict[str, Any]] = []
    for topic_id, topic in topics.items():
        if topic.get("enabled") is not True:
            continue
        task_type_id = topic.get("task_type")
        if task_type_id not in task_types:
            raise ValueError(f"{topic_id}: tehtävätyyppiä {task_type_id} ei löydy.")
        due_at = latest_interval_due(
            topic["initial_due_at"], topic["interval"], now=now, timezone_name=timezone_name
        )
        if due_at is None:
            continue
        already_issued = any(
            run.get("task_class") == "tracking"
            and isinstance(run.get("task"), dict)
            and run["task"].get("tracking_id") == topic.get("tracking_id")
            and run.get("scheduled_due_at") == due_at
            for run in runs
        )
        if already_issued:
            continue
        candidates.append({
            "candidate_id": topic["tracking_id"],
            "task_class": "tracking",
            "due_at": due_at,
            "eligible": True,
            "payload": {"topic_id": topic_id, "task_type": task_type_id, "scheduled_due_at": due_at},
        })
    return candidates


def maintenance_candidates(
    root: Path,
    maintenance_tasks: dict[str, dict],
    runs: list[dict[str, Any]],
    events: list[dict[str, Any]],
    requests: list[dict[str, Any]],
    consumed_requests: set[str],
    consumed_events: set[str],
    scheduled_slots: dict[str, str],
    *,
    now: str,
    timezone_name: str,
) -> list[dict[str, Any]]:
    """Muodosta ajastetut, tapahtuma- ja manuaalitriggerit yhteiseen jonoon."""
    candidates: list[dict[str, Any]] = []
    for maintenance_id, definition in maintenance_tasks.items():
        if definition.get("enabled") is not True:
            continue
        trigger = dict(definition.get("trigger", {}))
        trigger["maintenance_task_id"] = maintenance_id
        mode = trigger.get("mode")
        if mode == "scheduled":
            last_slot = scheduled_slots.get(maintenance_id)
            not_before = None
            if last_slot:
                not_before = local_stamp(parse_time(last_slot) + timedelta(minutes=1), ZoneInfo(timezone_name))
            scheduled_at = latest_cron_occurrence(
                trigger.get("schedule", ""),
                now=now,
                timezone_name=timezone_name,
                not_before=not_before,
            )
            if scheduled_at and maintenance_trigger_is_eligible(trigger, scheduled_due=True)[0]:
                candidates.append({
                    "candidate_id": f"{maintenance_id}:scheduled:{scheduled_at}",
                    "task_class": "maintenance",
                    "due_at": scheduled_at,
                    "eligible": True,
                    "payload": {"maintenance_task_id": maintenance_id, "trigger": {
                        "mode": "scheduled", "schedule": trigger["schedule"],
                        "scheduled_at": scheduled_at,
                    }},
                })
        elif mode == "event":
            matching = [
                event for event in events
                if event.get("event_type") == trigger.get("event_type")
                and event.get("event_id") not in consumed_events
                and isinstance(event.get("occurred_at"), str)
                and parse_time(event["occurred_at"]) <= parse_time(now)
            ]
            matching.sort(key=lambda event: (parse_time(event["occurred_at"]), event["event_id"]))
            if matching:
                event = matching[0]
                eligible, _ = maintenance_trigger_is_eligible(trigger, event=event, consumed_event_ids=consumed_events)
                if eligible:
                    candidates.append({
                        "candidate_id": f"{maintenance_id}:event:{event['event_id']}",
                        "task_class": "maintenance",
                        "due_at": event["occurred_at"],
                        "eligible": True,
                        "payload": {"maintenance_task_id": maintenance_id, "trigger": {
                            "mode": "event", "event_type": trigger["event_type"],
                            "event_id": event["event_id"], "source_run_id": event["run_id"],
                        }},
                    })
        elif mode == "manual":
            matching = [
                request for request in requests
                if request.get("maintenance_task_id") == maintenance_id
                and request.get("request_id") not in consumed_requests
                and parse_time(request["requested_at"]) <= parse_time(now)
            ]
            matching.sort(key=lambda request: (parse_time(request["requested_at"]), request["request_id"]))
            if matching:
                request = matching[0]
                eligible, _ = maintenance_trigger_is_eligible(trigger, manual_request=request)
                if eligible:
                    candidates.append({
                        "candidate_id": f"{maintenance_id}:manual:{request['request_id']}",
                        "task_class": "maintenance",
                        "due_at": request["requested_at"],
                        "eligible": True,
                        "payload": {"maintenance_task_id": maintenance_id, "request": request, "trigger": {
                            "mode": "manual", "requester_id": request["requester_id"],
                            "request_id": request["request_id"],
                        }},
                    })
    return candidates


def consecutive_class_state(runs: list[dict[str, Any]]) -> tuple[str | None, int]:
    """Johda viimeisimmän valinnan tehtäväluokka ja peräkkäisten valintojen määrä."""
    ordered = sorted(
        (run for run in runs if isinstance(run.get("issued_at"), str)),
        key=lambda run: (parse_time(run["issued_at"]), run.get("run_id", "")),
    )
    if not ordered:
        return None, 0
    last_class = ordered[-1].get("task_class")
    count = 0
    for run in reversed(ordered):
        if run.get("task_class") != last_class:
            break
        count += 1
    return last_class, count


def make_run_id(now: datetime, task_class: str, identifier: str, existing: set[str], zone: ZoneInfo) -> str:
    """Muodosta hyväksytty run_id ja vältä saman sekunnin tunnistetörmäys."""
    local = now.astimezone(zone).replace(microsecond=0)
    while True:
        offset_minutes = int(local.utcoffset().total_seconds() // 60)
        sign = "p" if offset_minutes >= 0 else "m"
        absolute = abs(offset_minutes)
        offset = f"{sign}{absolute // 60:02d}{absolute % 60:02d}"
        prefix = local.strftime("%Y%m%d-%H%M%S") + f"-{offset}"
        suffix = f"{identifier}" if task_class == "tracking" else f"maintenance-{identifier}"
        run_id = f"{prefix}-{suffix}"
        if run_id not in existing:
            return run_id
        local += timedelta(seconds=1)


def build_task(
    root: Path,
    selected: dict[str, Any],
    task_types: dict[str, dict],
    profiles: dict[str, dict],
    topics: dict[str, dict],
    maintenance_tasks: dict[str, dict],
    runs: list[dict[str, Any]],
    *,
    now: datetime,
    software_revision: str,
    instance_revision: str,
    timezone_name: str,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    """Luo tehtäväpyyntö, kanonisen ajotietueen ja sen aloitustapahtumat."""
    zone = ZoneInfo(timezone_name)
    issued_at = local_stamp(now, zone)
    task_class = selected["task_class"]
    if task_class == "tracking":
        payload = selected["payload"]
        topic_id, task_type_id = payload["topic_id"], payload["task_type"]
        topic, task_type = topics[topic_id], task_types[task_type_id]
        tracking_id = topic["tracking_id"]
        profiles_in_order = [profiles[profile_id] for profile_id in topic.get("profiles", [])]
        merged: dict[str, Any] = copy.deepcopy(task_type.get("defaults", {}))
        for profile in profiles_in_order:
            merged = merge(merged, profile.get("settings", {}))
        merged = merge(merged, topic.get("settings", {}))
        resolved = merge(merged, {"timezone": timezone_name, "execution_policy": task_type["execution_policy"]})
        run_id = make_run_id(now, "tracking", f"{topic_id}-{task_type_id}", {run["run_id"] for run in runs}, zone)
        deadline = now.astimezone(timezone.utc) + timedelta(seconds=task_type["execution_policy"]["task"]["deadline_seconds"])
        deadline_at = local_stamp(deadline, zone)
        previous = [
            run for run in runs if run.get("task_class") == "tracking"
            and run.get("outcome") in {"success", "partial", "no_report", "completed"}
            and isinstance(run.get("task"), dict) and run["task"].get("tracking_id") == tracking_id
        ]
        previous.sort(key=lambda run: parse_time(run["issued_at"]))
        period_from = previous[-1]["issued_at"] if previous else topic["initial_due_at"]
        request = {
            "schema_version": "1.0.0", "task_class": "tracking", "run_id": run_id,
            "software_revision": software_revision, "instance_revision": instance_revision,
            "issued_at": issued_at, "deadline_at": deadline_at,
            "inputs": [
                {"id": "topic-config", "kind": "topic_config", "repository": "instance",
                 "path": topic["_path"], "revision": instance_revision},
                {"id": "source-registry", "kind": "source_registry", "repository": "instance",
                 "path": "data/sources/registry.json", "revision": instance_revision},
            ],
            "instructions": [],
            "resolved_config": resolved,
            "tracking_id": tracking_id, "topic_id": topic_id, "task_type": task_type_id,
            "period": {"from": period_from, "to": None},
            "history": {"repository": "instance", "path": f"feeds/{topic_id}/{task_type_id}.xml", "revision": instance_revision},
            "profiles": [],
            "scheduled_due_at": payload["scheduled_due_at"],
        }
        request["instructions"].append({
            "id": f"{task_type_id}-instructions", "repository": "instance",
            "path": task_type["instruction"], "revision": instance_revision,
        })
        for profile in profiles_in_order:
            profile_id = profile["id"]
            request["profiles"].append({
                "id": profile_id, "repository": "instance",
                "path": profile["_path"], "revision": instance_revision,
            })
            request["instructions"].append({
                "id": f"{profile_id}-instructions", "repository": "instance",
                "path": profile["instruction"], "revision": instance_revision,
            })
        request["instructions"].append({
            "id": f"{topic_id}-instructions", "repository": "instance",
            "path": topic["instruction"], "revision": instance_revision,
        })
        run_task = {"tracking_id": tracking_id, "topic_id": topic_id, "task_type": task_type_id}
        run = {
            "schema_version": "1.0.0", "run_id": run_id, "task_class": "tracking",
            "task": run_task, "software_revision": software_revision,
            "instance_revision": instance_revision, "issued_at": issued_at,
            "scheduled_due_at": payload["scheduled_due_at"],
            "deadline_at": deadline_at, "task_lifecycle": "pending", "receiver_status": "pending",
            "validation": {"status": "not_run", "checks": []},
            "publication": {"status": "not_required"},
            "created_at": issued_at, "updated_at": issued_at,
        }
    else:
        payload = selected["payload"]
        maintenance_id = payload["maintenance_task_id"]
        definition = maintenance_tasks[maintenance_id]
        execution_policy = definition["execution_policy"]
        resolved = merge(definition.get("settings", {}), {
            "timezone": timezone_name, "execution_policy": execution_policy,
        })
        run_id = make_run_id(now, "maintenance", maintenance_id, {run["run_id"] for run in runs}, zone)
        deadline = now.astimezone(timezone.utc) + timedelta(seconds=execution_policy["task"]["deadline_seconds"])
        deadline_at = local_stamp(deadline, zone)
        trigger = dict(payload["trigger"])
        trigger["observed_at"] = issued_at
        request = {
            "schema_version": "1.0.0", "task_class": "maintenance", "run_id": run_id,
            "software_revision": software_revision, "instance_revision": instance_revision,
            "issued_at": issued_at, "deadline_at": deadline_at,
            "inputs": [],
            "instructions": [{
                "id": f"{maintenance_id}-instructions", "repository": "instance",
                "path": definition["instruction"], "revision": instance_revision,
            }],
            "resolved_config": resolved,
            "maintenance_task_id": maintenance_id, "maintenance_type_id": definition["maintenance_type_id"],
            "scope": definition["scope"], "trigger": trigger,
        }
        run_task = {
            "maintenance_task_id": maintenance_id,
            "maintenance_type_id": definition["maintenance_type_id"],
            "scope": definition["scope"],
        }
        consumption = {"mode": trigger["mode"], "observed_at": issued_at}
        if trigger["mode"] == "manual":
            consumption["request_id"] = trigger["request_id"]
        elif trigger["mode"] == "event":
            consumption["event_id"] = trigger["event_id"]
            consumption["event_type"] = trigger["event_type"]
            consumption["source_run_id"] = trigger["source_run_id"]
        else:
            consumption["scheduled_at"] = trigger["scheduled_at"]
            consumption["schedule"] = trigger["schedule"]
        run = {
            "schema_version": "1.0.0", "run_id": run_id, "task_class": "maintenance",
            "task": run_task, "software_revision": software_revision,
            "instance_revision": instance_revision, "issued_at": issued_at,
            "deadline_at": deadline_at, "trigger_consumption": consumption,
            "task_lifecycle": "pending", "receiver_status": "pending",
            "validation": {"status": "not_run", "checks": []},
            "publication": {"status": "not_required"},
            "created_at": issued_at, "updated_at": issued_at,
        }

    events = []
    for sequence, event_type, summary in (
        (1, "task_created", "Tehtäväpyyntö muodostettiin yhteisestä jonosta."),
        (2, "task_issued", "Tehtäväpyyntö asetettiin raportintuottajan noudettavaksi."),
    ):
        events.append({
            "event_id": str(uuid.uuid4()), "run_id": run_id, "sequence": sequence,
            "event_type": event_type, "occurred_at": issued_at,
            "actor": {"type": "system"}, "references": {}, "details": {"summary": summary},
        })
    return request, run, events



def append_queue_check(
    root: Path,
    *,
    observed_at: str,
    trigger_type: str,
    status: str,
    result: str,
    software_revision: str,
    instance_revision: str,
    check_interval_minutes: int,
    rejected_candidates: list[dict[str, str]] | None = None,
    task_class: str | None = None,
    run_id: str | None = None,
    released_run_id: str | None = None,
    workflow_run_id: str | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    """Lisää erillisen tarkistustietueen raportointiajoista riippumattomaan historiaan."""
    history_path = root / "data/queue-checks.jsonl"
    previous_success: str | None = None
    if history_path.exists():
        for number, line in enumerate(history_path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                raise ValueError(f"{history_path}:{number}: tyhjä rivi ei ole sallittu.")
            try:
                entry = json.loads(line)
            except json.JSONDecodeError as parse_error:
                raise ValueError(f"{history_path}:{number}: virheellinen JSON.") from parse_error
            if entry.get("status") == "success":
                value = entry.get("observed_at")
                if isinstance(value, str) and (
                    previous_success is None or parse_time(value) > parse_time(previous_success)
                ):
                    previous_success = value
    gap_detected = bool(
        previous_success
        and (parse_time(observed_at) - parse_time(previous_success)).total_seconds()
        > check_interval_minutes * 60
    )
    record: dict[str, Any] = {
        "schema_version": "1.0.0",
        "check_id": str(uuid.uuid4()),
        "trigger": trigger_type,
        "observed_at": observed_at,
        "status": status,
        "result": result,
        "software_revision": software_revision,
        "instance_revision": instance_revision,
        "gap_detected": gap_detected,
    }
    if previous_success:
        record["last_successful_check_at"] = previous_success
    if rejected_candidates:
        record["rejected_candidates"] = rejected_candidates
    if task_class:
        record["task_class"] = task_class
    if run_id:
        record["run_id"] = run_id
    if released_run_id:
        record["released_run_id"] = released_run_id
    if workflow_run_id:
        record["workflow_run_id"] = workflow_run_id
    if error:
        record["error"] = error[:4000]
    history_path.parent.mkdir(parents=True, exist_ok=True)
    with history_path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    return record


def process_instance(
    root: Path,
    *,
    now: str,
    software_revision: str,
    instance_revision: str,
    trigger_type: str = "manual",
    workflow_run_id: str | None = None,
) -> dict[str, Any]:
    """Valitse ja kirjoita enintään yksi tehtäväpyyntö tai vapauta ratkaistu tehtävä."""
    if not SHA.fullmatch(software_revision) or not SHA.fullmatch(instance_revision):
        raise ValueError("Ohjelmisto- ja instanssirevision on oltava 40-merkkisiä commit-SHA-tunnisteita.")
    instance = read_json(root / "config/instance.json")
    timezone_name = instance["timezone"]
    check_interval = instance["queue_policy"]["check_interval_minutes"]
    if trigger_type not in {"scheduled", "manual"}:
        raise ValueError("Tarkistuksen trigger_type on oltava scheduled tai manual.")
    zone = ZoneInfo(timezone_name)
    now_dt = parse_time(now).astimezone(zone)
    now_stamp = local_stamp(now_dt, zone)
    invalid = candidate_validation_errors(root)
    invalid_paths = set(invalid)
    rejected_candidates = invalid_candidate_records(invalid)
    task_types, profiles, topics, maintenance_tasks = load_configurations(root, invalid_paths)
    runs, events = load_history(root)
    requests = load_manual_requests(root, invalid_paths)
    consumed_requests, consumed_events, scheduled_slots = consumed_trigger_ids(runs)

    active_path = root / "data/tehtava.json"
    released_run_id = None
    if active_path.exists():
        active = read_json(active_path)
        active_run_id = active.get("run_id")
        run_path = root / "runs" / str(active_run_id) / "run.json"
        if not run_path.exists():
            raise ValueError("Aktiivisella tehtäväpyynnöllä ei ole kanonista ajotietuetta; jono pysäytettiin.")
        active_run = read_json(run_path)
        lifecycle = active_run.get("task_lifecycle")
        if lifecycle in {"pending", "running"}:
            deadline = active_run.get("deadline_at")
            if not isinstance(deadline, str):
                raise ValueError("Aktiiviselta tehtävältä puuttuu määräaika; jono pysäytettiin.")
            if deadline_state(now=now_stamp, deadline_at=deadline) == "timed_out":
                # Määräajan saavuttanut ajo merkitään vanhentuneeksi ennen kuin jono vapautetaan.
                active_run["task_lifecycle"] = "expired"
                active_run["outcome"] = "timed_out"
                active_run["receiver_status"] = "timed_out"
                active_run["completed_at"] = now_stamp
                active_run["updated_at"] = now_stamp
                write_json(run_path, active_run)
                event_path = run_path.parent / "events.jsonl"
                previous_events = [
                    json.loads(line) for line in event_path.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ] if event_path.exists() else []
                next_sequence = max((event.get("sequence", 0) for event in previous_events), default=0) + 1
                expired_event = {
                    "event_id": str(uuid.uuid4()), "run_id": active_run_id,
                    "sequence": next_sequence, "event_type": "task_expired",
                    "occurred_at": now_stamp, "actor": {"type": "system"},
                    "references": {}, "details": {
                        "reason": "task_deadline_reached",
                        "summary": "Tehtävän määräaika saavutettiin; aktiivinen tehtävä vapautettiin jonosta.",
                    },
                }
                with event_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(expired_event, ensure_ascii=False, separators=(",", ":")) + "\n")
                lifecycle = "expired"
            else:
                result = {"status": "active_task_exists", "run_id": active_run_id, "created": False}
                append_queue_check(
                    root, observed_at=now_stamp, trigger_type=trigger_type, status="success",
                    result="active_task_exists", software_revision=software_revision,
                    instance_revision=instance_revision, check_interval_minutes=check_interval,
                    run_id=active_run_id, rejected_candidates=rejected_candidates,
                )
                return result
        if lifecycle not in {"waiting_approval", "completed", "failed", "cancelled", "expired"}:
            raise ValueError(f"Aktiivisen ajon tuntematon elinkaaritila: {lifecycle}")
        active_path.unlink()
        released_run_id = active_run_id

    tracking = tracking_candidates(
        root, topics, task_types, runs, now=now_stamp, timezone_name=timezone_name
    )
    maintenance = maintenance_candidates(
        root, maintenance_tasks, runs, events, requests,
        consumed_requests, consumed_events, scheduled_slots,
        now=now_stamp, timezone_name=timezone_name,
    )
    policy = instance.get("queue_policy", {}).get("fairness", {})
    maximum = policy.get("max_consecutive_same_class")
    if type(maximum) is not int or maximum < 1:
        raise ValueError("queue_policy.fairness.max_consecutive_same_class puuttuu tai on virheellinen.")
    last_class, consecutive = consecutive_class_state(runs)
    decision = select_candidate(
        tracking + maintenance, now=now_stamp, last_task_class=last_class,
        consecutive_count=consecutive, max_consecutive_same_class=maximum,
    )
    selected = decision.get("selected")
    if selected is None:
        result = {
            "status": "empty_queue", "created": False,
            "released_run_id": released_run_id, "rejected": decision.get("rejected", []),
        }
        append_queue_check(
            root, observed_at=now_stamp, trigger_type=trigger_type, status="success",
            result="empty_queue", software_revision=software_revision,
            instance_revision=instance_revision, check_interval_minutes=check_interval,
            released_run_id=released_run_id, workflow_run_id=workflow_run_id,
            rejected_candidates=rejected_candidates,
        )
        return result

    request, run, new_events = build_task(
        root, selected, task_types, profiles, topics, maintenance_tasks, runs,
        now=now_dt, software_revision=software_revision,
        instance_revision=instance_revision, timezone_name=timezone_name,
    )
    write_json(active_path, request)
    run_dir = root / "runs" / run["run_id"]
    write_json(run_dir / "run.json", run)
    (run_dir / "events.jsonl").write_text(
        "".join(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n" for event in new_events),
        encoding="utf-8",
    )
    result = {
        "status": "task_created", "created": True, "run_id": run["run_id"],
        "task_class": run["task_class"], "candidate_id": selected["candidate_id"],
        "released_run_id": released_run_id, "rejected": decision.get("rejected", []),
        "rejected_candidates": rejected_candidates,
    }
    append_queue_check(
        root, observed_at=now_stamp, trigger_type=trigger_type, status="success",
        result="task_created", software_revision=software_revision,
        instance_revision=instance_revision, check_interval_minutes=check_interval,
        task_class=run["task_class"], run_id=run["run_id"],
        released_run_id=released_run_id, workflow_run_id=workflow_run_id,
        rejected_candidates=rejected_candidates,
    )
    return result


def main() -> int:
    """Suorita yksi jonotarkistus; varsinainen commit tehdään työnkulussa."""
    parser = argparse.ArgumentParser(description="Muodosta seuraava Aiheseuraimen tehtäväpyyntö.")
    parser.add_argument("--instance-root", type=Path, required=True)
    parser.add_argument("--software-revision", required=True)
    parser.add_argument("--instance-revision", required=True)
    parser.add_argument("--now", help="Offsetillinen ISO 8601 -aikaleima testaukseen.")
    parser.add_argument("--trigger", choices=("scheduled", "manual"), default="manual")
    parser.add_argument("--workflow-run-id")
    args = parser.parse_args()
    now = args.now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        result = process_instance(
            args.instance_root, now=now,
            software_revision=args.software_revision,
            instance_revision=args.instance_revision,
            trigger_type=args.trigger,
            workflow_run_id=args.workflow_run_id,
        )
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(f"Virhe: jonotarkistus keskeytettiin turvallisesti: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
