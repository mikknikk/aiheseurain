"""Itsenäisen HTML-julkaisuadapterin turvallisuus- ja determinismitestit."""
from __future__ import annotations

import unittest

from scripts.v2_publication import ArtifactInput, PublicationError
from scripts.publication_adapters.html import HtmlPublicationAdapter, validate_html_fragment


class HtmlPublicationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = HtmlPublicationAdapter()
        self.artifact = ArtifactInput(
            manifest={
                "artifact_id": "research-report",
                "artifact_type": "html_report",
                "media_type": "text/html",
                "title": "Testiraportti",
                "description": "Lyhyt kuvaus",
                "created_at": "2026-12-02T10:00:00+02:00",
            },
            content=(
                b'<p>Johdanto &amp; tausta.</p>'
                b'<h2 id="lahteet">Lahteet</h2>'
                b'<p><a href="https://example.com/source">Alkuperainen lahde</a></p>'
            ),
        )
        self.target = {
            "id": "html-public",
            "format": "html",
            "enabled": True,
            "settings": {"language": "fi"},
        }

    def prepare(self, publication_id="123e4567-e89b-42d3-a456-426614174000", content=None, **kwargs):
        artifact = self.artifact if content is None else ArtifactInput(
            manifest=self.artifact.manifest,
            content=content,
        )
        return self.adapter.prepare(
            publication_id=publication_id,
            request={"publication_request_id": "html-report", "target_id": "html-public", "artifact_ids": ["research-report"], "topic_id": "testiaihe", "task_type": "research"},
            target=self.target,
            artifacts={"research-report": artifact},
            **kwargs,
        )

    def test_creates_deterministic_standalone_accessible_html(self):
        first = self.prepare()
        second = self.prepare()
        self.assertEqual(first, second)
        self.assertEqual(first.media_type, "text/html")
        self.assertEqual(first.path, "publications/testiaihe/research/123e4567-e89b-42d3-a456-426614174000/index.html")
        document = first.content.decode("utf-8")
        self.assertIn("<!doctype html>", document)
        self.assertIn('<html lang="fi">', document)
        self.assertIn("<h1>Testiraportti</h1>", document)
        self.assertIn('<h2 id="lahteet">Lahteet</h2>', document)
        self.assertIn('href="https://example.com/source"', document)
        self.assertIn('name="aiheseurain:publication-id"', document)
        self.assertIn('name="aiheseurain:artifact-id"', document)
        self.assertIn("Content-Security-Policy", document)
        self.assertIn("Siirry sisältöön", document)
        self.assertNotIn("<rss", document.lower())
        self.assertNotIn("<script", document.lower())

    def test_uses_name_derived_publication_slug_without_date_or_uuid(self):
        self.artifact = ArtifactInput(
            manifest={**self.artifact.manifest, "title": "Jäkälien käyttö ravintona ja ravintoaineiden lähteenä"},
            content=self.artifact.content,
        )
        result = self.adapter.prepare(
            publication_id="jakalien-kaytto-ravintona-ja-ravintoaineiden-lahteena",
            request={"topic_id": "jakalat", "task_type": "research"},
            target=self.target,
            artifacts={"research-report": self.artifact},
        )
        self.assertEqual(
            result.path,
            "publications/jakalat/research/jakalien-kaytto-ravintona-ja-ravintoaineiden-lahteena/index.html",
        )

    def test_escapes_title_and_description(self):
        self.target["settings"] = {"title": "A & B <C>", "description": "D & E"}
        document = self.prepare().content.decode("utf-8")
        self.assertIn("<title>A &amp; B &lt;C&gt;</title>", document)
        self.assertIn("<h1>A &amp; B &lt;C&gt;</h1>", document)
        self.assertIn('content="D &amp; E"', document)

    def test_includes_correction_relation_metadata(self):
        request = {
            "publication_request_id": "html-correction",
            "target_id": "html-public",
            "artifact_ids": ["research-report"],
            "supersedes_publication_id": "223e4567-e89b-42d3-a456-426614174000",
            "topic_id": "testiaihe",
            "task_type": "research",
        }
        result = self.adapter.prepare(
            publication_id="123e4567-e89b-42d3-a456-426614174000",
            request=request,
            target=self.target,
            artifacts={"research-report": self.artifact},
        )
        self.assertIn(
            'name="aiheseurain:supersedes-publication-id" content="223e4567-e89b-42d3-a456-426614174000"',
            result.content.decode("utf-8"),
        )

    def test_rejects_invalid_correction_relation_identifier(self):
        request = {"supersedes_publication_id": "NOT A VALID ID", "topic_id": "testiaihe", "task_type": "research"}
        with self.assertRaisesRegex(PublicationError, "html_supersedes_publication_id_invalid"):
            self.adapter.prepare(
                publication_id="123e4567-e89b-42d3-a456-426614174000",
                request=request,
                target=self.target,
                artifacts={"research-report": self.artifact},
            )

    def test_html_fragment_is_canonicalized(self):
        rendered = validate_html_fragment(b"<p>One &amp; two</p>")
        self.assertEqual(rendered, "<p>One &amp; two</p>")

    def test_rejects_active_elements_and_unapproved_attributes(self):
        cases = [
            (b"<script>alert(1)</script>", "html_element_not_allowed"),
            (b'<p onclick="alert(1)">bad</p>', "html_attribute_not_allowed"),
            (b'<p style="color:red">bad</p>', "html_attribute_not_allowed"),
            (b"<iframe></iframe>", "html_element_not_allowed"),
            (b"<svg><circle></circle></svg>", "html_element_not_allowed"),
            (b"<h1>Second H1</h1>", "html_fragment_h1_not_allowed"),
            (b"<!doctype html><p>fragment</p>", "html_declaration_not_allowed"),
            (b"<!-- comment --><p>text</p>", "html_comments_not_allowed"),
        ]
        for content, expected in cases:
            with self.subTest(content=content):
                with self.assertRaisesRegex(PublicationError, expected):
                    validate_html_fragment(content)

    def test_rejects_unsafe_links_and_accepts_https_mailto_and_anchors(self):
        for href in ('javascript:alert(1)', 'http://example.com', '//example.com/x', '../private'):
            with self.subTest(href=href):
                with self.assertRaisesRegex(PublicationError, "html_unsafe_url"):
                    validate_html_fragment(f'<p><a href="{href}">link</a></p>'.encode())
        safe = validate_html_fragment(
            b'<p><a href="https://example.com">HTTPS</a> '
            b'<a href="mailto:hello@example.com">Mail</a> '
            b'<a href="#section">Anchor</a></p>'
        )
        self.assertIn('href="https://example.com"', safe)
        self.assertIn('href="mailto:hello@example.com"', safe)
        self.assertIn('href="#section"', safe)

    def test_rejects_empty_link_text(self):
        with self.assertRaisesRegex(PublicationError, "html_link_text_required"):
            validate_html_fragment(b'<p><a href="https://example.com"></a></p>')

    def test_normalizes_fragment_heading_levels_for_page_hierarchy(self):
        result = self.prepare(content=b"<h3>First section</h3><p>Text</p><h5>Subsection</h5><h6>Detail</h6>")
        document = result.content.decode("utf-8")
        self.assertIn("<h1>Testiraportti</h1>", document)
        self.assertIn("<h2>First section</h2>", document)
        self.assertIn("<h3>Subsection</h3>", document)
        self.assertIn("<h4>Detail</h4>", document)

    def test_normalizes_skipped_heading_levels_instead_of_rejecting_publication(self):
        rendered = validate_html_fragment(b"<h2>Title</h2><h4>Skipped level</h4><h6>Another skip</h6>")
        self.assertEqual(rendered, "<h2>Title</h2><h3>Skipped level</h3><h4>Another skip</h4>")

    def test_rejects_malformed_html_and_duplicate_attributes(self):
        cases = [
            (b"<p>unclosed", "html_unclosed_element"),
            (b"<p><strong>x</p></strong>", "html_malformed_nesting"),
            (b'<p id="one" id="two">duplicate</p>', "html_duplicate_attribute"),
            (b"<ul><p>not a list item</p></ul>", "html_invalid_list_structure"),
        ]
        for content, expected in cases:
            with self.subTest(content=content):
                with self.assertRaisesRegex(PublicationError, expected):
                    validate_html_fragment(content)

    def test_rejects_invalid_utf8_empty_content_and_unsupported_media(self):
        with self.assertRaisesRegex(PublicationError, "html_not_utf8"):
            validate_html_fragment(b"\xff")
        with self.assertRaisesRegex(PublicationError, "html_empty_or_invalid_text"):
            validate_html_fragment(b"  ")
        self.artifact = ArtifactInput(
            manifest={**self.artifact.manifest, "media_type": "application/json"},
            content=b"{}",
        )
        with self.assertRaisesRegex(PublicationError, "html_adapter_requires_text_html"):
            self.prepare()

    def test_rejects_missing_title_invalid_settings_and_multiple_artifacts(self):
        self.artifact = ArtifactInput(
            manifest={"artifact_id": "research-report", "media_type": "text/html"},
            content=b"<p>Text</p>",
        )
        with self.assertRaisesRegex(PublicationError, "html_publication_title_required"):
            self.prepare()
        self.target["settings"] = {"unknown": "value"}
        with self.assertRaisesRegex(PublicationError, "html_target_setting_not_supported"):
            self.prepare()
        self.target["settings"] = {"title": "Title"}
        with self.assertRaisesRegex(PublicationError, "html_adapter_requires_single_artifact"):
            self.adapter.prepare(
                publication_id="123e4567-e89b-42d3-a456-426614174000",
                request={},
                target=self.target,
                artifacts={"one": self.artifact, "two": self.artifact},
            )

    def test_rejects_different_titles_that_collapse_to_same_slug(self):
        self.artifact = ArtifactInput(
            manifest={**self.artifact.manifest, "title": "Foo Bar"},
            content=b"<p>First</p>",
        )
        first = self.adapter.prepare(
            publication_id="foo-bar",
            request={"topic_id": "testiaihe", "task_type": "research"},
            target=self.target,
            artifacts={"research-report": self.artifact},
        )
        self.artifact = ArtifactInput(
            manifest={**self.artifact.manifest, "title": "Foo-Bar"},
            content=b"<p>Different research</p>",
        )
        with self.assertRaisesRegex(PublicationError, "html_publication_slug_collision"):
            self.adapter.prepare(
                publication_id="foo-bar",
                request={"topic_id": "testiaihe", "task_type": "research"},
                target=self.target,
                artifacts={"research-report": self.artifact},
                existing_content=first.content,
            )

    def test_stable_html_publication_id_reuses_path_for_later_expansion(self):
        first = self.prepare("123e4567-e89b-42d3-a456-426614174000")
        correction = self.prepare("223e4567-e89b-42d3-a456-426614174000")
        self.assertNotEqual(first.path, correction.path)
        self.assertNotEqual(first.content, correction.content)
        retry = self.prepare(existing_content=first.content)
        self.assertEqual(retry.content, first.content)
        self.artifact = ArtifactInput(
            manifest=self.artifact.manifest,
            content=b"<p>Expanded research with new findings.</p>",
        )
        expanded = self.prepare(existing_content=first.content)
        self.assertEqual(expanded.path, first.path)
        self.assertNotEqual(expanded.content, first.content)


if __name__ == "__main__":
    unittest.main()
