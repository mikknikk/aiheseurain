"""Yleiskäyttöinen RSS 2.0 -julkaisuadapteri."""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import format_datetime
from typing import Any
from urllib.parse import urlsplit

from scripts.v2_publication import ArtifactInput, PublicationError, PublicationPayload
from scripts.publication_adapters.html import validate_html_fragment

CONTENT_NS = "http://purl.org/rss/1.0/modules/content/"
ATOM_NS = "http://www.w3.org/2005/Atom"
ET.register_namespace("content", CONTENT_NS)
ET.register_namespace("atom", ATOM_NS)

IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9_-]{0,99}$")
PUBLICATION_UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
PUBLICATION_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

def _valid_publication_id(value: str) -> bool:
    return bool(PUBLICATION_UUID4.fullmatch(value) or (len(value) <= 120 and PUBLICATION_SLUG.fullmatch(value)))
LANGUAGE = re.compile(r"^[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-[A-Z]{2})?$")
CONTENT_ENCODED = f"{{{CONTENT_NS}}}encoded"
ALLOWED_SETTINGS = {"topic_id", "task_type_id", "title", "link", "description", "language", "self_url"}


def _valid_xml_text(value: str) -> bool:
    return all(
        ord(char) in (0x9, 0xA, 0xD)
        or 0x20 <= ord(char) <= 0xD7FF
        or 0xE000 <= ord(char) <= 0xFFFD
        or 0x10000 <= ord(char) <= 0x10FFFF
        for char in value
    )


def _https_url(value: Any) -> bool:
    if not isinstance(value, str) or not value or any(char.isspace() for char in value):
        return False
    parsed = urlsplit(value)
    return (
        parsed.scheme == "https"
        and bool(parsed.netloc)
        and parsed.username is None
        and parsed.password is None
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
    return ET.tostring(root, encoding="utf-8", xml_declaration=True, short_empty_elements=True)


def _item_digest(item: ET.Element) -> str:
    return hashlib.sha256(ET.tostring(item, encoding="utf-8")).hexdigest()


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
    for field in ("title", "link", "description", "language"):
        values = channel.findall(field)
        if len(values) != 1 or (values[0].text or "") != settings[field]:
            raise PublicationError("rss_channel_metadata_conflict")
    generators = channel.findall("generator")
    if len(generators) > 1 or (generators and generators[0].text != "Aiheseurain"):
        raise PublicationError("rss_channel_metadata_conflict")
    self_links = channel.findall(f"{{{ATOM_NS}}}link")
    if len(self_links) > 1:
        raise PublicationError("rss_channel_metadata_conflict")
    if self_links:
        self_link = self_links[0]
        if self_link.get("rel") != "self" or self_link.get("type") != "application/rss+xml":
            raise PublicationError("rss_channel_metadata_conflict")
        if "self_url" in settings and self_link.get("href") != settings["self_url"]:
            raise PublicationError("rss_channel_metadata_conflict")
        if not _https_url(self_link.get("href")):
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
        if not _valid_publication_id(guid):
            raise PublicationError("rss_existing_item_guid_invalid")
        if guid in existing_items:
            raise PublicationError("rss_existing_duplicate_guid")
        if item.find("link") is not None:
            raise PublicationError("rss_item_link_not_allowed")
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
        if artifact.manifest.get("media_type") != "text/html":
            raise PublicationError("rss_adapter_requires_text_html")
        html_fragment = validate_html_fragment(artifact.content)
        if not _valid_xml_text(html_fragment):
            raise PublicationError("rss_xml_character_invalid")

        settings = target.get("settings", {})
        if not isinstance(settings, dict):
            raise PublicationError("rss_target_settings_invalid")
        if set(settings) - ALLOWED_SETTINGS:
            raise PublicationError("rss_target_setting_not_supported")
        topic_id = settings.get("topic_id")
        task_type_id = settings.get("task_type_id")
        title = settings.get("title")
        link = settings.get("link")
        description = settings.get("description")
        language = settings.get("language", "fi")
        self_url = settings.get("self_url")
        if not isinstance(topic_id, str) or not IDENTIFIER.fullmatch(topic_id):
            raise PublicationError("rss_topic_id_invalid")
        if not isinstance(task_type_id, str) or not IDENTIFIER.fullmatch(task_type_id):
            raise PublicationError("rss_task_type_id_invalid")
        if not isinstance(title, str) or not title.strip() or len(title) > 300:
            raise PublicationError("rss_channel_title_required")
        if not _valid_xml_text(title):
            raise PublicationError("rss_xml_character_invalid")
        if not _https_url(link):
            raise PublicationError("rss_channel_link_must_be_https")
        if self_url is not None and not _https_url(self_url):
            raise PublicationError("rss_self_url_must_be_https")
        if not isinstance(description, str) or not description.strip() or len(description) > 4000:
            raise PublicationError("rss_channel_description_required")
        if not _valid_xml_text(link) or not _valid_xml_text(description) or (self_url is not None and not _valid_xml_text(self_url)):
            raise PublicationError("rss_xml_character_invalid")
        if not isinstance(language, str) or not LANGUAGE.fullmatch(language):
            raise PublicationError("rss_language_invalid")
        if not isinstance(artifact.manifest.get("title"), str) or not artifact.manifest["title"].strip():
            raise PublicationError("rss_item_title_required")
        item_title = artifact.manifest["title"].strip()
        item_description = artifact.manifest.get("description") or item_title
        if not isinstance(item_description, str) or len(item_description) > 4000:
            raise PublicationError("rss_item_description_invalid")
        item_description = item_description.strip()
        if not _valid_xml_text(item_title) or not _valid_xml_text(item_description):
            raise PublicationError("rss_xml_character_invalid")
        pub_date = _rfc822_date(request.get("published_at"))

        item = ET.Element("item")
        ET.SubElement(item, "title").text = item_title
        ET.SubElement(item, "description").text = item_description
        ET.SubElement(item, "pubDate").text = pub_date
        ET.SubElement(item, "guid", {"isPermaLink": "false"}).text = publication_id
        ET.SubElement(item, CONTENT_ENCODED).text = html_fragment
        supersedes_id = request.get("supersedes_publication_id")
        if supersedes_id is not None:
            if not isinstance(supersedes_id, str) or not _valid_publication_id(supersedes_id):
                raise PublicationError("rss_supersedes_publication_id_invalid")
            ET.SubElement(
                item,
                "category",
                {"domain": "aiheseurain:supersedes-publication-id"},
            ).text = supersedes_id
        logical_item_digest = _item_digest(item)

        channel_settings = {
            "title": title.strip(),
            "link": link,
            "description": description.strip(),
            "language": language,
        }
        if self_url is not None:
            channel_settings["self_url"] = self_url
        if existing_content is None:
            root = ET.Element("rss", {"version": "2.0"})
            channel = ET.SubElement(root, "channel")
            for field in ("title", "link", "description", "language"):
                ET.SubElement(channel, field).text = channel_settings[field]
            ET.SubElement(channel, "generator").text = "Aiheseurain"
            ET.SubElement(channel, "lastBuildDate").text = pub_date
            if self_url is not None:
                ET.SubElement(channel, f"{{{ATOM_NS}}}link", {
                    "href": self_url, "rel": "self", "type": "application/rss+xml"
                })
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
            if self_url is not None and not channel.findall(f"{{{ATOM_NS}}}link"):
                channel.insert(metadata_index, ET.Element(f"{{{ATOM_NS}}}link", {
                    "href": self_url, "rel": "self", "type": "application/rss+xml"
                }))
            existing = existing_items.get(publication_id)
            if existing is not None:
                if _item_digest(existing) != logical_item_digest:
                    raise PublicationError("rss_guid_content_conflict")
                return PublicationPayload(
                    path=f"feeds/{topic_id}/{task_type_id}.xml",
                    content=_xml_bytes(root),
                    media_type="application/rss+xml",
                    content_digest=logical_item_digest,
                )

        last_build = channel.find("lastBuildDate")
        if last_build is None:
            raise PublicationError("rss_channel_metadata_conflict")
        previous_build = _rfc822_date_to_datetime(last_build.text)
        current_build = datetime.fromisoformat(request["published_at"].replace("Z", "+00:00"))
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
