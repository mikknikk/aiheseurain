import json
import os
import re
import shutil
import uuid
from datetime import datetime
from email.utils import format_datetime
from html.entities import html5
from pathlib import Path
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET


WORKSPACE = Path(os.environ["GITHUB_WORKSPACE"])

INBOX = WORKSPACE
CORE = WORKSPACE / "aiheseurain"
ARCHIVE = WORKSPACE / "aiheseurain-archive"
PUBLICATIONS = WORKSPACE / "aiheseurain-publications"

TIMEZONE = ZoneInfo("Europe/Helsinki")

IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")
TASK_ID_PATTERN = re.compile(r"^[A-Za-z0-9._+-]+$")

CONTENT_NAMESPACE = "http://purl.org/rss/1.0/modules/content/"

ET.register_namespace("content", CONTENT_NAMESPACE)


def validate_identifier(value, name):
    if not isinstance(value, str) or not IDENTIFIER_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid {name}: {value!r}")


def validate_task_id(value):
    if not isinstance(value, str) or not TASK_ID_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid task_id: {value!r}")


def load_json(path):
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def read_completed_task(task_id):
    history_file = CORE / "tasks" / "completed-tasks.json"

    if not history_file.is_file():
        return None

    history = load_json(history_file)

    if not isinstance(history, list):
        raise ValueError("completed-tasks.json must contain a JSON array.")

    matches = [
        task for task in history
        if isinstance(task, dict) and task.get("task_id") == task_id
    ]

    if len(matches) > 1:
        raise ValueError(
            f"Task appears more than once in completed history: {task_id}"
        )

    return matches[0] if matches else None


def read_active_task(task_id):
    task_file = CORE / "tasks" / "current-task.json"
    task = load_json(task_file)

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

        metadata = load_json(metadata_file)

        if (
            metadata["task_id"] != task_id
            or metadata["topic_id"] != topic_id
            or metadata["task_type_id"] != task_type_id
        ):
            raise RuntimeError(
                "Archive metadata does not match the delivery."
            )

        return metadata

    now = datetime.now(TIMEZONE)

    metadata = {
        "task_id": task_id,
        "topic_id": topic_id,
        "task_type_id": task_type_id,
        "guid": str(uuid.uuid4()),
        "pubDate": format_datetime(now),
    }

    shutil.copytree(task_dir, archive_dir)

    with metadata_file.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)
        file.write("\n")

    return metadata


XML_PREDEFINED_ENTITIES = frozenset({"amp", "lt", "gt", "apos", "quot"})
HTML_ENTITY_PATTERN = re.compile(r"&([A-Za-z][A-Za-z0-9]+);")
CDATA_PATTERN = re.compile(r"(<!\[CDATA\[.*?\]\]>)", re.DOTALL)


def normalize_html_entities(xml_text):
    """Convert known HTML named entities to numeric XML character references."""

    def replace_entity(match):
        name = match.group(1)

        if name in XML_PREDEFINED_ENTITIES:
            return match.group(0)

        value = html5.get(f"{name};")

        if value is None:
            # Leave unknown entities untouched so the XML parser reports them.
            return match.group(0)

        return "".join(f"&#{ord(character)};" for character in value)

    # CDATA sections are plain text from the XML parser's perspective.
    # Do not rewrite entity-looking strings inside them.
    parts = CDATA_PATTERN.split(xml_text)

    for index, part in enumerate(parts):
        if not part.startswith("<![CDATA["):
            parts[index] = HTML_ENTITY_PATTERN.sub(replace_entity, part)

    return "".join(parts)


def parse_rss_item(item_file):
    item_text = item_file.read_text(encoding="utf-8-sig").strip()
    item_text = normalize_html_entities(item_text)

    # The namespace declaration is needed here only for parsing the item.
    wrapped_content = (
        f'<item xmlns:content="{CONTENT_NAMESPACE}">'
        + item_text
        + '</item>'
    )

    try:
        return ET.fromstring(wrapped_content)
    except ET.ParseError as error:
        raise ValueError(
            f"Invalid XML in {item_file}: {error}. "
            "Use XML entities (for example &#160; instead of &nbsp;)."
        ) from error


def prepare_rss_item(item, metadata):
    guid = ET.SubElement(item, "guid", {"isPermaLink": "false"})
    guid.text = metadata["guid"]

    pub_date = ET.SubElement(item, "pubDate")
    pub_date.text = metadata["pubDate"]

    item_text = ET.tostring(item, encoding="unicode")

    # The content namespace will be declared on the RSS root element instead.
    item_text = re.sub(
        rf'\s+xmlns:content="{re.escape(CONTENT_NAMESPACE)}"',
        "",
        item_text,
        count=1
    )

    return item_text


def ensure_content_namespace(feed_text):
    """Declare the content namespace on the RSS root element."""

    rss_tag_match = re.search(
        r"<rss\b[^>]*>",
        feed_text,
        re.IGNORECASE
    )

    if rss_tag_match is None:
        raise ValueError("Could not find RSS root element.")

    rss_tag = rss_tag_match.group(0)

    if re.search(r'\bxmlns:content\s*=', rss_tag):
        return feed_text

    updated_rss_tag = rss_tag[:-1] + (
        f' xmlns:content="{CONTENT_NAMESPACE}">'
    )

    return (
        feed_text[:rss_tag_match.start()]
        + updated_rss_tag
        + feed_text[rss_tag_match.end():]
    )


def publish_item(item_text, feed_file, guid):
    if not feed_file.is_file():
        raise FileNotFoundError(
            f"Destination feed does not exist: {feed_file}"
        )

    feed_text = feed_file.read_text(encoding="utf-8-sig")

    # Declare the content namespace on the RSS root, not on individual items.
    feed_text = ensure_content_namespace(feed_text)

    feed_root = ET.fromstring(feed_text)

    if feed_root.tag != "rss":
        raise ValueError("Destination is not an RSS document.")

    channel = feed_root.find("channel")

    if channel is None:
        raise ValueError("RSS document has no channel element.")

    for existing in channel.findall("item"):
        existing_guid = existing.findtext("guid")

        if existing_guid == guid:
            print(f"Item already published: {guid}")
            return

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

    # Validate the complete RSS document before writing it.
    ET.fromstring(updated_feed)

    feed_file.write_text(updated_feed, encoding="utf-8")

    print(f"Published item: {guid}")


def main():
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

    validate_task_id(task_id)

    item_file = task_dir / "item.xml"
    no_report_file = task_dir / "no-report"

    has_item = item_file.is_file()
    has_no_report = no_report_file.is_file()

    if has_item == has_no_report:
        raise ValueError(
            f"Delivery must contain exactly one of item.xml or "
            f"no-report: {task_id}"
        )

    archive_dir = ARCHIVE / task_id

    completed_task = read_completed_task(task_id)

    if completed_task is not None:
        topic_id = completed_task["topic_id"]
        task_type_id = completed_task["task_type_id"]

        validate_identifier(topic_id, "topic_id")
        validate_identifier(task_type_id, "task_type_id")

        print(f"Task already completed: {task_id}")

    else:
        topic_id, task_type_id = read_active_task(task_id)

    feed_file = (
        PUBLICATIONS
        / "feeds"
        / topic_id
        / f"{task_type_id}.xml"
    )

    # Parse and validate the report before creating or changing its archive copy.
    parsed_item = parse_rss_item(item_file) if has_item else None

    metadata = get_publication_metadata(
        task_dir,
        archive_dir,
        task_id,
        topic_id,
        task_type_id
    )

    if (
        metadata["topic_id"] != topic_id
        or metadata["task_type_id"] != task_type_id
    ):
        raise RuntimeError(
            "Publication metadata does not match the task configuration."
        )

    if has_item:
        # Keep the archive copy in sync when a failed delivery is corrected and retried.
        shutil.copy2(item_file, archive_dir / "item.xml")

        item_text = prepare_rss_item(parsed_item, metadata)

        publish_item(
            item_text,
            feed_file,
            metadata["guid"]
        )
    else:
        print(
            f"No report for task; skipping RSS publication: {task_id}"
        )

    shutil.rmtree(task_dir)

    print(f"Processed delivery: {task_id}")

    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        output.write(f"task_id={task_id}\n")
        output.write(f"topic_id={topic_id}\n")
        output.write(f"task_type_id={task_type_id}\n")


if __name__ == "__main__":
    main()
