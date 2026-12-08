import json
import os
import re
import shutil
import uuid
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET


WORKSPACE = Path(os.environ["GITHUB_WORKSPACE"])

INBOX = WORKSPACE
CORE = WORKSPACE / "aiheseurain"
ARCHIVE = WORKSPACE / "aiheseurain-archive"
PUBLICATIONS = WORKSPACE / "aiheseurain-publications"

IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")


def validate_identifier(value, name):
    if not isinstance(value, str) or not IDENTIFIER_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid {name}: {value!r}")


def read_task(task_id):
    task_file = CORE / "tasks" / "current-task.json"

    with task_file.open(encoding="utf-8") as file:
        task = json.load(file)

    if task.get("task_id") != task_id:
        raise ValueError(
            f"Task ID mismatch: inbox={task_id}, "
            f"current_task={task.get('task_id')}"
        )

    topic_id = task["topic_id"]
    task_type_id = task["task_type_id"]

    validate_identifier(topic_id, "topic_id")
    validate_identifier(task_type_id, "task_type_id")

    return topic_id, task_type_id


def get_publication_metadata(task_dir, archive_dir, task_id,
                             topic_id, task_type_id):
    metadata_file = archive_dir / ".publication.json"

    if archive_dir.exists():
        if not metadata_file.is_file():
            raise RuntimeError(
                f"Archive exists without publication metadata: {task_id}"
            )

        with metadata_file.open(encoding="utf-8") as file:
            metadata = json.load(file)

        if (
            metadata["task_id"] != task_id
            or metadata["topic_id"] != topic_id
            or metadata["task_type_id"] != task_type_id
        ):
            raise RuntimeError("Archive metadata does not match current task.")

        return metadata

    # Generate publication metadata once.
    now = datetime.now(ZoneInfo("Europe/Helsinki"))

    metadata = {
        "task_id": task_id,
        "topic_id": topic_id,
        "task_type_id": task_type_id,
        "guid": str(uuid.uuid4()),
        "pubDate": format_datetime(now),
    }

    # Archive the complete original delivery.
    shutil.copytree(task_dir, archive_dir)

    with metadata_file.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)
        file.write("\n")

    return metadata


def prepare_rss_item(item_file, metadata):
    item_text = item_file.read_text(encoding="utf-8-sig").strip()

    item = ET.fromstring(item_text)

    if item.tag != "item":
        raise ValueError("item.xml must contain an RSS item element.")

    if item.find("guid") is not None:
        raise ValueError("Incoming item must not contain a guid.")

    if item.find("pubDate") is not None:
        raise ValueError("Incoming item must not contain a pubDate.")

    # Remove an optional XML declaration.
    item_text = re.sub(
        r"^\s*<\?xml[^?]*\?>",
        "",
        item_text,
        count=1
    ).strip()

    # Add publication metadata without reserializing the original XML.
    closing_item = re.search(
        r"</item\s*>",
        item_text,
        re.IGNORECASE
    )

    if closing_item is None:
        raise ValueError("Could not find closing item element.")

    publication_fields = (
        f"\n<guid isPermaLink=\"false\">{metadata['guid']}</guid>"
        f"\n<pubDate>{metadata['pubDate']}</pubDate>\n"
    )

    item_text = (
        item_text[:closing_item.start()]
        + publication_fields
        + item_text[closing_item.start():]
    )

    # Validate the resulting item.
    ET.fromstring(item_text)

    return item_text


def publish_item(item_text, feed_file, guid):
    if not feed_file.is_file():
        raise FileNotFoundError(
            f"Destination feed does not exist: {feed_file}"
        )

    feed_text = feed_file.read_text(encoding="utf-8-sig")
    feed_root = ET.fromstring(feed_text)

    if feed_root.tag != "rss":
        raise ValueError("Destination is not an RSS document.")

    channel = feed_root.find("channel")

    if channel is None:
        raise ValueError("RSS document has no channel element.")

    # Check whether this delivery has already been published.
    for existing in channel.findall("item"):
        existing_guid = existing.findtext("guid")

        if existing_guid == guid:
            print(f"Item already published: {guid}")
            return

    # Insert the new item without reserializing the existing feed.
    closing_channel = re.search(
        r"</channel\s*>",
        feed_text,
        re.IGNORECASE
    )

    if closing_channel is None:
        raise ValueError("Could not find closing channel element.")

    updated_feed = (
        feed_text[:closing_channel.start()]
        + "\n"
        + item_text
        + "\n"
        + feed_text[closing_channel.start():]
    )

    # Validate the complete feed before writing it.
    ET.fromstring(updated_feed)

    feed_file.write_text(updated_feed, encoding="utf-8")

    print(f"Published item: {guid}")


def main():
    # Find ready markers directly inside task directories.
    ready_files = list(INBOX.glob("*/task-completed"))

    if not ready_files:
        print("No ready marker found.")
        return

    if len(ready_files) != 1:
        raise RuntimeError(
            f"Expected one ready marker, found {len(ready_files)}."
        )

    task_dir = ready_files[0].parent
    task_id = task_dir.name

    validate_identifier(task_id, "task_id")

    item_file = task_dir / "item.xml"

    if not item_file.is_file():
        raise FileNotFoundError(item_file)

    # Read the active task configuration.
    topic_id, task_type_id = read_task(task_id)

    # Determine archive and publication destinations.
    archive_dir = ARCHIVE / task_id

    feed_file = (
        PUBLICATIONS
        / "feeds"
        / topic_id
        / f"{task_type_id}.xml"
    )

    # Generate or reuse stable publication metadata.
    metadata = get_publication_metadata(
        task_dir,
        archive_dir,
        task_id,
        topic_id,
        task_type_id
    )

    # Prepare and publish the RSS item.
    item_text = prepare_rss_item(item_file, metadata)

    publish_item(
        item_text,
        feed_file,
        metadata["guid"]
    )

    # Remove the delivery only after successful processing.
    shutil.rmtree(task_dir)

    print(f"Processed delivery: {task_id}")

    # Export information for the workflow commit steps.
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        output.write(f"task_id={task_id}\n")
        output.write(f"topic_id={topic_id}\n")
        output.write(f"task_type_id={task_type_id}\n")


if __name__ == "__main__":
    main()

