#!/usr/bin/env python3
"""Cross-check monitor identities in history, screenings, RSS feeds and archive."""
import argparse
import json
import re
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--publications-root", type=Path, required=True)
    args = parser.parse_args()
    errors = []

    monitors_list = load(ROOT / "tasks/monitors.json")["monitors"]
    monitors = {m["monitor_id"]: m for m in monitors_list}
    history = load(ROOT / "tasks/completed-tasks.json")
    history_by_id = {row.get("task_id"): row for row in history if row.get("task_id")}
    queue = load(ROOT / "tasks/task-queue.json")
    current = load(ROOT / "tasks/current-task.json")
    screening_doc = load(ROOT / "data/intialaiset-elokuvat/screenings.json")

    def check_task(task, label):
        monitor_id = task.get("monitor_id")
        if not isinstance(monitor_id, str) or monitor_id not in monitors:
            errors.append(f"{label}: unknown or missing monitor_id {monitor_id!r}")
            return
        monitor = monitors[monitor_id]
        for field in ("topic_id", "task_type_id"):
            if task.get(field) != monitor.get(field):
                errors.append(f"{label}: {field} does not match monitor {monitor_id}")
        if "profiles" in task and task.get("profiles") != monitor.get("profiles"):
            errors.append(f"{label}: profiles do not match monitor {monitor_id}")

    seen_tasks = set()
    for i, task in enumerate(history):
        task_id = task.get("task_id")
        if not task_id or task_id in seen_tasks:
            errors.append(f"completed history row {i}: missing or duplicate task_id")
        seen_tasks.add(task_id)
        check_task(task, f"completed history {task_id or i}")
    for i, task in enumerate(queue):
        check_task(task, f"queue row {i}")
    check_task(current, "current task")

    screening_monitor_id = "intialaiset-elokuvat_screening-monitor"
    screening_monitor = monitors.get(screening_monitor_id)
    if not screening_monitor or screening_monitor.get("topic_id") != "intialaiset-elokuvat" or screening_monitor.get("task_type_id") != "screening-monitor":
        errors.append("screening monitor is absent or has the wrong topic/task type")

    screenings = list(screening_doc.get("screenings", {}).items())
    screening_ids = [record.get("screening_id") for _, record in screenings]
    if len(screening_ids) != len(set(screening_ids)):
        errors.append("screening_id values are not unique")
    for key, record in screenings:
        label = record.get("screening_id") or key
        if record.get("monitor_id") != screening_monitor_id:
            errors.append(f"screening {label}: monitor_id mismatch")
        if record.get("film_id") not in screening_doc.get("films", {}):
            errors.append(f"screening {label}: unknown film_id")
        if record.get("venue_id") not in screening_doc.get("venues", {}):
            errors.append(f"screening {label}: unknown venue_id")
        if record.get("hall_id") is not None and record.get("hall_id") not in screening_doc.get("halls", {}):
            errors.append(f"screening {label}: unknown hall_id")

    archive_root = args.archive_root.resolve()
    archived = {}
    for year_dir in sorted(archive_root.iterdir()):
        if not year_dir.is_dir() or not re.fullmatch(r"\d{4}", year_dir.name):
            continue
        for month_dir in sorted(year_dir.iterdir()):
            if not month_dir.is_dir() or not re.fullmatch(r"(0[1-9]|1[0-2])", month_dir.name):
                continue
            for task_dir in sorted(month_dir.iterdir()):
                if not task_dir.is_dir():
                    continue
                metadata_path = task_dir / "metadata.json"
                if not metadata_path.is_file():
                    errors.append(f"{task_dir.relative_to(archive_root)}: metadata.json missing")
                    continue
                try:
                    metadata = load(metadata_path)
                except Exception as exc:
                    errors.append(f"{metadata_path.relative_to(archive_root)}: invalid JSON: {exc}")
                    continue
                task_id = metadata.get("task_id") or task_dir.name
                if task_id in archived:
                    errors.append(f"archive: duplicate task_id {task_id}")
                archived[task_id] = metadata
                if task_dir.name != task_id:
                    errors.append(f"{metadata_path.relative_to(archive_root)}: task_id does not match directory")

    for task_id, metadata in archived.items():
        history_task = history_by_id.get(task_id)
        if history_task is None:
            errors.append(f"archive task {task_id}: absent from completed-tasks.json")
            continue
        if metadata.get("monitor_id") != history_task.get("monitor_id"):
            errors.append(f"archive task {task_id}: monitor_id differs from completed history")
        if metadata.get("monitor_id") not in monitors:
            errors.append(f"archive task {task_id}: unknown or missing monitor_id")
        for field in ("topic_id", "task_type_id"):
            if field in metadata and metadata.get(field) != history_task.get(field):
                errors.append(f"archive task {task_id}: {field} differs from completed history")
    for task_id in history_by_id:
        if task_id not in archived:
            errors.append(f"completed task {task_id}: archive metadata missing")

    publications_root = args.publications_root.resolve()
    feed_index = load(publications_root / "feeds/index.json")
    feed_entries = feed_index.get("feeds", [])
    monitor_entries = {entry.get("monitor_id"): entry for entry in feed_entries if entry.get("monitor_id")}
    for monitor_id in monitors:
        entry = monitor_entries.get(monitor_id)
        if not entry:
            errors.append(f"feed index: monitor feed missing for {monitor_id}")
            continue
        feed_path = publications_root / "feeds" / entry["path"].removeprefix("feeds/")
        if not feed_path.is_file():
            errors.append(f"feed index: file missing for {monitor_id}: {entry['path']}")
            continue
        try:
            root = ET.parse(feed_path).getroot()
            category_values = {node.text for node in root.findall(".//category[@domain='monitor']")}
            if category_values and category_values != {monitor_id}:
                errors.append(f"feed {monitor_id}: contains another monitor category")
        except ET.ParseError as exc:
            errors.append(f"feed {monitor_id}: invalid XML: {exc}")

    print(f"Registered monitors: {len(monitors)}")
    print(f"Completed history records: {len(history)}")
    print(f"Archived task metadata files: {len(archived)}")
    print(f"Historical screenings: {len(screenings)}")
    print(f"Monitor-specific feed entries: {len(monitor_entries)}")
    print(f"Errors: {len(errors)}")
    for error in errors[:100]:
        print(f"ERROR: {error}")
    if len(errors) > 100:
        print(f"... and {len(errors) - 100} more errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
