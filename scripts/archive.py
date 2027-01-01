"""Shared archive path and lookup helpers for Aiheseurain.

Archive layout: <archive-root>/<YYYY>/<MM>/<task_id>/ or\n<task_id>_failed_<YYYYMMDDTHHMMSS+ZZZZ>/ for rejected attempts.
"""
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("Europe/Helsinki")
YEAR_PATTERN = re.compile(r"^\d{4}$")
MONTH_PATTERN = re.compile(r"^(0[1-9]|1[0-2])$")
TASK_ID_PATTERN = re.compile(r"^[A-Za-z0-9._+-]+$")


def validate_task_id(task_id):
    """Reject task IDs that cannot safely be used as one path component."""
    if not isinstance(task_id, str) or not TASK_ID_PATTERN.fullmatch(task_id):
        raise ValueError(f"Invalid task_id: {task_id!r}")


def path_for_timestamp(archive_root, timestamp):
    """Return the canonical archive path for a timezone-aware timestamp."""
    if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
        raise ValueError("Archive timestamp must be timezone-aware.")

    local_time = timestamp.astimezone(TIMEZONE)

    return (
        Path(archive_root)
        / local_time.strftime("%Y")
        / local_time.strftime("%m")
    )


def find_archived_task(archive_root, task_id):
    """Find exactly one archived task by its stable task_id."""
    validate_task_id(task_id)

    root = Path(archive_root)

    if not root.is_dir():
        return None

    matches = []

    for year_dir in root.iterdir():
        if not year_dir.is_dir() or not YEAR_PATTERN.fullmatch(year_dir.name):
            continue

        for month_dir in year_dir.iterdir():
            if (
                not month_dir.is_dir()
                or not MONTH_PATTERN.fullmatch(month_dir.name)
            ):
                continue

            candidate = month_dir / task_id

            if candidate.is_dir():
                matches.append(candidate)

    if len(matches) > 1:
        locations = ", ".join(
            str(path.relative_to(root)) for path in matches
        )

        raise RuntimeError(
            f"Task {task_id!r} appears more than once in the archive: "
            f"{locations}"
        )

    return matches[0] if matches else None


def iter_archived_tasks(archive_root):
    """Yield archived task directories in chronological path order."""
    root = Path(archive_root)

    if not root.is_dir():
        return

    for year_dir in sorted(root.iterdir()):
        if not year_dir.is_dir() or not YEAR_PATTERN.fullmatch(year_dir.name):
            continue

        for month_dir in sorted(year_dir.iterdir()):
            if (
                not month_dir.is_dir()
                or not MONTH_PATTERN.fullmatch(month_dir.name)
            ):
                continue

            for task_dir in sorted(month_dir.iterdir()):
                if task_dir.is_dir():
                    yield task_dir
