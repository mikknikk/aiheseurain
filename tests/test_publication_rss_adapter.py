"""RSS 2.0 -julkaisuadapterin XML-, GUID- ja palautumistestit."""
from __future__ import annotations

import xml.etree.ElementTree as ET
import unittest

from scripts.v2_publication import ArtifactInput, PublicationError
from scripts.publication_adapters.rss import (
    CONTENT_ENCODED,
    CONTENT_NS,
    RssPublicationAdapter,
    _item_digest,
)


class RssPublicationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = RssPublicationAdapter()
        self.artifact = ArtifactInput(
            manifest={
                "artifact_id": "research-report",
                "artifact_type": "report",
                "media_type": "text/html",
                "title": "Research report",
                "description": "A concise report summary.",
                "created_at": "2026-12-02T09:00:03+02:00",
            },
            content=b'<p>Report &amp; evidence.</p><p><a href="https://example.com/source">Source</a></p>',
        )
        self.target = {
            "id": "rss-public",
            "format": "rss",
            "enabled": True,
            "settings": {
                "topic_id": "example-topic-v2",
                "task_type_id": "research",
                "title": "Example topic",
                "description": "Example feed for the V2 contract.",
                "language": "fi",
            },
        }
        self.request = {
            "publication_request_id": "publish-report",
            "target_id": "rss-public",
            "artifact_ids": ["research-report"],
            "published_at": "2026-12-02T09:00:03+02:00",
        }

    def prepare(self, publication_id="123e4567-e89b-42d3-a456-426614174000", **kwargs):
        return self.adapter.prepare(
            publication_id=publication_id,
            request=self.request,
            target=self.target,
            artifacts={"research-report": self.artifact},
            **kwargs,
        )

    def parse(self, content):
        return ET.fromstring(content)

    def test_creates_valid_rss_2_without_any_link_elements(self):
        result = self.prepare()
        root = self.parse(result.content)
        channel = root.find("channel")
        self.assertEqual(root.tag, "rss")
        self.assertEqual(root.get("version"), "2.0")
        self.assertEqual(channel.findtext("title"), "Example topic")
        self.assertEqual(channel.findtext("language"), "fi")
        self.assertEqual(channel.findtext("generator"), "Aiheseurain")
        self.assertEqual(channel.findtext("lastBuildDate"), "Wed, 02 Dec 2026 09:00:03 +0200")
        self.assertEqual(result.path, "feeds/example-topic-v2/research.xml")
        self.assertEqual(result.media_type, "application/rss+xml")
        items = channel.findall("item")
        self.assertEqual(len(items), 1)
        item = items[0]
        guid = item.find("guid")
        self.assertEqual(guid.text, "123e4567-e89b-42d3-a456-426614174000")
        self.assertEqual(guid.get("isPermaLink"), "false")
        self.assertFalse([element for element in root.iter() if element.tag.split("}")[-1] == "link"])
        self.assertEqual(item.findtext("title"), "Research report")
        self.assertEqual(item.findtext("description"), "A concise report summary.")
        self.assertTrue(item.findtext("pubDate").endswith("+0200"))
        self.assertEqual(item.find(CONTENT_ENCODED).text, '<p>Report &amp; evidence.</p><p><a href="https://example.com/source">Source</a></p>')
        self.assertEqual(
            result.content_digest,
            _item_digest(item),
        )
        self.assertIn(b"xmlns:content=", result.content)
        self.assertIn(b"\n  <channel>", result.content)

    def test_accepts_producer_rss_item_xml_and_preserves_content(self):
        publication_id = "123e4567-e89b-42d3-a456-426614174000"
        html = '<p>XML item &amp; source.</p><p><a href="https://example.com/source">Source</a></p>'
        item_xml = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<item><title>Producer title</title>'
            '<description>Producer description</description>'
            '<pubDate>Wed, 02 Dec 2026 09:00:03 +0200</pubDate>'
            f'<guid isPermaLink="false">{publication_id}</guid>'
            f'<content:encoded xmlns:content="{CONTENT_NS}">{__import__("xml.sax.saxutils", fromlist=["escape"]).escape(html)}</content:encoded>'
            '</item>'
        ).encode("utf-8")
        self.artifact = ArtifactInput(
            manifest={
                "artifact_id": "research-report",
                "artifact_type": "rss_item",
                "media_type": "application/xml",
                "title": "Producer title",
                "description": "Producer description",
            },
            content=item_xml,
        )
        result = self.prepare(publication_id)
        root = self.parse(result.content)
        item = root.find("./channel/item")
        self.assertEqual(item.findtext("title"), "Producer title")
        self.assertEqual(item.findtext("description"), "Producer description")
        self.assertEqual(item.findtext("guid"), publication_id)
        self.assertEqual(item.find(CONTENT_ENCODED).text, html)
        self.assertFalse([element for element in root.iter() if element.tag.split("}")[-1] == "link"])

    def test_accepts_hyphenated_rss_item_artifact_type_from_existing_delivery(self):
        publication_id = "123e4567-e89b-42d3-a456-426614174000"
        html = '<p>Wakaliwood report &amp; source.</p>'
        from xml.sax.saxutils import escape
        item_xml = (
            '<item><title>Wakaliwood report</title>'
            '<description>Wakaliwood report summary</description>'
            '<pubDate>Sat, 05 Dec 2026 20:07:00 +0200</pubDate>'
            f'<guid isPermaLink="false">{publication_id}</guid>'
            f'<content:encoded xmlns:content="{CONTENT_NS}">{escape(html)}</content:encoded>'
            '</item>'
        ).encode("utf-8")
        self.artifact = ArtifactInput(
            manifest={
                "artifact_id": "wakaliwood-news-item",
                "artifact_type": "rss-item",
                "media_type": "application/xml",
                "title": "Wakaliwood report",
                "description": "Wakaliwood report summary",
            },
            content=item_xml,
        )
        result = self.prepare(publication_id)
        item = self.parse(result.content).find("./channel/item")
        self.assertEqual(item.findtext("guid"), publication_id)
        self.assertEqual(item.find(CONTENT_ENCODED).text, html)

    def test_rejects_producer_rss_item_with_link_element(self):
        publication_id = "123e4567-e89b-42d3-a456-426614174000"
        xml = (
            f'<item><title>Title</title><description>Description</description>'
            f'<pubDate>Wed, 02 Dec 2026 09:00:03 +0200</pubDate><guid>{publication_id}</guid>'
            f'<content:encoded xmlns:content="{CONTENT_NS}">&lt;p&gt;Body&lt;/p&gt;</content:encoded>'
            '<link>https://example.com</link></item>'
        ).encode()
        self.artifact = ArtifactInput(
            manifest={"artifact_id": "research-report", "artifact_type": "rss_item", "media_type": "application/xml"},
            content=xml,
        )
        with self.assertRaisesRegex(PublicationError, "rss_item_link_not_allowed"):
            self.prepare(publication_id)

    def test_rejects_name_derived_publication_slug_as_rss_guid(self):
        with self.assertRaisesRegex(PublicationError, "rss_publication_id_invalid"):
            self.prepare("jakalien-kaytto-ravintona-ja-ravintoaineiden-lahteena")

    def test_rss_guid_is_uuidv4_only(self):
        result = self.prepare("123e4567-e89b-42d3-a456-426614174000")
        item = self.parse(result.content).find("./channel/item")
        self.assertEqual(item.findtext("guid"), "123e4567-e89b-42d3-a456-426614174000")

    def test_normalizes_producer_guid_to_publication_uuid(self):
        publication_id = "123e4567-e89b-42d3-a456-426614174000"
        xml = (
            f'<item><title>Title</title><description>Description</description>'
            f'<pubDate>Wed, 02 Dec 2026 09:00:03 +0200</pubDate>'
            f'<guid isPermaLink="false">wakaliwood-b828c518-2ad9-4f4f-bc26-bd142df6aeb5</guid>'
            f'<content:encoded xmlns:content="{CONTENT_NS}">&lt;p&gt;Body&lt;/p&gt;</content:encoded></item>'
        ).encode()
        self.artifact = ArtifactInput(
            manifest={"artifact_id": "research-report", "artifact_type": "rss_item", "media_type": "application/xml"},
            content=xml,
        )
        result = self.prepare(publication_id)
        item = self.parse(result.content).find("./channel/item")
        self.assertEqual(item.findtext("guid"), publication_id)
        self.assertEqual(item.find("guid").get("isPermaLink"), "false")

    def test_appends_new_item_without_mutating_previous_item(self):
        first = self.prepare()
        first_root = self.parse(first.content)
        previous_item = ET.tostring(first_root.find("./channel/item"), encoding="utf-8")
        second = self.prepare("223e4567-e89b-42d3-a456-426614174000", existing_content=first.content)
        second_root = self.parse(second.content)
        items = second_root.findall("./channel/item")
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].findtext("guid"), "223e4567-e89b-42d3-a456-426614174000")
        self.assertEqual(items[1].findtext("guid"), "123e4567-e89b-42d3-a456-426614174000")
        self.assertEqual(ET.tostring(items[1], encoding="utf-8"), previous_item)
        self.assertEqual(first.path, second.path)
        self.assertNotEqual(first.content, second.content)
        self.assertEqual(second_root.findtext("./channel/lastBuildDate"), "Wed, 02 Dec 2026 09:00:03 +0200")

    def test_last_build_date_tracks_newest_item_date(self):
        first = self.prepare()
        self.request["published_at"] = "2026-12-03T10:15:00+02:00"
        second = self.prepare("223e4567-e89b-42d3-a456-426614174000", existing_content=first.content)
        channel = self.parse(second.content).find("channel")
        self.assertEqual(channel.findtext("lastBuildDate"), "Thu, 03 Dec 2026 10:15:00 +0200")

    def test_same_guid_and_item_retry_is_idempotent(self):
        first = self.prepare()
        retry = self.prepare(existing_content=first.content)
        self.assertEqual(retry.content, first.content)
        self.assertEqual(retry.content_digest, first.content_digest)

    def test_same_guid_with_equivalent_html_whitespace_preserves_published_item(self):
        first = self.prepare()
        first_item = self.parse(first.content).find("./channel/item")
        original_html = first_item.findtext(CONTENT_ENCODED)
        self.artifact = ArtifactInput(
            manifest=self.artifact.manifest,
            content=b'<p>Report  &amp;\n evidence.</p><p><a href="https://example.com/source">Source</a></p>',
        )
        retry = self.prepare(existing_content=first.content)
        retry_item = self.parse(retry.content).find("./channel/item")
        self.assertEqual(retry.content_digest, first.content_digest)
        self.assertEqual(retry_item.findtext(CONTENT_ENCODED), original_html)

    def test_same_guid_with_xml_formatting_whitespace_is_idempotent(self):
        first = self.prepare()
        root = self.parse(first.content)
        encoded = root.find("./channel/item/" + CONTENT_ENCODED)
        encoded.text += "\n      "
        formatted_feed = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        retry = self.prepare(existing_content=formatted_feed)
        self.assertEqual(retry.content_digest, first.content_digest)
    def test_digest_ignores_repeated_normal_flow_whitespace(self):
        def digest(fragment):
            item = ET.Element("item")
            ET.SubElement(item, "title").text = "Report"
            ET.SubElement(item, CONTENT_ENCODED).text = fragment
            return _item_digest(item)

        self.assertEqual(
            digest("<p>One   two\n\tthree</p>"),
            digest("<p>One two three</p>"),
        )
        self.assertEqual(
            digest("<p>One \n  <strong>two</strong></p>"),
            digest("<p>One <strong>two</strong></p>"),
        )
        self.assertEqual(
            digest("<p>One &amp; two</p>"),
            digest("<p>One &#38; two</p>"),
        )
        self.assertEqual(
            digest('<p><a href="https://example.com" title="Source">Link</a></p>'),
            digest('<p><a title="Source" href="https://example.com">Link</a></p>'),
        )
        self.assertNotEqual(
            digest('<p><a href="https://example.com/one">Link</a></p>'),
            digest('<p><a href="https://example.com/two">Link</a></p>'),
        )

    def test_digest_preserves_preformatted_whitespace(self):
        def digest(fragment):
            item = ET.Element("item")
            ET.SubElement(item, "title").text = "Report"
            ET.SubElement(item, CONTENT_ENCODED).text = fragment
            return _item_digest(item)

        self.assertNotEqual(
            digest("<pre>one  two\nthree</pre>"),
            digest("<pre>one two\nthree</pre>"),
        )

    def test_same_guid_with_changed_content_is_rejected(self):
        first = self.prepare()
        self.artifact = ArtifactInput(
            manifest={**self.artifact.manifest, "title": "Changed report"},
            content=self.artifact.content,
        )
        with self.assertRaisesRegex(PublicationError, "rss_guid_content_conflict"):
            self.prepare(existing_content=first.content)

    def test_same_guid_with_changed_html_text_is_rejected(self):
        first = self.prepare()
        self.artifact = ArtifactInput(
            manifest=self.artifact.manifest,
            content=b'<p>Report &amp; changed evidence.</p><p><a href="https://example.com/source">Source</a></p>',
        )
        with self.assertRaisesRegex(PublicationError, "rss_guid_content_conflict"):
            self.prepare(existing_content=first.content)

    def test_retry_after_concurrent_append_keeps_same_item_identity(self):
        first = self.prepare()
        concurrent = self.prepare("223e4567-e89b-42d3-a456-426614174000", existing_content=first.content)
        retry = self.prepare(existing_content=concurrent.content)
        self.assertEqual(retry.content, concurrent.content)
        self.assertEqual(retry.content_digest, first.content_digest)
        self.assertEqual(len(self.parse(retry.content).findall("./channel/item")), 2)

    def test_correction_item_references_previous_publication(self):
        self.request["supersedes_publication_id"] = "223e4567-e89b-42d3-a456-426614174000"
        result = self.prepare()
        item = self.parse(result.content).find("./channel/item")
        category = item.find("category")
        self.assertEqual(category.get("domain"), "aiheseurain:supersedes-publication-id")
        self.assertEqual(category.text, "223e4567-e89b-42d3-a456-426614174000")

    def test_rejects_invalid_existing_xml_doctype_and_duplicate_guids(self):
        with self.assertRaisesRegex(PublicationError, "rss_existing_feed_invalid_xml"):
            self.prepare(existing_content=b"<rss><channel>")
        with self.assertRaisesRegex(PublicationError, "rss_doctype_or_entity_not_allowed"):
            self.prepare(existing_content=b'<!DOCTYPE rss [<!ENTITY x "x">]><rss version="2.0"/>')
        first = self.prepare()
        root = self.parse(first.content)
        channel = root.find("channel")
        channel.append(ET.fromstring(ET.tostring(channel.find("item"), encoding="utf-8")))
        duplicate_feed = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        with self.assertRaisesRegex(PublicationError, "rss_existing_duplicate_guid"):
            self.prepare("323e4567-e89b-42d3-a456-426614174000", existing_content=duplicate_feed)

    def test_rejects_channel_metadata_conflict(self):
        first = self.prepare()
        self.target["settings"]["title"] = "Changed channel"
        with self.assertRaisesRegex(PublicationError, "rss_channel_metadata_conflict"):
            self.prepare("223e4567-e89b-42d3-a456-426614174000", existing_content=first.content)

    def test_rejects_invalid_target_settings_and_published_at(self):
        self.target["settings"]["topic_id"] = "../private"
        with self.assertRaisesRegex(PublicationError, "rss_topic_id_invalid"):
            self.prepare()
        self.target["settings"]["topic_id"] = "example-topic-v2"
        self.request["published_at"] = "2026-12-02T09:00:03"
        with self.assertRaisesRegex(PublicationError, "rss_published_at_timezone_required"):
            self.prepare()

    def test_rejects_xml_1_control_characters(self):
        self.target["settings"]["title"] = "Bad\x01 title"
        with self.assertRaisesRegex(PublicationError, "rss_xml_character_invalid"):
            self.prepare()
        self.target["settings"]["title"] = "Example topic"
        self.artifact = ArtifactInput(
            manifest=self.artifact.manifest,
            content=b"<p>Bad\x01 text</p>",
        )
        with self.assertRaisesRegex(PublicationError, "rss_xml_character_invalid"):
            self.prepare()

    def test_rejects_non_html_or_unsafe_html_artifacts(self):
        self.artifact = ArtifactInput(
            manifest={**self.artifact.manifest, "media_type": "application/json"},
            content=b"{}",
        )
        with self.assertRaisesRegex(PublicationError, "rss_artifact_format_not_supported"):
            self.prepare()
        self.artifact = ArtifactInput(
            manifest={**self.artifact.manifest, "media_type": "text/html"},
            content=b"<script>alert(1)</script>",
        )
        with self.assertRaisesRegex(PublicationError, "html_element_not_allowed"):
            self.prepare()

    def test_rejects_multiple_artifacts_and_invalid_publication_ids(self):
        with self.assertRaisesRegex(PublicationError, "rss_publication_id_invalid"):
            self.prepare("Not a valid ID")
        with self.assertRaisesRegex(PublicationError, "rss_adapter_requires_single_artifact"):
            self.adapter.prepare(
                publication_id="123e4567-e89b-42d3-a456-426614174000",
                request=self.request,
                target=self.target,
                artifacts={"one": self.artifact, "two": self.artifact},
            )

    def test_existing_feed_is_upgraded_with_channel_metadata_without_changing_items(self):
        first = self.prepare()
        root = self.parse(first.content)
        channel = root.find("channel")
        for field in ("generator", "lastBuildDate"):
            element = channel.find(field)
            if element is not None:
                channel.remove(element)
        legacy = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        upgraded = self.prepare(existing_content=legacy)
        upgraded_root = self.parse(upgraded.content)
        upgraded_channel = upgraded_root.find("channel")
        self.assertEqual(upgraded_channel.findtext("generator"), "Aiheseurain")
        self.assertIsNotNone(upgraded_channel.find("lastBuildDate"))
        self.assertFalse([element for element in upgraded_root.iter() if element.tag.split("}")[-1] == "link"])
        self.assertEqual(ET.tostring(upgraded_channel.find("item"), encoding="utf-8"), ET.tostring(channel.find("item"), encoding="utf-8"))

    def test_legacy_channel_and_item_links_are_removed(self):
        first = self.prepare()
        root = self.parse(first.content)
        channel = root.find("channel")
        legacy_channel_link = ET.Element("link")
        legacy_channel_link.text = "https://www.moomin.com/"
        channel.insert(1, legacy_channel_link)
        legacy_item_link = ET.Element("link")
        legacy_item_link.text = "https://example.com/item"
        channel.find("item").insert(0, legacy_item_link)
        legacy_atom_link = ET.Element("{http://www.w3.org/2005/Atom}link", {"href": "https://example.com/feed.xml", "rel": "self"})
        channel.insert(2, legacy_atom_link)
        legacy = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        upgraded = self.prepare("223e4567-e89b-42d3-a456-426614174000", existing_content=legacy)
        upgraded_root = self.parse(upgraded.content)
        self.assertFalse([element for element in upgraded_root.iter() if element.tag.split("}")[-1] == "link"])
        self.assertEqual(len(upgraded_root.findall("./channel/item")), 2)

    def test_legacy_channel_link_setting_is_ignored(self):
        self.target["settings"]["link"] = "https://www.moomin.com/"
        result = self.prepare()
        root = self.parse(result.content)
        self.assertFalse([element for element in root.iter() if element.tag.split("}")[-1] == "link"])

    def test_legacy_task_snapshot_with_self_url_still_publishes_without_links(self):
        self.target["settings"]["self_url"] = "https://example.com/feed.xml"
        result = self.prepare()
        channel = self.parse(result.content).find("channel")
        self.assertEqual(channel.findtext("generator"), "Aiheseurain")
        self.assertIsNotNone(channel.find("lastBuildDate"))
        self.assertFalse([element for element in self.parse(result.content).iter() if element.tag.split("}")[-1] == "link"])

    def test_path_uses_configured_topic_and_task_type_without_hardcoding(self):
        self.target["settings"]["topic_id"] = "special-topic"
        self.target["settings"]["task_type_id"] = "specialized-output"
        result = self.prepare()
        self.assertEqual(result.path, "feeds/special-topic/specialized-output.xml")


if __name__ == "__main__":
    unittest.main()
