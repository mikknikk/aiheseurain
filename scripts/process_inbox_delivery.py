import json
import os
import re
import shutil
import subprocess
import uuid
from datetime import datetime, timedelta
from email.utils import format_datetime
from html.entities import html5
from pathlib import Path
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET

from archive import find_archived_task, path_for_timestamp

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


def read_current_task():
    task = load_json(CORE / "tasks" / "current-task.json")

    if not isinstance(task, dict):
        raise ValueError("current-task.json must contain a JSON object.")

    task_id = task.get("task_id")
    validate_task_id(task_id)

    topic_id = task.get("topic_id")
    task_type_id = task.get("task_type_id")

    validate_identifier(topic_id, "topic_id")
    validate_identifier(task_type_id, "task_type_id")

    return task_id, topic_id, task_type_id, task


def monitor_id_for(task):
    """Legacy snapshots retain their original task ID."""
    return task.get("monitor_id") or "_".join([task["topic_id"], task["task_type_id"], *task.get("profiles", [])])


def validate_active_task_snapshot(active_task, delivery_task):
    """A delivery for the active task must retain its exact monitor identity."""
    for field in ("topic_id", "task_type_id"):
        if delivery_task.get(field) != active_task.get(field):
            raise ValueError(f"Delivery .task.json {field} does not match current task.")

    if monitor_id_for(delivery_task) not in (monitor_id_for(active_task), f"{active_task['topic_id']}-{active_task['task_type_id']}"):
        raise ValueError("Delivery .task.json monitor_id does not match current task.")

    if delivery_task.get("period_start") != active_task.get("period_start"):
        raise ValueError("Delivery .task.json period_start does not match current task.")

    if (delivery_task.get("profiles") or []) != (active_task.get("profiles") or []):
        raise ValueError("Delivery .task.json profiles do not match current task.")


def read_delivery_task(task_dir):
    """Load and validate the task snapshot supplied with an inbox delivery."""
    snapshot_file = task_dir / ".task.json"

    if not snapshot_file.is_file():
        raise FileNotFoundError(f"Required task snapshot not found: {snapshot_file}")

    task = load_json(snapshot_file)

    if not isinstance(task, dict):
        raise ValueError(".task.json must contain a JSON object.")

    task_id = task.get("task_id")
    validate_task_id(task_id)

    if task_id != task_dir.name:
        raise ValueError(
            f"Inbox folder/task snapshot mismatch: folder={task_dir.name}, "
            f".task.json task_id={task_id}"
        )

    validate_identifier(task.get("topic_id"), "topic_id")
    validate_identifier(task.get("task_type_id"), "task_type_id")

    validate_identifier(monitor_id_for(task), "monitor_id")
    return task


def read_completed_task(task_id):
    history_file = CORE / "tasks" / "completed-tasks.json"

    if not history_file.is_file():
        return None

    history = load_json(history_file)

    if not isinstance(history, list):
        raise ValueError("completed-tasks.json must contain a JSON array.")

    matches = [
        entry for entry in history
        if isinstance(entry, dict) and entry.get("task_id") == task_id
    ]

    if len(matches) > 1:
        raise ValueError(
            f"Task appears more than once in completed history: {task_id}"
        )

    return matches[0] if matches else None


def read_active_task(task_id):
    active_id, topic_id, task_type_id, task = read_current_task()

    if active_id != task_id:
        raise ValueError(
            f"Task ID mismatch: inbox={task_id}, current_task={active_id}"
        )

    return topic_id, task_type_id, task


def validate_task_metadata(
    task_dir, task_type_id, active_task=None, task_id=None
):
    metadata_file = task_dir / "metadata.json"

    if not metadata_file.is_file():
        raise FileNotFoundError(
            f"Required task metadata not found: {metadata_file}"
        )

    metadata = load_json(metadata_file)

    if not isinstance(metadata, dict):
        raise ValueError("metadata.json must contain a JSON object.")

    # The inbox directory name is the sole source of task_id. Producer
    # metadata is not required to contain a task_id field.

    if task_type_id == "news-report":
        parsed = {}

        for field in ("period_start", "period_end"):
            value = metadata.get(field)

            if not isinstance(value, str):
                raise ValueError(
                    f"metadata.json must contain {field} as an ISO 8601 string."
                )

            try:
                parsed_value = datetime.fromisoformat(value)
            except ValueError as error:
                raise ValueError(
                    f"Invalid ISO 8601 {field} in metadata.json: {value}"
                ) from error

            if parsed_value.tzinfo is None:
                raise ValueError(
                    f"metadata.json {field} must include timezone information."
                )

            parsed[field] = parsed_value

        if parsed["period_end"] < parsed["period_start"]:
            raise ValueError(
                "metadata.json period_end must not precede period_start."
            )

        if active_task is not None:
            active_start = active_task.get("period_start")

            if not isinstance(active_start, str):
                raise ValueError(
                    "The delivery task snapshot has no valid period_start."
                )

            try:
                expected_start = datetime.fromisoformat(active_start)
            except ValueError as error:
                raise ValueError(
                    f"Invalid task snapshot period_start: {active_start}"
                ) from error

            if expected_start.tzinfo is None:
                raise ValueError(
                    "The task snapshot period_start must include timezone information."
                )

            if parsed["period_start"] != expected_start:
                raise ValueError(
                    "metadata.json period_start does not match .task.json period_start."
                )

    return metadata


def write_outputs(
    task_id,
    topic_id,
    task_type_id,
    publish_item,
    advance_queue,
    archive_path=None,
    task_failed=False
):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"task_id={task_id}\n")
        output.write(f"topic_id={topic_id}\n")
        output.write(f"task_type_id={task_type_id}\n")
        output.write(f"publish_item={'true' if publish_item else 'false'}\n")
        output.write(f"advance_queue={'true' if advance_queue else 'false'}\n")
        output.write(f"task_failed={'true' if task_failed else 'false'}\n")

        if archive_path is not None:
            output.write(f"archive_path={archive_path}\n")


def recover_archived_current_task():
    """Finish queue/inbox cleanup when the active task is already archived."""
    task_id, topic_id, task_type_id, active_task = read_current_task()

    archive_dir = find_archived_task(ARCHIVE, task_id)

    if archive_dir is None:
        return False

    marker = archive_dir / "task-completed"

    if not marker.is_file():
        return False

    # The marker is the durable proof that publication/archive processing
    # reached its completion point. Metadata still has to identify this task.
    archived_metadata = validate_task_metadata(
        archive_dir,
        task_type_id
    )

    if archived_metadata.get("topic_id") not in (None, topic_id):
        raise RuntimeError(
            "Archived metadata topic_id does not match current-task.json."
        )

    if archived_metadata.get("task_type_id") not in (None, task_type_id):
        raise RuntimeError(
            "Archived metadata task_type_id does not match current-task.json."
        )

    if archived_metadata.get("monitor_id") not in (None, monitor_id_for(active_task), f"{active_task['topic_id']}-{active_task['task_type_id']}"):
        raise RuntimeError(
            "Archived metadata monitor_id does not match current-task.json."
        )

    publication_file = archive_dir / ".publication.json"

    if not publication_file.is_file():
        raise FileNotFoundError(
            f"Archived completed task has no .publication.json: {task_id}"
        )

    publication = load_json(publication_file)

    expected = {
        "task_id": task_id,
        "topic_id": topic_id,
        "task_type_id": task_type_id,
    }

    for key, value in expected.items():
        if publication.get(key) != value:
            raise RuntimeError(
                f"Archived publication metadata {key} does not match current task."
            )

    if publication.get("monitor_id") not in (None, monitor_id_for(active_task), f"{active_task['topic_id']}-{active_task['task_type_id']}"):
        raise RuntimeError(
            "Archived publication metadata monitor_id does not match current task."
        )

    archived_task = read_delivery_task(archive_dir)
    archived_topic_id = archived_task["topic_id"]
    archived_task_type_id = archived_task["task_type_id"]
    validate_active_task_snapshot(active_task, archived_task)

    if archived_metadata.get("topic_id") not in (None, archived_topic_id):
        raise RuntimeError("Archived metadata topic_id does not match .task.json.")

    if archived_metadata.get("task_type_id") not in (None, archived_task_type_id):
        raise RuntimeError("Archived metadata task_type_id does not match .task.json.")

    archived_item = archive_dir / "item.xml"
    archived_no_report = archive_dir / "no-report"

    if archived_item.is_file() == archived_no_report.is_file():
        raise RuntimeError(
            f"Archived task must contain exactly one of item.xml or no-report: {task_id}"
        )

    if archived_item.is_file():
        feed_file = (
            PUBLICATIONS
            / "feeds"
            / archived_topic_id
            / f"{archived_task_type_id}.xml"
        )

        feed_root, _ = validate_destination_feed(feed_file)
        channel = feed_root.find("channel")
        guid = publication.get("guid")

        if not isinstance(guid, str) or not any(
            item.findtext("guid") == guid
            for item in channel.findall("item")
        ):
            # A completion marker alone is insufficient if the RSS item
            # is missing. Continue with normal delivery processing.
            return False

    inbox_dir = INBOX / task_id

    if inbox_dir.exists():
        shutil.rmtree(inbox_dir)
        print(f"Removed stale inbox delivery for archived task: {task_id}")

    print(f"Recovered already archived task; skipping publication: {task_id}")

    write_outputs(
        task_id,
        archived_topic_id,
        archived_task_type_id,
        False,
        True,
        archive_dir.relative_to(ARCHIVE).as_posix()
    )

    return True


HTML_ENTITY_PATTERN = re.compile(r"&([A-Za-z][A-Za-z0-9]+);")
CDATA_PATTERN = re.compile(r"(<!\[CDATA\[.*?\]\]>)", re.DOTALL)
XML_PREDEFINED_ENTITIES = frozenset({"amp", "lt", "gt", "apos", "quot"})
UNESCAPED_AMPERSAND_PATTERN = re.compile(
    r"&(?!#(?:[0-9]+|[xX][0-9A-Fa-f]+);|(?:amp|lt|gt|apos|quot);)"
)


def normalize_html_entities(xml_text):
    def replace_entity(match):
        name = match.group(1)

        if name in XML_PREDEFINED_ENTITIES:
            return match.group(0)

        value = html5.get(f"{name};")

        if value is None:
            return match.group(0)

        return "".join(f"&#{ord(character)};" for character in value)

    parts = CDATA_PATTERN.split(xml_text)

    for index, part in enumerate(parts):
        if not part.startswith("<![CDATA["):
            # Convert recognized HTML entities first, then escape any remaining
            # ampersands that are not valid XML entity or numeric references.
            # This repairs common producer mistakes such as "Q&A" and URLs
            # containing query-string separators without altering CDATA.
            part = HTML_ENTITY_PATTERN.sub(replace_entity, part)
            parts[index] = UNESCAPED_AMPERSAND_PATTERN.sub("&amp;", part)

    return "".join(parts)


def trim_item_wrapper(item_text):
    """Remove optional outer item tags independently before adding our wrapper."""
    item_text = item_text.strip()
    # Match the tag name exactly; quoted attribute values may contain ">".
    opening = re.match(r"""<item(?=[\s>])(?:[^>"']|"[^"]*"|'[^']*')*>""", item_text)
    if opening and not opening.group(0).endswith("/>"):
        item_text = item_text[opening.end():].lstrip()

    item_text = re.sub(r"</item\s*>\s*$", "", item_text, count=1)
    return item_text.strip()


def parse_rss_item(item_file):
    item_text = normalize_html_entities(
        trim_item_wrapper(item_file.read_text(encoding="utf-8-sig"))
    )

    wrapped = (
        f'<item xmlns:content="{CONTENT_NAMESPACE}">'
        f"{item_text}"
        f"</item>"
    )

    try:
        return ET.fromstring(wrapped)
    except ET.ParseError as error:
        location = (
            f" (line {error.position[0]}, column {error.position[1]})"
            if getattr(error, "position", None)
            else ""
        )

        raise ValueError(
            f"Invalid XML in {item_file}{location}: {error}. "
            "Use XML entities (for example &#160; instead of &nbsp;)."
        ) from error


def ensure_content_namespace(feed_text):
    match = re.search(r"<rss\b[^>]*>", feed_text, re.IGNORECASE)

    if match is None:
        raise ValueError("Could not find RSS root element.")

    tag = match.group(0)

    if re.search(r"\bxmlns:content\s*=", tag):
        return feed_text

    updated = tag[:-1] + f' xmlns:content="{CONTENT_NAMESPACE}">'

    return (
        feed_text[:match.start()]
        + updated
        + feed_text[match.end():]
    )


def validate_rss_document(feed_text, feed_file):
    feed_text = ensure_content_namespace(feed_text)

    try:
        root = ET.fromstring(feed_text)
    except ET.ParseError as error:
        location = (
            f" (line {error.position[0]}, column {error.position[1]})"
            if getattr(error, "position", None)
            else ""
        )

        raise ValueError(
            f"Invalid XML in {feed_file}{location}: {error}"
        ) from error

    if root.tag != "rss" or root.get("version") != "2.0":
        raise ValueError(
            f"Invalid RSS document in {feed_file}: "
            "expected an RSS 2.0 root element."
        )

    channels = root.findall("channel")

    if len(channels) != 1:
        raise ValueError(
            f"Invalid RSS document in {feed_file}: "
            "expected exactly one <channel>."
        )

    channel = channels[0]

    for name in ("title", "link", "description"):
        element = channel.find(name)

        if element is None or not (element.text or "").strip():
            raise ValueError(
                f"Invalid RSS document in {feed_file}: "
                f"channel requires non-empty <{name}>."
            )

    return root, feed_text


def validate_destination_feed(feed_file):
    if not feed_file.is_file():
        raise FileNotFoundError(
            f"Destination feed does not exist: {feed_file}"
        )

    return validate_rss_document(
        feed_file.read_text(encoding="utf-8-sig"),
        feed_file
    )


def normalize_content_encoded(item):
    """
    Convert literal HTML child elements in content:encoded into text.

    Existing entity-escaped HTML and CDATA content are already text and
    therefore remain unchanged. Literal child elements are serialized as
    HTML/XML markup and moved into the element's text node. The outer RSS
    serializer then escapes that text exactly once for XML.
    """
    content = item.find(f"{{{CONTENT_NAMESPACE}}}encoded")

    if content is None or len(content) == 0:
        return

    parts = []

    if content.text:
        parts.append(content.text)

    for child in list(content):
        tail = child.tail

        # ElementTree includes an element's tail in tostring(). Temporarily
        # remove it so it can be appended separately and only once.
        child.tail = None

        parts.append(
            ET.tostring(
                child,
                encoding="unicode",
                method="xml"
            )
        )

        if tail:
            parts.append(tail)

        content.remove(child)

    content.text = "".join(parts)


def prepare_rss_item(item, metadata):
    # Normalize HTML before adding publication metadata and serializing.
    normalize_content_encoded(item)

    guid = ET.SubElement(
        item,
        "guid",
        {"isPermaLink": "false"}
    )
    guid.text = metadata["guid"]

    pub_date = ET.SubElement(item, "pubDate")
    pub_date.text = metadata["pubDate"]

    item_text = ET.tostring(item, encoding="unicode")

    return re.sub(
        rf'\s+xmlns:content="{re.escape(CONTENT_NAMESPACE)}"',
        "",
        item_text,
        count=1
    )


def publish_item(item_text, feed_file, guid):
    feed_root, feed_text = validate_destination_feed(feed_file)
    channel = feed_root.find("channel")

    if any(
        item.findtext("guid") == guid
        for item in channel.findall("item")
    ):
        print(f"Item already published: {guid}")
        return

    closing = re.search(
        r"</channel\s*>",
        feed_text,
        re.IGNORECASE
    )

    if closing is None:
        raise ValueError("Could not find closing channel element.")

    updated = (
        feed_text[:closing.start()]
        + "\n"
        + item_text
        + "\n"
        + feed_text[closing.start():]
    )

    validate_rss_document(updated, feed_file)
    feed_file.write_text(updated, encoding="utf-8")

    print(f"Published item: {guid}")


def get_publication_metadata(
    task_dir,
    archive_dir,
    task_id,
    topic_id,
    task_type_id,
    publication_time=None,
    monitor_id=None
):
    metadata_file = archive_dir / ".publication.json"

    if archive_dir.exists() and metadata_file.is_file():
        metadata = load_json(metadata_file)

        if (
            metadata.get("task_id") != task_id
            or metadata.get("topic_id") != topic_id
            or metadata.get("task_type_id") != task_type_id
        ):
            raise RuntimeError("Archive metadata does not match the delivery.")

        if metadata.get("monitor_id") not in (None, monitor_id):
            raise RuntimeError("Archive monitor_id does not match the delivery.")
        return metadata

    if archive_dir.exists():
        failed_attempt = (
            (archive_dir / "task-failed").is_file()
            or (archive_dir / ".failure.json").is_file()
        )
        if not failed_attempt or (archive_dir / "task-completed").is_file():
            raise RuntimeError(
                f"Archive exists without publication metadata and is not a "
                f"retryable failed delivery: {task_id}"
            )
        print(f"Starting a new publication record for failed delivery retry: {task_id}")

    now = publication_time or datetime.now(TIMEZONE)

    metadata = {
        "task_id": task_id,
        "monitor_id": monitor_id,
        "topic_id": topic_id,
        "task_type_id": task_type_id,
        "guid": str(uuid.uuid4()),
        "pubDate": format_datetime(now),
    }

    archive_dir.parent.mkdir(parents=True, exist_ok=True)
    if archive_dir.exists():
        shutil.copytree(task_dir, archive_dir, dirs_exist_ok=True)
    else:
        shutil.copytree(task_dir, archive_dir)

    # The inbox marker is not an archive completion marker. Keep it out of
    # the archive until RSS publication (or successful no-report handling)
    # has completed and the workflow is ready to persist that state.
    archived_marker = archive_dir / "task-completed"

    if archived_marker.exists():
        archived_marker.unlink()

    with (archive_dir / ".publication.json").open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)
        file.write("\n")

    return metadata


def recover_stale_completed_inbox():
    """Clean an inbox copy left behind after queue state was already committed."""
    current_task_id, _, _, _ = read_current_task()
    ready_files = list(INBOX.glob("*/task-completed")) + list(INBOX.glob("*/task-failed"))
    stale = []

    for ready_file in ready_files:
        task_id = ready_file.parent.name

        if (
            not TASK_ID_PATTERN.fullmatch(task_id)
            or task_id == current_task_id
        ):
            continue

        archived_dir = find_archived_task(ARCHIVE, task_id)

        if (
            archived_dir is not None
            and (archived_dir / "task-completed").is_file()
            and read_completed_task(task_id) is not None
        ):
            stale.append(ready_file.parent)

    # Clean one already-archived stale copy per workflow run. Other
    # stale copies remain for subsequent runs; they must not block processing.
    if not stale:
        return False

    task_dir = stale[0]
    task_id = task_dir.name

    archive_dir = find_archived_task(ARCHIVE, task_id)

    if archive_dir is None:
        raise FileNotFoundError(f"Archived task not found: {task_id}")

    metadata = load_json(archive_dir / "metadata.json")
    topic_id = metadata.get("topic_id")
    task_type_id = metadata.get("task_type_id")

    # Some producer metadata files omit these fields; use publication metadata
    # as the authoritative task identity in that case.
    publication = load_json(
        archive_dir / ".publication.json"
    )

    if publication.get("task_id") != task_id:
        raise RuntimeError(
            f"Archived publication task_id does not match: {task_id}"
        )

    topic_id = topic_id or publication.get("topic_id")
    task_type_id = task_type_id or publication.get("task_type_id")

    validate_identifier(topic_id, "topic_id")
    validate_identifier(task_type_id, "task_type_id")

    for field, expected in (
        ("topic_id", topic_id),
        ("task_type_id", task_type_id)
    ):
        if publication.get(field) != expected:
            raise RuntimeError(
                f"Archived publication {field} does not match: {task_id}"
            )

    completed_entry = read_completed_task(task_id)

    if (
        completed_entry.get("topic_id") != topic_id
        or completed_entry.get("task_type_id") != task_type_id
    ):
        raise RuntimeError(
            f"Completed history does not match archived task: {task_id}"
        )

    shutil.rmtree(task_dir)

    print(
        f"Removed stale inbox copy for already-advanced task: {task_id}"
    )

    write_outputs(
        task_id,
        topic_id,
        task_type_id,
        False,
        False,
        archive_dir.relative_to(ARCHIVE).as_posix()
    )

    return True




def inbox_timeout_minutes():
    config_file = CORE / "config" / "inbox.json"
    if not config_file.is_file():
        return 60
    config = load_json(config_file)
    minutes = config.get("incomplete_delivery_timeout_minutes", 60)
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 1:
        raise ValueError("config/inbox.json incomplete_delivery_timeout_minutes must be a positive integer.")
    return minutes


def inbox_folder_created_at(task_id):
    """Read the first Git commit that introduced this inbox task directory."""
    result = subprocess.run(
        ["git", "log", "--diff-filter=A", "--format=%cI", "--reverse", "--", task_id],
        cwd=INBOX, check=True, capture_output=True, text=True,
    )
    timestamps = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not timestamps:
        raise RuntimeError(f"Could not determine creation time from inbox Git history: {task_id}")
    created_at = datetime.fromisoformat(timestamps[0])
    if created_at.tzinfo is None:
        raise ValueError(f"Inbox creation timestamp has no timezone: {task_id}")
    return created_at.astimezone(TIMEZONE)


def reject_expired_incomplete_delivery(current_task_id):
    """Reject an incomplete current delivery after its configured age."""
    task_dir = INBOX / current_task_id
    if not task_dir.is_dir():
        return False
    if (task_dir / "task-completed").exists() or (task_dir / "task-failed").exists():
        return False
    if not (task_dir / ".task.json").is_file():
        return False

    created_at = inbox_folder_created_at(current_task_id)
    age_minutes = (datetime.now(TIMEZONE) - created_at).total_seconds() / 60
    timeout_minutes = inbox_timeout_minutes()
    if age_minutes < timeout_minutes:
        print(f"Incomplete delivery is not expired: {current_task_id} ({age_minutes:.1f}/{timeout_minutes} minutes).")
        return False

    reason = (
        f"Incomplete delivery automatically rejected after {timeout_minutes} minutes "
        f"(folder created at {created_at.isoformat(timespec='seconds')}). "
        "The task remains current and can be retried by the next producer run."
    )
    print(f"Rejecting expired incomplete delivery: {current_task_id}")
    archive_failed_delivery(task_dir, current_task_id, current_task_id, failure_reason=reason)
    return True


def archive_failed_delivery(
    task_dir, task_id, current_task_id, failure_reason=None
):
    """Archive a rejected or producer-failed inbox delivery."""

    reason = failure_reason or "Delivery was marked as failed by the producer."
    inbox_completed = task_dir / "task-completed"
    inbox_failed = task_dir / "task-failed"

    if inbox_completed.is_file():
        inbox_completed.replace(inbox_failed)
        inbox_failed.write_text(reason + "\n", encoding="utf-8")
    elif inbox_failed.is_file():
        existing_reason = inbox_failed.read_text(encoding="utf-8").strip()
        reason = failure_reason or existing_reason or reason
        inbox_failed.write_text(reason + "\n", encoding="utf-8")
    elif failure_reason:
        # Timeout rejection is allowed without a producer completion marker.
        inbox_failed.write_text(reason + "\n", encoding="utf-8")
    else:
        raise RuntimeError(
            f"Cannot fail delivery without task-completed/task-failed marker: {task_id}"
        )

    metadata_file = task_dir / "metadata.json"
    metadata = load_json(metadata_file) if metadata_file.is_file() else {}
    if not isinstance(metadata, dict):
        metadata = {}

    topic_id = metadata.get("topic_id")
    task_type_id = metadata.get("task_type_id")

    # The producer's task snapshot is authoritative for failed-delivery
    # identity too; it was saved before report production began.
    snapshot_file = task_dir / ".task.json"
    if snapshot_file.is_file():
        try:
            snapshot = load_json(snapshot_file)
        except (OSError, json.JSONDecodeError):
            snapshot = {}
        if isinstance(snapshot, dict):
            topic_id = topic_id or snapshot.get("topic_id")
            task_type_id = task_type_id or snapshot.get("task_type_id")

    # Producer metadata may omit task identity. The task directory name is
    # authoritative and follows: <topic_id>_<task_type_id>_<timestamp>.
    # Topic and task-type identifiers cannot contain underscores.
    if not isinstance(topic_id, str) or not topic_id:
        topic_id = ""
    if not isinstance(task_type_id, str) or not task_type_id:
        task_type_id = ""

    if not topic_id or not task_type_id:
        identity_parts = task_id.split("_", 2)
        if len(identity_parts) == 3:
            topic_id = topic_id or identity_parts[0]
            task_type_id = task_type_id or identity_parts[1]

    if topic_id:
        validate_identifier(topic_id, "topic_id")
    if task_type_id:
        validate_identifier(task_type_id, "task_type_id")

    # Failed attempts are immutable archive entries of their own. Keep the
    # stable task_id in .task.json, but suffix the directory name so a later
    # successful retry can use the canonical <task_id> directory.
    failed_at = datetime.now(TIMEZONE)
    while True:
        failed_suffix = failed_at.strftime("%Y%m%dT%H%M%S%z")
        archive_dir = (
            path_for_timestamp(ARCHIVE, failed_at)
            / f"{task_id}_failed_{failed_suffix}"
        )
        if not archive_dir.exists():
            break
        # The directory name format has one-second precision. If multiple
        # failures occur in the same second, advance until the name is free.
        failed_at += timedelta(seconds=1)

    archive_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(task_dir, archive_dir)

    archived_completed = archive_dir / "task-completed"
    if archived_completed.exists():
        archived_completed.unlink()
    archived_failed = archive_dir / "task-failed"
    archived_failed.write_text(reason + "\n", encoding="utf-8")

    # .task.json is created by the producer in the inbox delivery itself.
    # copytree above preserves that original task request without consulting
    # the potentially newer current-task.json.
    failure = {
        "task_id": task_id,
        "monitor_id": monitor_id_for(snapshot) if snapshot_file.is_file() and isinstance(snapshot, dict) and snapshot.get("topic_id") and snapshot.get("task_type_id") else None,
        "expected_task_id": current_task_id,
        "topic_id": topic_id,
        "task_type_id": task_type_id,
        "failed_at": failed_at.isoformat(),
        "failure_reason": reason,
    }
    with (archive_dir / ".failure.json").open("w", encoding="utf-8") as file:
        json.dump(failure, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print(f"Archived failed delivery: {task_id}: {reason}")
    write_outputs(
        task_id,
        topic_id,
        task_type_id,
        False,
        False,
        archive_dir.relative_to(ARCHIVE).as_posix(),
        task_failed=True
    )
    return True


def main():
    # Recovery must run before looking for inbox markers: the inbox folder may
    # be missing or may be a stale duplicate after the archive was committed.
    if recover_archived_current_task():
        return

    if recover_stale_completed_inbox():
        return

    # The delivery's own .task.json determines whether its folder identity is
    # valid. current-task.json is used only to decide whether queue advancement
    # belongs to this delivery.
    current_task_id, _, _, current_task = read_current_task()

    ready_files = list(INBOX.glob("*/task-completed")) + list(INBOX.glob("*/task-failed"))

    if not ready_files:
        if reject_expired_incomplete_delivery(current_task_id):
            return
        print("No ready marker found.")
        return

    if len(ready_files) != 1:
        raise RuntimeError(
            f"Expected one ready marker, found {len(ready_files)}."
        )

    task_dir = ready_files[0].parent
    task_id = task_dir.name
    validate_task_id(task_id)

    try:
        delivery_task = read_delivery_task(task_dir)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        archive_failed_delivery(
            task_dir,
            task_id,
            current_task_id,
            failure_reason=f"Invalid inbox task snapshot: {error}"
        )
        return

    topic_id = delivery_task["topic_id"]
    task_type_id = delivery_task["task_type_id"]

    if task_id == current_task_id:
        validate_active_task_snapshot(current_task, delivery_task)

    # A failed delivery is archived as evidence, not validated as a successful
    # delivery. Its metadata task_id may be missing or incorrect.
    if (task_dir / "task-failed").is_file():
        archive_failed_delivery(
            task_dir, task_id, current_task_id
        )
        return

    if read_completed_task(task_id) is not None:
        raise RuntimeError(
            f"Task {task_id} is in completed history but its archive "
            "has no task-completed marker."
        )

    item_file = task_dir / "item.xml"
    no_report_file = task_dir / "no-report"

    has_item = item_file.is_file()
    has_no_report = no_report_file.is_file()

    if has_item == has_no_report:
        raise ValueError(
            f"Delivery must contain exactly one of item.xml or no-report: {task_id}"
        )

    archive_timestamp = datetime.now(TIMEZONE)
    archive_dir = find_archived_task(ARCHIVE, task_id)

    if archive_dir is None:
        archive_dir = path_for_timestamp(
            ARCHIVE,
            archive_timestamp
        ) / task_id

    archive_path = archive_dir.relative_to(ARCHIVE).as_posix()

    task_metadata = validate_task_metadata(
        task_dir,
        task_type_id,
        delivery_task,
        task_id=task_id
    )

    if task_metadata.get("monitor_id") not in (None, monitor_id_for(delivery_task), f"{delivery_task['topic_id']}-{delivery_task['task_type_id']}"):
        raise ValueError("metadata.json monitor_id does not match .task.json.")
    for field, expected in (
        ("topic_id", topic_id),
        ("task_type_id", task_type_id)
    ):
        if task_metadata.get(field) not in (None, expected):
            raise ValueError(
                f"metadata.json {field} does not match .task.json."
            )

    # Remove a stale completion marker before retrying publication.
    old_marker = archive_dir / "task-completed"

    if old_marker.is_file():
        old_marker.unlink()

    if archive_dir.exists():
        archived_metadata_file = archive_dir / "metadata.json"
        failed_archive_retry = (
            (
                (archive_dir / "task-failed").is_file()
                or (archive_dir / ".failure.json").is_file()
            )
            and not (archive_dir / "task-completed").is_file()
        )

        if failed_archive_retry:
            # A failed attempt is audit history, not a completed publication.
            # Refresh its metadata from this retry before validating dates.
            shutil.copy2(task_dir / "metadata.json", archived_metadata_file)
            print(f"Refreshing metadata for failed delivery retry: {task_id}")
        elif not archived_metadata_file.is_file():
            shutil.copy2(
                task_dir / "metadata.json",
                archived_metadata_file
            )
            print(
                f"Restored missing metadata.json in archive: {task_id}"
            )

        archived_task = read_delivery_task(archive_dir)

        if archived_task != delivery_task:
            raise RuntimeError(
                "Archived .task.json does not match the inbox task snapshot."
            )

        archived_metadata = validate_task_metadata(
            archive_dir,
            task_type_id,
            delivery_task,
            task_id=task_id
        )

        for field in ("period_start", "period_end"):
            if archived_metadata.get(field) != task_metadata.get(field):
                raise RuntimeError(
                    f"Archived metadata {field} does not match the inbox delivery."
                )

        # A successful retry supersedes the earlier failed-delivery marker.
        # Keep .failure.json as an audit record of the rejected attempt.
        previous_failure_marker = archive_dir / "task-failed"
        if previous_failure_marker.is_file():
            previous_failure_marker.unlink()

    feed_file = (
        PUBLICATIONS
        / "feeds"
        / topic_id
        / f"{task_type_id}.xml"
    )

    parsed_item = parse_rss_item(item_file) if has_item else None

    # Include stable monitor identity in the published RSS item.
    if parsed_item is not None:
        ET.SubElement(parsed_item, "category", {"domain": "monitor"}).text = monitor_id_for(delivery_task)

    # Include task profiles in the published RSS item for notification consumers.
    if parsed_item is not None:
        existing_profiles = {
            (node.text or "").strip()
            for node in parsed_item.findall("category")
            if node.get("domain") == "profile"
        }
        for profile in delivery_task.get("profiles") or []:
            if isinstance(profile, str) and profile.strip() and profile not in existing_profiles:
                ET.SubElement(parsed_item, "category", {"domain": "profile"}).text = profile
                existing_profiles.add(profile)

    if has_item:
        validate_destination_feed(feed_file)

    publication = get_publication_metadata(
        task_dir,
        archive_dir,
        task_id,
        topic_id,
        task_type_id,
        publication_time=archive_timestamp,
        monitor_id=monitor_id_for(delivery_task)
    )

    # A delivery may already have been published manually. Reuse its
    # source GUID when it is present in the destination feed, so retries
    # complete the archive and queue without creating a duplicate item.
    if parsed_item is not None:
        source_guid = (parsed_item.findtext("guid") or "").strip()
        if source_guid:
            feed_root, _ = validate_destination_feed(feed_file)
            channel = feed_root.find("channel")
            if any(item.findtext("guid") == source_guid
                   for item in channel.findall("item")):
                if publication["guid"] != source_guid:
                    publication["guid"] = source_guid
                    with (archive_dir / ".publication.json").open("w", encoding="utf-8") as file:
                        json.dump(publication, file, ensure_ascii=False, indent=2)
                        file.write("\n")
                    print(f"Reusing already published source GUID: {source_guid}")

    # get_publication_metadata copies the full inbox folder, including the
    # validated .task.json snapshot, into the archive.
    archived_snapshot = read_delivery_task(archive_dir)
    if archived_snapshot != delivery_task:
        raise RuntimeError(
            "Archived .task.json does not match the inbox task snapshot."
        )

    if (
        publication.get("topic_id") != topic_id
        or publication.get("task_type_id") != task_type_id
    ):
        raise RuntimeError(
            "Publication metadata does not match the task configuration."
        )

    if has_item:
        shutil.copy2(
            item_file,
            archive_dir / "item.xml"
        )

        publish_item(
            prepare_rss_item(parsed_item, publication),
            feed_file,
            publication["guid"]
        )
    else:
        print(
            f"No report for task; skipping RSS publication: {task_id}"
        )

    # The workflow commits the publication first and creates/commits the
    # archive completion marker only after that push has succeeded.
    shutil.rmtree(task_dir)

    print(f"Processed delivery: {task_id}")

    write_outputs(
        task_id,
        topic_id,
        task_type_id,
        has_item,
        task_id == current_task_id,
        archive_path
    )


if __name__ == "__main__":
    main()
