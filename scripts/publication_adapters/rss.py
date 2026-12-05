"""Yleiskäyttöinen RSS 2.0 -julkaisuadapteri."""
from __future__ import annotations

import copy
import hashlib
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from datetime import datetime
from email.utils import format_datetime
from typing import Any

from scripts.v2_publication import ArtifactInput, PublicationError, PublicationPayload
from scripts.publication_adapters.html import validate_html_fragment

CONTENT_NS = "http://purl.org/rss/1.0/modules/content/"
ET.register_namespace("content", CONTENT_NS)

IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9_-]{0,99}$")
PUBLICATION_UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
PUBLICATION_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

def _valid_publication_id(value: str) -> bool:
    """Validate the shared publication identifier (UUIDv4 or HTML slug)."""
    return bool(PUBLICATION_UUID4.fullmatch(value) or (len(value) <= 120 and PUBLICATION_SLUG.fullmatch(value)))


def _valid_rss_guid(value: str) -> bool:
    """RSS item GUIDs are UUIDv4 values only; name-derived slugs are HTML-only."""
    return bool(PUBLICATION_UUID4.fullmatch(value))
LANGUAGE = re.compile(r"^[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-[A-Z]{2})?$")
CONTENT_ENCODED = f"{{{CONTENT_NS}}}encoded"
ALLOWED_SETTINGS = {"topic_id", "task_type_id", "title", "link", "description", "language", "self_url"}  # link and self_url are accepted only in old snapshots


def _valid_xml_text(value: str) -> bool:
    return all(
        ord(char) in (0x9, 0xA, 0xD)
        or 0x20 <= ord(char) <= 0xD7FF
        or 0xE000 <= ord(char) <= 0xFFFD
        or 0x10000 <= ord(char) <= 0x10FFFF
        for char in value
    )


def _rfc822_date(value: Any) -> str:
    if not isinstance(value, str):
        raise PublicationError("rss_published_at_required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise PublicationError("rss_published_at_invalid") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PublicationError("rss_published_at_timezone_required")
    return format_datetime(parsed)


def _rfc822_date_to_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    from email.utils import parsedate_to_datetime
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        raise PublicationError("rss_last_build_date_invalid")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PublicationError("rss_last_build_date_invalid")
    return parsed


def _xml_bytes(root: ET.Element) -> bytes:
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True, short_empty_elements=True)


class _HtmlWhitespaceNormalizer(HTMLParser):
    """Build a stable HTML token stream with normal-flow whitespace collapsed."""

    _PRESERVE = {"pre", "textarea"}
    _VOID = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tokens: list[tuple[Any, ...]] = []
        self.stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tokens.append(("start", tag, tuple(sorted(attrs))))
        if tag not in self._VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tokens.append(("empty", tag, tuple(sorted(attrs))))

    def handle_endtag(self, tag: str) -> None:
        self.tokens.append(("end", tag))
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data: str) -> None:
        if not data:
            return
        if any(tag in self._PRESERVE for tag in self.stack):
            normalized = data
        else:
            normalized = re.sub(r"[ \t\n\r\f]+", " ", data)
        if normalized:
            self.tokens.append(("text", normalized))

    def handle_comment(self, data: str) -> None:
        self.tokens.append(("comment", data))


def _normalize_html_whitespace(fragment: str) -> tuple[tuple[Any, ...], ...]:
    parser = _HtmlWhitespaceNormalizer()
    parser.feed(fragment.strip())
    parser.close()
    return tuple(parser.tokens)


def _item_digest(item: ET.Element) -> str:
    normalized = copy.deepcopy(item)
    for element in normalized.iter():
        if element.tag == CONTENT_ENCODED and element.text is not None:
            # Compare HTML text semantics, not source formatting. Normal-flow
            # whitespace collapses; preformatted and textarea content is kept.
            element.text = repr(_normalize_html_whitespace(element.text))
        if element.text is not None and not element.text.strip():
            element.text = None
        if element.tail is not None and not element.tail.strip():
            element.tail = None
    return hashlib.sha256(ET.tostring(normalized, encoding="utf-8")).hexdigest()


def _validate_existing_feed(content: bytes, settings: dict[str, Any]) -> tuple[ET.Element, ET.Element, dict[str, ET.Element]]:
    if re.search(br"<!\s*(DOCTYPE|ENTITY)", content, re.IGNORECASE):
        raise PublicationError("rss_doctype_or_entity_not_allowed")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as error:
        raise PublicationError("rss_existing_feed_invalid_xml") from error
    if root.tag != "rss" or root.get("version") != "2.0":
        raise PublicationError("rss_existing_feed_invalid_root")
    channels = root.findall("channel")
    if len(channels) != 1 or len(list(root)) != 1:
        raise PublicationError("rss_existing_feed_channel_invalid")
    channel = channels[0]
    for field in ("title", "description", "language"):
        values = channel.findall(field)
        if len(values) != 1 or (values[0].text or "") != settings[field]:
            raise PublicationError("rss_channel_metadata_conflict")
    # Remove legacy RSS and Atom link elements from every level of the feed.
    for parent in root.iter():
        for child in list(parent):
            if child.tag.rsplit("}", 1)[-1] == "link":
                parent.remove(child)
    generators = channel.findall("generator")
    if len(generators) > 1 or (generators and generators[0].text != "Aiheseurain"):
        raise PublicationError("rss_channel_metadata_conflict")
    build_dates = channel.findall("lastBuildDate")
    if len(build_dates) > 1:
        raise PublicationError("rss_channel_metadata_conflict")
    existing_items: dict[str, ET.Element] = {}
    for item in channel.findall("item"):
        guids = item.findall("guid")
        if len(guids) != 1 or not guids[0].text:
            raise PublicationError("rss_existing_item_guid_missing")
        guid = guids[0].text.strip()
        if not _valid_rss_guid(guid):
            raise PublicationError("rss_existing_item_guid_invalid")
        if guid in existing_items:
            raise PublicationError("rss_existing_duplicate_guid")
        existing_items[guid] = item
    return root, channel, existing_items


class RssPublicationAdapter:
    """Muodosta RSS-syöte yleisistä tehtävä- ja kohdemäärityksistä."""

    accumulates_existing_content = True

    def prepare(
        self,
        *,
        publication_id: str,
        request: dict[str, Any],
        target: dict[str, Any],
        artifacts: dict[str, ArtifactInput],
        existing_content: bytes | None = None,
    ) -> PublicationPayload:
        if not _valid_publication_id(publication_id):
            raise PublicationError("rss_publication_id_invalid")
        if len(artifacts) != 1:
            raise PublicationError("rss_adapter_requires_single_artifact")
        artifact_id, artifact = next(iter(artifacts.items()))
        media_type = artifact.manifest.get("media_type")
        supplied_item: ET.Element | None = None
        if media_type == "application/xml" and artifact.manifest.get("artifact_type") in {"rss_item", "rss-item"}:
            if re.search(br"<!\s*(DOCTYPE|ENTITY)", artifact.content, re.IGNORECASE):
                raise PublicationError("rss_item_doctype_or_entity_not_allowed")
            try:
                supplied_item = ET.fromstring(artifact.content)
            except ET.ParseError as error:
                raise PublicationError("rss_item_invalid_xml") from error
            if supplied_item.tag != "item":
                raise PublicationError("rss_item_root_invalid")
            if any(element.tag.rsplit("}", 1)[-1] == "link" for element in supplied_item.iter()):
                raise PublicationError("rss_item_link_not_allowed")
            allowed_item_fields = {"title", "description", "pubDate", "guid", CONTENT_ENCODED, "category"}
            if any(child.tag not in allowed_item_fields for child in list(supplied_item)):
                raise PublicationError("rss_item_field_not_supported")
            for field in ("title", "description", "pubDate", "guid", CONTENT_ENCODED):
                if len(supplied_item.findall(field)) != 1 or not (supplied_item.findtext(field) or "").strip():
                    raise PublicationError("rss_item_required_field_missing")
            if not _valid_rss_guid(publication_id):
                raise PublicationError("rss_publication_id_invalid")
            if not _valid_rss_guid(supplied_item.findtext("guid", "").strip()):
                raise PublicationError("rss_item_guid_invalid")
            if supplied_item.findtext("guid", "").strip() != publication_id:
                raise PublicationError("rss_item_guid_conflict")
            supplied_pub_date = supplied_item.findtext("pubDate")
            _rfc822_date_to_datetime(supplied_pub_date)
            html_fragment = validate_html_fragment((supplied_item.findtext(CONTENT_ENCODED) or "").encode("utf-8"))
            if not _valid_xml_text(html_fragment):
                raise PublicationError("rss_xml_character_invalid")
        elif media_type == "text/html":
            html_fragment = validate_html_fragment(artifact.content)
            if not _valid_xml_text(html_fragment):
                raise PublicationError("rss_xml_character_invalid")
        else:
            raise PublicationError("rss_artifact_format_not_supported")

        settings = target.get("settings", {})
        if not isinstance(settings, dict):
            raise PublicationError("rss_target_settings_invalid")
        if set(settings) - ALLOWED_SETTINGS:
            raise PublicationError("rss_target_setting_not_supported")
        topic_id = settings.get("topic_id")
        task_type_id = settings.get("task_type_id")
        title = settings.get("title")
        description = settings.get("description")
        language = settings.get("language", "fi")
        if not isinstance(topic_id, str) or not IDENTIFIER.fullmatch(topic_id):
            raise PublicationError("rss_topic_id_invalid")
        if not isinstance(task_type_id, str) or not IDENTIFIER.fullmatch(task_type_id):
            raise PublicationError("rss_task_type_id_invalid")
        if not isinstance(title, str) or not title.strip() or len(title) > 300:
            raise PublicationError("rss_channel_title_required")
        if not _valid_xml_text(title):
            raise PublicationError("rss_xml_character_invalid")
        if not isinstance(description, str) or not description.strip() or len(description) > 4000:
            raise PublicationError("rss_channel_description_required")
        if not _valid_xml_text(description):
            raise PublicationError("rss_xml_character_invalid")
        if not isinstance(language, str) or not LANGUAGE.fullmatch(language):
            raise PublicationError("rss_language_invalid")
        item_title = (supplied_item.findtext("title") if supplied_item is not None else artifact.manifest.get("title")) or ""
        if not isinstance(item_title, str) or not item_title.strip():
            raise PublicationError("rss_item_title_required")
        item_title = item_title.strip()
        item_description = (supplied_item.findtext("description") if supplied_item is not None else artifact.manifest.get("description")) or item_title
        if not isinstance(item_description, str) or len(item_description) > 4000:
            raise PublicationError("rss_item_description_invalid")
        item_description = item_description.strip()
        if not _valid_xml_text(item_title) or not _valid_xml_text(item_description):
            raise PublicationError("rss_xml_character_invalid")
        pub_date = (
            supplied_item.findtext("pubDate")
            if supplied_item is not None
            else _rfc822_date(request.get("published_at"))
        )

        if supplied_item is not None:
            item = copy.deepcopy(supplied_item)
            guid = item.find("guid")
            guid.set("isPermaLink", "false")
            item.find(CONTENT_ENCODED).text = html_fragment
            # Canonicalize only the item envelope; the producer's content remains intact.
            item.find("title").text = item_title
            item.find("description").text = item_description
        else:
            item = ET.Element("item")
            ET.SubElement(item, "title").text = item_title
            ET.SubElement(item, "description").text = item_description
            ET.SubElement(item, "pubDate").text = pub_date
            ET.SubElement(item, "guid", {"isPermaLink": "false"}).text = publication_id
            ET.SubElement(item, CONTENT_ENCODED).text = html_fragment
        supersedes_id = request.get("supersedes_publication_id")
        if supersedes_id is not None:
            if not isinstance(supersedes_id, str) or not (_valid_rss_guid(supersedes_id) if media_type == "application/xml" else _valid_publication_id(supersedes_id)):
                raise PublicationError("rss_supersedes_publication_id_invalid")
            ET.SubElement(
                item,
                "category",
                {"domain": "aiheseurain:supersedes-publication-id"},
            ).text = supersedes_id
        logical_item_digest = _item_digest(item)

        channel_settings = {
            "title": title.strip(),
            "description": description.strip(),
            "language": language,
        }
        if existing_content is None:
            root = ET.Element("rss", {"version": "2.0"})
            channel = ET.SubElement(root, "channel")
            for field in ("title", "description", "language"):
                ET.SubElement(channel, field).text = channel_settings[field]
            ET.SubElement(channel, "generator").text = "Aiheseurain"
            ET.SubElement(channel, "lastBuildDate").text = pub_date
            existing_items: dict[str, ET.Element] = {}
        else:
            root, channel, existing_items = _validate_existing_feed(existing_content, channel_settings)
            metadata_index = next(
                (index for index, child in enumerate(list(channel)) if child.tag == "item"),
                len(list(channel)),
            )
            if channel.find("generator") is None:
                generator = ET.Element("generator")
                generator.text = "Aiheseurain"
                channel.insert(metadata_index, generator)
                metadata_index += 1
            if not channel.findall("lastBuildDate"):
                prior_dates = [
                    _rfc822_date_to_datetime(item.findtext("pubDate"))
                    for item in channel.findall("item")
                ]
                latest = max((value for value in prior_dates if value is not None), default=None)
                last_build = ET.Element("lastBuildDate")
                last_build.text = format_datetime(latest) if latest else pub_date
                channel.insert(metadata_index, last_build)
                metadata_index += 1
            existing = existing_items.get(publication_id)
            if existing is not None:
                if _item_digest(existing) != logical_item_digest:
                    raise PublicationError("rss_guid_content_conflict")
                return PublicationPayload(
                    path=f"feeds/{topic_id}/{task_type_id}.xml",
                    content=_xml_bytes(root),
                    media_type="application/rss+xml",
                    content_digest=logical_item_digest,
                    existing_publication_verified=True,
                )

        last_build = channel.find("lastBuildDate")
        if last_build is None:
            raise PublicationError("rss_channel_metadata_conflict")
        previous_build = _rfc822_date_to_datetime(last_build.text)
        current_build = _rfc822_date_to_datetime(pub_date)
        if previous_build is None or current_build > previous_build:
            last_build.text = pub_date

        first_item_index = next(
            (index for index, child in enumerate(list(channel)) if child.tag == "item"),
            len(list(channel)),
        )
        channel.insert(first_item_index, item)
        output = _xml_bytes(root)
        return PublicationPayload(
            path=f"feeds/{topic_id}/{task_type_id}.xml",
            content=output,
            media_type="application/rss+xml",
            content_digest=logical_item_digest,
        )


def register_rss_adapter(registry: Any) -> None:
    """Rekisteröi RSS-adapteri yleiseen julkaisukerrokseen."""
    registry.register("rss", RssPublicationAdapter())
