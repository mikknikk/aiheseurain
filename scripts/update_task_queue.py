import json
import os
import re
import uuid
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from archive import find_archived_task

TIMEZONE = ZoneInfo("Europe/Helsinki")
WORKSPACE = Path(os.environ.get("GITHUB_WORKSPACE", "."))
INSTANCE_DIR = WORKSPACE / "aiheseurain"
ARCHIVE_DIR = WORKSPACE / "aiheseurain-archive"
TASKS_DIR = INSTANCE_DIR / "tasks"
CURRENT_TASK_FILE = TASKS_DIR / "current-task.json"
TASK_QUEUE_FILE = TASKS_DIR / "task-queue.json"
COMPLETED_TASKS_FILE = TASKS_DIR / "completed-tasks.json"

NEWS_REPORT_TASK_TYPE = "news-report"


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def get_task_metadata(task_id):
    task_dir = find_archived_task(ARCHIVE_DIR, task_id)

    if task_dir is None:
        raise FileNotFoundError(
            f"Archived task directory not found for task_id: {task_id}"
        )

    marker = task_dir / "task-completed"
    publication_file = task_dir / ".publication.json"
    metadata_file = task_dir / "metadata.json"

    if not marker.is_file():
        raise FileNotFoundError(
            f"Archived task completion marker not found: {marker}"
        )

    if not publication_file.is_file():
        raise FileNotFoundError(
            f"Publication metadata not found: {publication_file}"
        )

    if not metadata_file.is_file():
        raise FileNotFoundError(
            f"Task metadata not found: {metadata_file}"
        )

    publication = load_json(publication_file)
    metadata = load_json(metadata_file)

    if not isinstance(publication, dict) or not isinstance(metadata, dict):
        raise ValueError(
            "Archived task metadata files must contain JSON objects."
        )

    if publication.get("task_id") != task_id:
        raise ValueError(
            "Publication metadata task_id does not match the current task."
        )

    return publication, metadata


def get_publication_time(publication):
    pub_date = publication.get("pubDate")

    if not isinstance(pub_date, str):
        raise ValueError(
            "Publication metadata has no valid pubDate."
        )

    try:
        parsed = parsedate_to_datetime(pub_date)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"Invalid publication pubDate: {pub_date}"
        ) from error

    if parsed.tzinfo is None:
        raise ValueError("pubDate must include timezone information.")

    return parsed.astimezone(TIMEZONE)


def get_period_end(metadata, publication_time):
    period_end = metadata.get("period_end")

    if period_end is None:
        return publication_time

    if not isinstance(period_end, str):
        raise ValueError(
            "Task metadata period_end must be a string or null."
        )

    try:
        parsed = datetime.fromisoformat(period_end)
    except ValueError as error:
        raise ValueError(
            f"Invalid ISO 8601 period_end: {period_end}"
        ) from error

    if parsed.tzinfo is None:
        raise ValueError("period_end must include timezone information.")

    parsed = parsed.astimezone(TIMEZONE)
    if parsed > publication_time:
        print(
            f"Warning: period_end {parsed.isoformat()} is after publication "
            f"{publication_time.isoformat()}; using publication time instead."
        )
        return publication_time

    return parsed


def get_task_id(task):
    task_id = task.get("task_id")

    if not isinstance(task_id, str) or not task_id:
        raise ValueError("Task has no valid task_id.")

    return task_id


def validate_archived_identity(current_task, publication, metadata):
    """Ensure archived publication and task snapshot belong to this monitor."""
    for source_name, source in (("Publication", publication), ("Task metadata", metadata)):
        if source.get("monitor_id") not in (None, current_task["monitor_id"], f"{current_task['topic_id']}-{current_task['task_type_id']}"):
            raise ValueError(f"{source_name} monitor_id does not match current task.")

    for field in ("topic_id", "task_type_id"):
        if publication.get(field) != current_task[field]:
            raise ValueError(
                f"Publication metadata {field} does not match current task."
            )
        if metadata.get(field) not in (None, current_task[field]):
            raise ValueError(
                f"Archived task metadata {field} does not match current task."
            )


def validate_task(task, require_task_id=False):
    if not isinstance(task, dict):
        raise ValueError("Task must be a JSON object.")

    if require_task_id:
        get_task_id(task)

    if not task.get("monitor_id"):
        # Compatibility with tasks activated before monitor IDs were introduced.
        task = dict(task, monitor_id="_".join([task.get("topic_id"), task.get("task_type_id"), *task.get("profiles", [])]))
    if not isinstance(task["monitor_id"], str) or len(task["monitor_id"]) > 80 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:_[a-z0-9]+(?:-[a-z0-9]+)*)*", task["monitor_id"]):
        raise ValueError("Invalid monitor_id.")
    for field in ("topic_id", "task_type_id"):
        if not isinstance(task.get(field), str) or not task[field]:
            raise ValueError(f"Task has no valid {field}.")

    period_start = task.get("period_start")

    if period_start is not None and not isinstance(period_start, str):
        raise ValueError("Task period_start must be a string or null.")

    return task


def normalize_completed_history(completed):
    """Backfill legacy history with the single pre-monitor monitor identity.

    Historical tasks predate parallel monitors, so topic/task-type is a safe
    mapping for those records. Incomplete or already identified entries are
    left untouched rather than guessed.
    """
    for entry in completed:
        if not isinstance(entry, dict) or entry.get("monitor_id"):
            continue

        topic_id = entry.get("topic_id")
        task_type_id = entry.get("task_type_id")
        if (
            isinstance(topic_id, str)
            and topic_id
            and isinstance(task_type_id, str)
            and task_type_id
        ):
            legacy_monitor_id = "_".join([topic_id, task_type_id, *entry.get("profiles", [])])
            if (
                len(legacy_monitor_id) <= 80
                and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:_[a-z0-9]+(?:-[a-z0-9]+)*)*", legacy_monitor_id)
            ):
                entry["monitor_id"] = legacy_monitor_id

    return completed


def validate_monitor_set(current_task, queue):
    """Ensure each monitor has at most one outstanding task, including current."""
    current = validate_task(current_task, require_task_id=True)
    seen = {current["monitor_id"]: "current task"}

    for index, entry in enumerate(queue):
        queued = validate_task(entry)
        monitor_id = queued["monitor_id"]
        if monitor_id in seen:
            raise ValueError(
                f"Duplicate outstanding monitor_id {monitor_id!r}: "
                f"{seen[monitor_id]} and queue entry {index}."
            )
        seen[monitor_id] = f"queue entry {index}"



def validate_monitor_registry(registry):
    """Validate the persistent monitor definitions and their stable identities."""
    if not isinstance(registry, dict) or registry.get("schema_version") != 1:
        raise ValueError("Monitor registry must use schema_version 1.")
    monitors = registry.get("monitors")
    if not isinstance(monitors, list):
        raise ValueError("Monitor registry monitors must be an array.")

    indexed = {}
    for index, monitor in enumerate(monitors):
        if not isinstance(monitor, dict):
            raise ValueError(f"Monitor registry entry {index} must be an object.")
        monitor_id = monitor.get("monitor_id")
        if (
            not isinstance(monitor_id, str)
            or len(monitor_id) > 80
            or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:_[a-z0-9]+(?:-[a-z0-9]+)*)*", monitor_id)
        ):
            raise ValueError(f"Invalid monitor_id in registry entry {index}.")
        if monitor_id in indexed:
            raise ValueError(f"Duplicate monitor_id in registry: {monitor_id}.")
        for field in ("topic_id", "task_type_id", "display_name"):
            if not isinstance(monitor.get(field), str) or not monitor[field].strip():
                raise ValueError(f"Monitor {monitor_id} has no valid {field}.")
        profiles = monitor.get("profiles")
        if (
            not isinstance(profiles, list)
            or any(not isinstance(profile, str) or not profile.strip() for profile in profiles)
            or len(profiles) != len(set(profiles))
        ):
            raise ValueError(f"Monitor {monitor_id} has invalid profiles.")
        if not isinstance(monitor.get("active"), bool):
            raise ValueError(f"Monitor {monitor_id} has no boolean active flag.")
        indexed[monitor_id] = monitor
    return indexed


def validate_task_against_registry(task, registry):
    """Ensure queued/current task snapshots match their persistent definition."""
    task = validate_task(task)
    monitor = registry.get(task["monitor_id"])
    if monitor is None:
        raise ValueError(f"Task references unknown monitor_id: {task['monitor_id']}.")
    if not monitor["active"]:
        raise ValueError(f"Task references inactive monitor: {task['monitor_id']}.")
    for field in ("topic_id", "task_type_id", "profiles"):
        actual = task.get(field, [] if field == "profiles" else None)
        if actual != monitor[field]:
            raise ValueError(
                f"Task {task['monitor_id']} {field} does not match monitor registry."
            )
    return task


def reconcile_monitor_queue(current_task, queue, registry):
    """Apply definitions at the next cycle boundary, never to the active snapshot.

    Preserve queue order and per-monitor period state. Newly activated monitors
    join at the tail; inactive queued monitors are removed. A running monitor
    is allowed to finish even if deactivated.
    """
    current = validate_task(current_task, require_task_id=True)
    validate_monitor_set(current, queue)
    if current["monitor_id"] not in registry:
        raise ValueError("Current monitor is missing from registry.")
    result = []
    seen = {current["monitor_id"]}
    for entry in queue:
        task = validate_task(entry)
        monitor_id = task["monitor_id"]
        definition = registry.get(monitor_id)
        if definition is None:
            raise ValueError(f"Queued monitor missing from registry: {monitor_id}.")
        if not definition["active"]:
            # Preserve the last scheduled period when pausing a queued monitor.
            definition["resume_period_start"] = task.get("period_start")
            continue
        if any(task[field] != definition[field] for field in ("topic_id", "task_type_id")):
            raise ValueError(f"Monitor identity fields changed: {monitor_id}.")
        result.append(dict(task, profiles=list(definition["profiles"])))
        seen.add(monitor_id)
    for monitor_id, definition in registry.items():
        if not definition["active"] or monitor_id in seen:
            continue
        result.append({
            "monitor_id": monitor_id,
            "topic_id": definition["topic_id"],
            "task_type_id": definition["task_type_id"],
            "profiles": list(definition["profiles"]),
            "period_start": definition.get("resume_period_start", definition.get("initial_period_start")),
        })
        seen.add(monitor_id)
    return result


def normalize_task(task):
    """
    period_start belongs only to news-report tasks.

    Other task types must not carry a reporting-period start,
    regardless of what an older queue entry or current-task file contains.
    """
    task = task.copy()

    if task["task_type_id"] != NEWS_REPORT_TASK_TYPE:
        task["period_start"] = None

    return task


def activate_task(task):
    activation_time = datetime.now(TIMEZONE).replace(microsecond=0)
    task = normalize_task(task)

    task["activated_at"] = activation_time.isoformat(timespec="seconds")
    task["task_id"] = (
        f"{task['monitor_id']}--"
        f"{activation_time.strftime('%Y%m%dT%H%M%S%z') + '-' + uuid.uuid4().hex[:8]}"
    )

    return task


def get_next_period_start(current_task, metadata, publication_time):
    """
    Calculate the next reporting period only for news-report tasks.
    """
    if current_task["task_type_id"] != NEWS_REPORT_TASK_TYPE:
        return None

    return get_period_end(
        metadata,
        publication_time
    ).isoformat(timespec="seconds")


def prepare_next_monitor_task(current_task, metadata, publication_time):
    """Create the next iteration from this monitor's own completed task."""
    repeated = current_task.copy()
    repeated.pop("task_id", None)
    repeated.pop("activated_at", None)
    repeated["period_start"] = get_next_period_start(
        current_task, metadata, publication_time
    )
    return repeated


def main():
    current_task = validate_task(
        load_json(CURRENT_TASK_FILE),
        require_task_id=True
    )

    task_id = get_task_id(current_task)
    expected_task_id = os.environ.get("TASK_ID")

    if expected_task_id and expected_task_id != task_id:
        raise ValueError(
            f"Task ID mismatch: workflow={expected_task_id}, "
            f"current_task={task_id}"
        )

    publication, metadata = get_task_metadata(task_id)

    validate_archived_identity(current_task, publication, metadata)

    publication_time = get_publication_time(publication)

    next_period_start = get_next_period_start(
        current_task,
        metadata,
        publication_time
    )

    published_at = publication_time.isoformat(timespec="seconds")

    queue = load_json(TASK_QUEUE_FILE)
    completed = load_json(COMPLETED_TASKS_FILE)

    if not isinstance(queue, list):
        raise ValueError("Task queue must be a JSON array.")

    if not isinstance(completed, list):
        raise ValueError("Completed tasks must be a JSON array.")

    registry = validate_monitor_registry(load_json(TASKS_DIR / "monitors.json"))
    queue = reconcile_monitor_queue(current_task, queue, registry)
    for queued_task in queue:
        validate_task_against_registry(queued_task, registry)
    completed = normalize_completed_history(completed)

    matches = [
        entry for entry in completed
        if isinstance(entry, dict) and entry.get("task_id") == task_id
    ]

    if len(matches) > 1:
        raise ValueError(
            f"Task appears more than once in completed history: {task_id}"
        )

    if matches:
        existing = matches[0]
        if existing.get("monitor_id") not in (None, current_task["monitor_id"]):
            raise ValueError("Completed monitor_id mismatch.")

        for field in ("topic_id", "task_type_id"):
            if existing.get(field) != current_task[field]:
                raise ValueError(
                    f"Completed history {field} does not match current task."
                )

        print(
            "Recovering queue update for task already in completed history: "
            f"{task_id}"
        )
    else:
        completed.append({
            "task_id": task_id,
            "monitor_id": current_task["monitor_id"],
            "topic_id": current_task["topic_id"],
            "task_type_id": current_task["task_type_id"],
            "published_at": published_at,
        })

    definition = registry[current_task["monitor_id"]]
    repeated = None
    if not definition["active"]:
        # Resume from this monitor's own completed period after reactivation.
        definition["resume_period_start"] = next_period_start
    if definition["active"]:
        repeated = prepare_next_monitor_task(
            current_task, metadata, publication_time
        )
        if any(current_task[field] != definition[field] for field in ("topic_id", "task_type_id")):
            raise ValueError("Current monitor identity fields changed.")
        repeated["profiles"] = list(definition["profiles"])

    # Do not append the same next iteration twice if a prior execution
    # already staged that queue state. Compare task identity and period,
    # not transient task IDs.
    already_queued = repeated is not None and any(
        isinstance(entry, dict)
        and validate_task(entry)["monitor_id"] == repeated["monitor_id"]
        and entry.get("period_start") == repeated["period_start"]
        for entry in queue
    )

    if queue:
        next_task = validate_task(queue.pop(0))
        new_current = activate_task(next_task)

        if repeated is not None and not already_queued:
            queue.append(repeated)
    elif repeated is not None:
        new_current = activate_task(repeated)
    else:
        # No active monitors remain. Do not silently reactivate a disabled
        # monitor or discard the current snapshot.
        raise ValueError("No active monitors remain; current task retained.")

    # GitHub Actions commits these three files together in one repository
    # commit.
    save_json(TASKS_DIR / "monitors.json", {"schema_version": 1, "monitors": list(registry.values())})
    save_json(TASK_QUEUE_FILE, queue)
    save_json(COMPLETED_TASKS_FILE, completed)
    save_json(CURRENT_TASK_FILE, new_current)

    print(f"Completed task: {task_id}")
    print(f"Published at: {published_at}")
    print(f"Next period start: {next_period_start}")
    print(f"New current task: {get_task_id(new_current)}")


if __name__ == "__main__":
    main()
