import json
import os
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo


WORKSPACE = Path(os.environ["GITHUB_WORKSPACE"])

CORE = WORKSPACE / "aiheseurain"
ARCHIVE = WORKSPACE / "aiheseurain-archive"
TASKS_DIR = CORE / "tasks"

CURRENT_TASK_FILE = TASKS_DIR / "current-task.json"
TASK_QUEUE_FILE = TASKS_DIR / "task-queue.json"
COMPLETED_TASKS_FILE = TASKS_DIR / "completed-tasks.json"

TIMEZONE = ZoneInfo("Europe/Helsinki")

IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")
TASK_ID_PATTERN = re.compile(r"^[A-Za-z0-9._+-]+$")


def validate_identifier(value, name):
    if not isinstance(value, str) or not IDENTIFIER_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid {name}: {value!r}")


def validate_task_id(value):
    if not isinstance(value, str) or not TASK_ID_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid task_id: {value!r}")


def load_json(path, default=None):
    if not path.is_file():
        if default is not None:
            return default
        raise FileNotFoundError(path)

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def write_json(path, data):
    temporary_file = path.with_suffix(path.suffix + ".tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")

    temporary_file.replace(path)


def get_publication_metadata(task_id):
    metadata_file = ARCHIVE / task_id / ".publication.json"

    if not metadata_file.is_file():
        raise FileNotFoundError(
            f"Publication metadata not found: {metadata_file}"
        )

    metadata = load_json(metadata_file)

    if metadata.get("task_id") != task_id:
        raise ValueError("Archive metadata task_id does not match.")

    return metadata


def get_publication_time(metadata):
    pub_date = metadata.get("pubDate")

    if not isinstance(pub_date, str):
        raise ValueError("Publication metadata has no valid pubDate.")

    publication_time = parsedate_to_datetime(pub_date)

    if publication_time.tzinfo is None:
        raise ValueError("Publication timestamp has no timezone.")

    return publication_time.astimezone(TIMEZONE)


def get_period_end(metadata):
    period_end = metadata.get("period_end")

    if not isinstance(period_end, str):
        raise ValueError("Publication metadata has no valid period_end.")

    try:
        parsed_period_end = datetime.fromisoformat(period_end)
    except ValueError as error:
        raise ValueError(
            "Publication metadata period_end is not a valid ISO 8601 timestamp."
        ) from error

    if parsed_period_end.tzinfo is None:
        raise ValueError("period_end must include timezone information.")

    return parsed_period_end.astimezone(TIMEZONE)


def make_task_id(topic_id, task_type_id, activation_time):
    timestamp = activation_time.strftime("%Y-%m-%dT%H-%M-%S%z")
    return f"{topic_id}_{task_type_id}_{timestamp}"


def validate_task(task):
    if not isinstance(task, dict):
        raise ValueError("Queued task must be a JSON object.")

    topic_id = task.get("topic_id")
    task_type_id = task.get("task_type_id")
    period_start = task.get("period_start")

    validate_identifier(topic_id, "topic_id")
    validate_identifier(task_type_id, "task_type_id")

    if not isinstance(period_start, str):
        raise ValueError("Queued task has no valid period_start.")

    parsed_period_start = datetime.fromisoformat(period_start)

    if parsed_period_start.tzinfo is None:
        raise ValueError("period_start must include timezone information.")


def main():
    task_id = os.environ.get("TASK_ID")

    validate_task_id(task_id)

    metadata = get_publication_metadata(task_id)

    topic_id = metadata.get("topic_id")
    task_type_id = metadata.get("task_type_id")

    validate_identifier(topic_id, "topic_id")
    validate_identifier(task_type_id, "task_type_id")

    publication_time = get_publication_time(metadata)
    published_at = publication_time.isoformat(timespec="seconds")

    period_end = get_period_end(metadata).isoformat(timespec="seconds")

    current_task = load_json(CURRENT_TASK_FILE)
    task_queue = load_json(TASK_QUEUE_FILE)
    completed_tasks = load_json(COMPLETED_TASKS_FILE, default=[])

    if not isinstance(task_queue, list):
        raise ValueError("task-queue.json must contain a JSON array.")

    if not isinstance(completed_tasks, list):
        raise ValueError("completed-tasks.json must contain a JSON array.")

    # A history entry is the definitive indication that this task
    # has already been rotated.
    existing_entries = [
        entry for entry in completed_tasks
        if isinstance(entry, dict) and entry.get("task_id") == task_id
    ]

    if existing_entries:
        if len(existing_entries) != 1:
            raise ValueError(
                f"Task appears more than once in history: {task_id}"
            )

        existing = existing_entries[0]

        if (
            existing.get("topic_id") != topic_id
            or existing.get("task_type_id") != task_type_id
            or existing.get("published_at") != published_at
        ):
            raise ValueError(
                f"History entry does not match publication metadata: {task_id}"
            )

        print(f"Task rotation already completed: {task_id}")
        return

    if current_task.get("task_id") != task_id:
        raise ValueError(
            f"Cannot rotate task {task_id}: "
            f"current task is {current_task.get('task_id')!r}."
        )

    current_topic_id = current_task.get("topic_id")
    current_task_type_id = current_task.get("task_type_id")
    current_period_start = current_task.get("period_start")

    if (
        current_topic_id != topic_id
        or current_task_type_id != task_type_id
    ):
        raise ValueError(
            "Current task does not match publication metadata."
        )

    completed_entry = {
        "task_id": task_id,
        "topic_id": topic_id,
        "task_type_id": task_type_id,
        "period_start": current_period_start,
        "published_at": published_at,
    }

    # Validate all queued tasks before changing the files.
    for queued_task in task_queue:
        validate_task(queued_task)

    # Activate the next queued task, or repeat the completed task
    # immediately if the queue is empty.
    if task_queue:
        next_task_data = task_queue.pop(0)
        activation_time = datetime.now(TIMEZONE)

        next_task = {
            "task_id": make_task_id(
                next_task_data["topic_id"],
                next_task_data["task_type_id"],
                activation_time
            ),
            "topic_id": next_task_data["topic_id"],
            "task_type_id": next_task_data["task_type_id"],
            "period_start": next_task_data["period_start"],
        }

        # Put the completed task at the end of the queue.
        # Its next reporting period starts at the previous task's period_end.
        task_queue.append({
            "topic_id": topic_id,
            "task_type_id": task_type_id,
            "period_start": period_end,
        })

    else:
        # No other tasks are queued. Repeat the completed task directly.
        activation_time = datetime.now(TIMEZONE)

        next_task = {
            "task_id": make_task_id(
                topic_id,
                task_type_id,
                activation_time
            ),
            "topic_id": topic_id,
            "task_type_id": task_type_id,
            "period_start": period_end,
        }

    # Append the completed task to history.
    completed_tasks.append(completed_entry)

    # These files are committed together by the workflow.
    write_json(TASK_QUEUE_FILE, task_queue)
    write_json(CURRENT_TASK_FILE, next_task)
    write_json(COMPLETED_TASKS_FILE, completed_tasks)

    print(f"Completed task added to history: {task_id}")
    print(f"Next task period_start: {next_task['period_start']}")
    print(f"Next active task: {next_task['task_id']}")


if __name__ == "__main__":
    main()

