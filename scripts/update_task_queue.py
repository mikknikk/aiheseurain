import json
import os
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo


TIMEZONE = ZoneInfo("Europe/Helsinki")

WORKSPACE = Path(os.environ.get("GITHUB_WORKSPACE", "."))
INSTANCE_DIR = WORKSPACE / "aiheseurain"
ARCHIVE_DIR = WORKSPACE / "aiheseurain-archive"

TASKS_DIR = INSTANCE_DIR / "tasks"
CURRENT_TASK_FILE = TASKS_DIR / "current-task.json"
TASK_QUEUE_FILE = TASKS_DIR / "task-queue.json"
COMPLETED_TASKS_FILE = TASKS_DIR / "completed-tasks.json"


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def get_task_metadata(task_id):
    task_dir = ARCHIVE_DIR / task_id
    publication_file = task_dir / ".publication.json"
    metadata_file = task_dir / "metadata.json"

    if not publication_file.is_file():
        raise FileNotFoundError(
            f"Publication metadata not found: {publication_file}"
        )

    if not metadata_file.is_file():
        raise FileNotFoundError(
            f"Task metadata not found: {metadata_file}"
        )

    publication_metadata = load_json(publication_file)
    task_metadata = load_json(metadata_file)

    if publication_metadata.get("task_id") != task_id:
        raise ValueError(
            "Publication metadata task_id does not match the completed task."
        )

    return publication_metadata, task_metadata


def get_publication_time(metadata):
    pub_date = metadata.get("pubDate")

    if not isinstance(pub_date, str):
        raise ValueError("Publication metadata has no valid pubDate.")

    try:
        publication_time = parsedate_to_datetime(pub_date)
    except (TypeError, ValueError) as error:
        raise ValueError(
            "Publication metadata pubDate is not a valid date."
        ) from error

    if publication_time.tzinfo is None:
        raise ValueError("pubDate must include timezone information.")

    return publication_time.astimezone(TIMEZONE)


def get_period_end(metadata, fallback):
    period_end = metadata.get("period_end")

    # Jos period_end puuttuu tai on null, käytetään julkaisuaikaa.
    if period_end is None:
        return fallback

    if not isinstance(period_end, str):
        raise ValueError(
            "Task metadata period_end must be a string."
        )

    try:
        parsed_period_end = datetime.fromisoformat(period_end)
    except ValueError as error:
        raise ValueError(
            "Task metadata period_end is not a valid ISO 8601 timestamp."
        ) from error

    if parsed_period_end.tzinfo is None:
        raise ValueError("period_end must include timezone information.")

    return parsed_period_end.astimezone(TIMEZONE)


def get_task_id(task):
    task_id = task.get("task_id")

    if not isinstance(task_id, str) or not task_id:
        raise ValueError("Task has no valid task_id.")

    return task_id


def validate_task(task, require_task_id=False):
    if not isinstance(task, dict):
        raise ValueError("Task must be a JSON object.")

    if require_task_id:
        get_task_id(task)

    for field in ("topic_id", "task_type_id"):
        value = task.get(field)

        if not isinstance(value, str) or not value:
            raise ValueError(f"Task has no valid {field}.")

    # period_start on tehtävän ylimmän tason kenttä.
    # Null on sallittu esimerkiksi uuden tehtävän aloituksessa.
    period_start = task.get("period_start")

    if period_start is not None and not isinstance(period_start, str):
        raise ValueError("Task has no valid period_start.")

    return task


def activate_task(task):
    activation_time = datetime.now(TIMEZONE).replace(microsecond=0)

    task["activated_at"] = activation_time.isoformat(timespec="seconds")

    task["task_id"] = (
        f"{task['topic_id']}_{task['task_type_id']}_"
        f"{activation_time.strftime('%Y-%m-%dT%H-%M-%S%z')}"
    )

    return task


def main():
    current_task = validate_task(
        load_json(CURRENT_TASK_FILE),
        require_task_id=True,
    )
    task_id = get_task_id(current_task)

    publication_metadata, task_metadata = get_task_metadata(task_id)

    if publication_metadata.get("topic_id") != current_task.get("topic_id"):
        raise ValueError(
            "Publication metadata topic_id does not match the current task."
        )

    if publication_metadata.get("task_type_id") != current_task.get("task_type_id"):
        raise ValueError(
            "Publication metadata task_type_id does not match the current task."
        )

    publication_time = get_publication_time(publication_metadata)
    published_at = publication_time.isoformat(timespec="seconds")

    period_end = get_period_end(
        task_metadata,
        publication_time,
    ).isoformat(timespec="seconds")

    queue_data = load_json(TASK_QUEUE_FILE)
    completed_data = load_json(COMPLETED_TASKS_FILE)

    if not isinstance(queue_data, list):
        raise ValueError("Task queue must be a JSON array.")

    if not isinstance(completed_data, list):
        raise ValueError("Completed tasks must be a JSON array.")

    # Tarkistetaan, onko tehtävä jo käsitelty.
    completed_ids = {
        entry.get("task_id")
        for entry in completed_data
        if isinstance(entry, dict)
    }

    if task_id in completed_ids:
        print(f"Task {task_id} has already been processed.")
        return

    # Varmistetaan, ettei tehtävä ole jo jonossa.
    queued_ids = {
        entry.get("task_id")
        for entry in queue_data
        if isinstance(entry, dict)
    }

    if task_id in queued_ids:
        raise ValueError(
            f"Completed task {task_id} is already present in the queue."
        )

    # Tallennetaan valmistuneen tehtävän tiedot historiaan.
    completed_entry = {
        "task_id": task_id,
        "topic_id": current_task["topic_id"],
        "task_type_id": current_task["task_type_id"],
        "published_at": published_at,
    }

    completed_data.append(completed_entry)

    # Valmistunut tehtävä palautetaan jonoon seuraavaa kierrosta varten.
    # Uusi period_start tulee tehtävän metatietojen period_end-kentästä.
    repeated_task = current_task.copy()
    repeated_task.pop("task_id", None)
    repeated_task.pop("activated_at", None)
    repeated_task["period_start"] = period_end

    if queue_data:
        # Otetaan jonon ensimmäinen tehtävä aktiiviseksi.
        next_task = validate_task(queue_data.pop(0))

        # Luodaan tehtävälle uusi tunniste aktivoinnin yhteydessä.
        current_task = activate_task(next_task)

        # Lisätään valmistunut tehtävä jonon loppuun.
        queue_data.append(repeated_task)

    else:
        # Jos jono on tyhjä, sama tehtävä aktivoidaan uudelleen.
        # Myös tässä tapauksessa luodaan uusi task_id.
        repeated_task = activate_task(repeated_task)
        current_task = repeated_task

    # Tallennetaan päivitetyt tiedot.
    save_json(CURRENT_TASK_FILE, current_task)
    save_json(TASK_QUEUE_FILE, queue_data)
    save_json(COMPLETED_TASKS_FILE, completed_data)

    print(f"Completed task: {task_id}")
    print(f"Published at: {published_at}")
    print(f"Next period start: {period_end}")
    print(f"New current task: {get_task_id(current_task)}")


if __name__ == "__main__":
    main()

