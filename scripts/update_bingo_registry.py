#!/usr/bin/env python3
"""Merge a bingo-monitor snapshot into the per-topic monitor registry."""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path

IDENTIFIER = re.compile(r"^[A-Za-z0-9._-]{1,120}$")
STATUSES = {"open", "candidate", "partially_fulfilled", "fulfilled", "not_fulfilled"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_timestamp(value, field, nullable=False):
    if value is None and nullable:
        return
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO 8601 timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError(f"{field} must include timezone information")


def monitor_identity(task):
    topic = task.get("topic_id")
    task_type = task.get("task_type_id")
    profiles = task.get("profiles") or []
    if not isinstance(topic, str) or not IDENTIFIER.fullmatch(topic):
        raise ValueError("Invalid task topic_id")
    if task_type != "bingo-monitor":
        raise ValueError("Task is not a bingo-monitor")
    if not isinstance(profiles, list) or len(profiles) != 1:
        raise ValueError("A bingo monitor must have exactly one profile")
    profile = profiles[0]
    if not isinstance(profile, str) or not IDENTIFIER.fullmatch(profile):
        raise ValueError("Invalid bingo profile_id")
    expected = "_".join([topic, task_type, profile])
    monitor_id = task.get("monitor_id") or expected
    if monitor_id != expected:
        raise ValueError("Task monitor_id does not match topic, task type and profile")
    return topic, profile, monitor_id


def validate_delivery(delivery, topic, profile):
    if not isinstance(delivery, dict):
        raise ValueError("events.json must contain an object")
    if (delivery.get("schema_version"), delivery.get("topic_id"),
            delivery.get("task_type_id"), delivery.get("profile_id")) != (
            "1.0", topic, "bingo-monitor", profile):
        raise ValueError("events.json identity does not match the task snapshot")
    validate_timestamp(delivery.get("generated_at"), "generated_at")
    for field in ("period_start", "period_end"):
        validate_timestamp(delivery.get(field), field, nullable=True)
    events = delivery.get("events")
    if not isinstance(events, list):
        raise ValueError("events must be an array")
    seen = set()
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("Each event must be an object")
        event_id = event.get("event_id")
        if not isinstance(event_id, str) or not IDENTIFIER.fullmatch(event_id):
            raise ValueError("Invalid event_id")
        if event_id in seen:
            raise ValueError(f"Duplicate event_id: {event_id}")
        seen.add(event_id)
        if not isinstance(event.get("statement"), str) or not event["statement"].strip():
            raise ValueError(f"Missing statement for event {event_id}")
        if event.get("status") not in STATUSES:
            raise ValueError(f"Invalid status for event {event_id}")
        for field in ("occurred_at", "confirmed_at"):
            validate_timestamp(event.get(field), f"{event_id}.{field}", nullable=True)
        validate_timestamp(event.get("observed_at"), f"{event_id}.observed_at")
        if not isinstance(event.get("sources", []), list):
            raise ValueError(f"sources must be an array for event {event_id}")
    return events


def empty(topic):
    return {"schema_version": "1.0", "topic_id": topic, "monitors": {}}


def update(delivery, task, registry):
    topic, profile, monitor_id = monitor_identity(task)
    if not isinstance(registry, dict):
        raise ValueError("Registry must contain an object")
    if registry.get("schema_version") != "1.0" or registry.get("topic_id") != topic:
        raise ValueError("Existing registry has an incompatible identity or schema")
    monitors = registry.get("monitors")
    if not isinstance(monitors, dict):
        raise ValueError("Registry monitors must be an object")
    events = validate_delivery(delivery, topic, profile)
    monitors[monitor_id] = {
        "monitor_id": monitor_id,
        "profile_id": profile,
        "generated_at": delivery["generated_at"],
        "period_start": delivery.get("period_start"),
        "period_end": delivery.get("period_end"),
        "events": events,
    }
    registry["monitors"] = monitors
    registry["updated_at"] = delivery["generated_at"]
    return registry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delivery", type=Path, required=True)
    parser.add_argument("--task", type=Path, required=True)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--root", type=Path, default=Path("data"))
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", args.topic):
        raise ValueError("Invalid topic")
    task = load(args.task)
    topic, _, _ = monitor_identity(task)
    if topic != args.topic:
        raise ValueError("Task topic does not match --topic")
    delivery = load(args.delivery)
    target = args.root / topic / "bingo-events.json"
    registry = load(target) if target.exists() else empty(topic)
    updated = update(delivery, task, registry)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
    print(f"Updated {target} for {task.get('monitor_id') or '_'.join([topic, 'bingo-monitor', *(task.get('profiles') or [])])}")


if __name__ == "__main__":
    main()
