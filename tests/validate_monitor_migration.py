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
    monitor_by_pair = {(m["topic_id"], m["task_type_id"]): m for m in monitors_list}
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
            if task.get(field) is not None and task.get(field) != monitor.get(field):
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

    screening_monitor_ids = {
        monitor["monitor_id"]
        for monitor in monitors_list
        if monitor.get("topic_id") == "intialaiset-elokuvat"
        and monitor.get("task_type_id") == "screening-monitor"
    }
    if not screening_monitor_ids:
        errors.append("screening monitor is absent for intialaiset-elokuvat")

    screenings = list(screening_doc.get("screenings", {}).items())
    screening_ids = [record.get("screening_id") for _, record in screenings]
    if len(screening_ids) != len(set(screening_ids)):
        errors.append("screening_id values are not unique")
    for key, record in screenings:
        label = record.get("screening_id") or key
        # Older screening records predate the monitor_id field. The topic-specific
        # registry supplies their context; validate the identity when it is present.
        record_monitor_id = record.get("monitor_id")
        if record_monitor_id is not None and record_monitor_id not in screening_monitor_ids:
            errors.append(f"screening {label}: unknown or mismatched monitor_id {record_monitor_id!r}")
        if record.get("film_id") not in screening_doc.get("films", {}):
            errors.append(f"screening {label}: unknown film_id")
        if record.get("venue_id") not in screening_doc.get("venues", {}):
            errors.append(f"screening {label}: unknown venue_id")
        if record.get("hall_id") is not None and record.get("hall_id") not in screening_doc.get("halls", {}):
            errors.append(f"screening {label}: unknown hall_id")

    archive_root = args.archive_root.resolve()
    archived_completed = {}
    failed_tasks = 0
    metadata_count = 0
    no_report_count = 0
    for year_dir in sorted(archive_root.iterdir()):
        if not year_dir.is_dir() or not re.fullmatch(r"\d{4}", year_dir.name):
            continue
        for month_dir in sorted(year_dir.iterdir()):
            if not month_dir.is_dir() or not re.fullmatch(r"(0[1-9]|1[0-2])", month_dir.name):
                continue
            for task_dir in sorted(month_dir.iterdir()):
                if not task_dir.is_dir():
                    continue

                completed_marker = (task_dir / "task-completed").is_file()
                failed_marker = (task_dir / "task-failed").is_file()
                if completed_marker and failed_marker:
                    errors.append(f"{task_dir.relative_to(archive_root)}: both completion and failure markers exist")
                    continue
                if not completed_marker and not failed_marker:
                    errors.append(f"{task_dir.relative_to(archive_root)}: neither task-completed nor task-failed marker exists")
                    continue

                metadata_path = task_dir / "metadata.json"
                publication_path = task_dir / ".publication.json"
                failure_path = task_dir / ".failure.json"
                metadata = {}
                publication = {}
                if metadata_path.is_file():
                    try:
                        metadata = load(metadata_path)
                        metadata_count += 1
                    except Exception as exc:
                        errors.append(f"{metadata_path.relative_to(archive_root)}: invalid JSON: {exc}")
                        continue
                if publication_path.is_file():
                    try:
                        publication = load(publication_path)
                    except Exception as exc:
                        errors.append(f"{publication_path.relative_to(archive_root)}: invalid JSON: {exc}")
                        continue

                if failed_marker:
                    failed_tasks += 1
                    if not failure_path.is_file():
                        errors.append(f"{task_dir.relative_to(archive_root)}: task-failed marker has no .failure.json")
                        continue
                    try:
                        failure = load(failure_path)
                    except Exception as exc:
                        errors.append(f"{failure_path.relative_to(archive_root)}: invalid JSON: {exc}")
                        continue
                    failed_id = failure.get("task_id") or task_dir.name
                    if failed_id != task_dir.name:
                        errors.append(f"{failure_path.relative_to(archive_root)}: failed task_id does not match directory")
                    pair = (failure.get("topic_id"), failure.get("task_type_id"))
                    if pair not in monitor_by_pair:
                        errors.append(f"{failure_path.relative_to(archive_root)}: failed task has unknown topic/task type")
                    expected_id = failure.get("expected_task_id")
                    if expected_id and expected_id in history_by_id:
                        expected = history_by_id[expected_id]
                        if (expected.get("topic_id"), expected.get("task_type_id")) != pair:
                            errors.append(f"{failure_path.relative_to(archive_root)}: expected_task_id belongs to another monitor")
                    continue

                # A successful no-report task has no metadata.json by design;
                # its .publication.json carries the task/monitor identity.
                identity = dict(publication)
                identity.update(metadata)
                task_id = identity.get("task_id") or task_dir.name
                if task_id != task_dir.name:
                    errors.append(f"{task_dir.relative_to(archive_root)}: task_id does not match directory")
                if task_dir.name in archived_completed:
                    errors.append(f"archive: duplicate completed task_id {task_dir.name}")
                archived_completed[task_dir.name] = identity
                if (task_dir / "no-report").is_file():
                    no_report_count += 1
                    if not completed_marker:
                        errors.append(f"{task_dir.relative_to(archive_root)}: no-report is not marked completed")

                history_task = history_by_id.get(task_id)
                if history_task is None:
                    errors.append(f"completed archive task {task_id}: absent from completed-tasks.json")
                    continue
                for field in ("monitor_id", "topic_id", "task_type_id"):
                    if identity.get(field) != history_task.get(field):
                        errors.append(f"archive task {task_id}: {field} differs from completed history")
                check_task(identity, f"archive task {task_id}")

    for task_id, history_task in history_by_id.items():
        if task_id not in archived_completed:
            errors.append(f"completed task {task_id}: completed archive directory/identity missing")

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
    print(f"Completed archive task directories: {len(archived_completed)}")
    print(f"Archived metadata.json files: {metadata_count}")
    print(f"Archived no-report tasks: {no_report_count}")
    print(f"Archived failed task directories: {failed_tasks}")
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
