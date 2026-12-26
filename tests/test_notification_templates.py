import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "send_notifications.py"
SPEC = importlib.util.spec_from_file_location("send_notifications", str(SCRIPT))
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class NotificationTemplateTests(unittest.TestCase):

    def test_saved_previous_combined_tv_default_is_upgraded(self):
        import sqlite3
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE notification_templates (event_type TEXT PRIMARY KEY, template TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        previous = (
            "**TV-esitykset ja suoratoistosisällöt**\n"
            "{{#programs}}**{{title}}**\n"
            "{{#broadcasts}}- {{broadcast.date}}{{#broadcast.time}} klo {{broadcast.time}}{{/broadcast.time}}"
            "{{#channel.name}} – *{{channel.name}}*{{/channel.name}}"
            "{{#broadcast.episode}} · {{broadcast.episode}}{{/broadcast.episode}}"
            "{{#broadcast.urls.broadcast}} · [Ohjelmatiedot]({{broadcast.urls.broadcast}}){{/broadcast.urls.broadcast}}\n"
            "{{/broadcasts}}"
            "{{#streaming_items}}- *{{service.name}}*{{#streaming.episode}} · {{streaming.episode}}{{/streaming.episode}}"
            "{{#streaming.available_from_display}} · Saataville: {{streaming.available_from_display}}{{/streaming.available_from_display}}"
            "{{#streaming.available_until_display}} · Poistuu: {{streaming.available_until_display}}{{/streaming.available_until_display}}"
            "{{#streaming.urls.program}} · [Ohjelmasivu]({{streaming.urls.program}}){{/streaming.urls.program}}"
            "{{#streaming.urls.streaming}} · [Katso]({{streaming.urls.streaming}}){{/streaming.urls.streaming}}\n"
            "{{/streaming_items}}{{/programs}}"
        )
        db.execute("INSERT INTO notification_templates(event_type, template) VALUES (?, ?)", ("tv-broadcast-created", previous))
        templates = MODULE.load_templates(db)
        self.assertIn("{{#program.imdb_url}}", templates["tv-broadcast-created"])
        self.assertIn("{{#program.letterboxd_url}}", templates["tv-broadcast-created"])
        db.close()

    def test_nested_sections_and_missing_values(self):
        template = "{{#movies}}**{{title}}**{{#cities}} {{name}}:{{#screenings}} {{time}}/{{missing}}{{/screenings}}{{/cities}}{{/movies}}"
        context = {"movies": [{"title": "Film", "cities": [{"name": "Helsinki", "screenings": [{"time": "18:00"}]}]}]}
        self.assertEqual(MODULE.render_template(template, context), "**Film** Helsinki: 18:00/")

    def test_tv_broadcast_local_date_and_time(self):
        payload = {
            "program": {"title": "Esimerkki"},
            "channel": {"name": "Yle TV1"},
            "broadcast": {"starts_at": "2027-01-02T16:30:00Z", "episode": "Jakso 1",
                          "urls": {"broadcast": "https://example.test/tv"}},
        }
        content = MODULE.render_notification("tv-broadcast-created", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertIn("2.1.2027 klo 18:30 – *Yle TV1*", content)
        self.assertIn("Jakso 1", content)
        self.assertIn("[Ohjelmatiedot](https://example.test/tv)", content)
        self.assertNotIn("2027-01-02T", content)

    def test_tv_broadcast_grouping(self):
        def payload(pid, title, start, episode):
            return {"program_id": pid, "program": {"title": title}, "channel": {"name": "TV"},
                    "broadcast": {"starts_at": start, "episode": episode}}
        items = [payload("b", "Beta", "2027-01-03T12:00:00Z", "B1"),
                 payload("a", "Alfa", "2027-01-04T12:00:00Z", "A2"),
                 payload("a", "Alfa", "2027-01-02T12:00:00Z", "A1")]
        content = MODULE.render_notification("tv-broadcast-created", items, MODULE.DEFAULT_TEMPLATES)
        self.assertEqual(content.count("**Alfa**"), 1)
        self.assertLess(content.index("**Alfa**"), content.index("A1"))
        self.assertLess(content.index("A1"), content.index("A2"))
        self.assertLess(content.index("A2"), content.index("**Beta**"))
        self.assertLess(content.index("**Beta**"), content.index("B1"))

    def test_tv_streaming_grouping_and_availability_dates(self):
        payloads = [
            {"program": {"title": "Muumit"}, "service": {"name": "Yle Areena"},
             "streaming": {"program_id": "muumit", "episode": "Jakso 2",
                           "available_from": "2027-01-03T16:00:00Z",
                           "available_until": "2027-02-03T16:00:00Z",
                           "urls": {"program": "https://areena.yle.fi/2"}}},
            {"program": {"title": "Muumit"}, "service": {"name": "Yle Areena"},
             "streaming": {"program_id": "muumit", "episode": "Jakso 1",
                           "available_from": "2027-01-02T16:00:00Z",
                           "available_until": None}},
        ]
        content = MODULE.render_notification("tv-streaming-created", payloads, MODULE.DEFAULT_TEMPLATES)
        self.assertEqual(content.count("**Muumit**"), 1)
        self.assertIn("Saataville: 2.1.2027 klo 18:00", content)
        self.assertIn("Poistuu: 3.2.2027 klo 18:00", content)
        self.assertLess(content.index("Jakso 1"), content.index("Jakso 2"))
        self.assertIn("[Ohjelmasivu](https://areena.yle.fi/2)", content)
        self.assertIn("Saataville: 3.1.2027 klo 18:00", content)
        self.assertIn("*Yle Areena*", content)

    def test_tv_notification_combines_broadcasts_and_streaming(self):
        payloads = [
            {"program_id": "p1", "program": {"title": "Muumit"},
             "channel": {"name": "Yle TV1"},
             "broadcast": {"starts_at": "2027-01-02T16:00:00Z", "episode": "TV-jakso"}},
            {"program_id": "p1", "program": {"title": "Muumit"},
             "service": {"name": "Yle Areena"},
             "streaming": {"program_id": "p1", "episode": "Areena-jakso",
                           "available_from": "2027-01-03T16:00:00Z",
                           "available_until": "2027-02-03T16:00:00Z",
                           "urls": {"streaming": "https://areena.yle.fi/1"}}},
        ]
        content = MODULE.render_notification("tv-broadcast-created", payloads, MODULE.DEFAULT_TEMPLATES)
        self.assertIn("TV-jakso", content)
        self.assertIn("Areena-jakso", content)
        self.assertIn("Yle TV1", content)
        self.assertIn("Yle Areena", content)
        self.assertIn("Saataville: 3.1.2027 klo 18:00", content)
        self.assertIn("Poistuu: 3.2.2027 klo 18:00", content)
        self.assertEqual(content.count("**Muumit**"), 1)
        self.assertLess(content.index("TV-jakso"), content.index("Areena-jakso"))
        self.assertEqual(content.count("TV-jakso"), 1)
        self.assertEqual(content.count("Areena-jakso"), 1)

    def test_tv_notification_includes_program_reference_links(self):
        payload = {
            "program_id": "tmdb-123",
            "program": {"title": "Esimerkkisarja", "tmdb_id": 123, "imdb_id": "tt456"},
            "channel": {"name": "Yle TV1"},
            "broadcast": {"starts_at": "2027-01-02T16:00:00Z"},
        }
        content = MODULE.render_notification("tv-broadcast-created", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertIn("[TMDB](https://www.themoviedb.org/movie/123)", content)
        self.assertIn("[IMDb](https://www.imdb.com/title/tt456/)", content)
        self.assertIn("[Letterboxd](https://letterboxd.com/tmdb/123)", content)

    def test_screening_group_order_and_hall(self):
        payloads = [
            {"topic_id": "films", "film_id": "z", "film": {"title": "Zeta"}, "screening": {"date": "2026-12-25", "time": "19:00", "room": "Sali 3"}, "venue": {"name": "Scala", "city": "Turku"}},
            {"topic_id": "films", "film_id": "a", "film": {"title": "Alfa"}, "screening": {"date": "2026-12-25", "time": "20:00", "room": "Sali 2"}, "venue": {"name": "Rex", "city": "Helsinki"}},
            {"topic_id": "films", "film_id": "a", "film": {"title": "Alfa"}, "screening": {"date": "2026-12-24", "time": "18:00", "room": "Sali 1"}, "venue": {"name": "Kino", "city": "Helsinki"}},
        ]
        content = MODULE.render_notification("screening-created", payloads, MODULE.DEFAULT_TEMPLATES)
        self.assertLess(content.index("Alfa"), content.index("Zeta"))
        self.assertLess(content.index("24"), content.index("25"))
        self.assertIn("Kino, Sali 1", content)
        self.assertIn("Helsinki", content)
        self.assertIn("Turku", content)


    def test_tv_series_uses_tvdb_path_and_no_letterboxd_link(self):
        payload = {
            "program": {"title": "Esimerkkisarja", "media_type": "tv", "tmdb_id": 123, "imdb_id": "tt456"},
            "channel": {"name": "Yle TV1"},
            "broadcast": {"starts_at": "2027-01-02T16:00:00Z"},
        }
        content = MODULE.render_notification("tv-broadcast-created", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertIn("[TMDB](https://www.themoviedb.org/tv/123)", content)
        self.assertIn("[IMDb](https://www.imdb.com/title/tt456/)", content)
        self.assertNotIn("Letterboxd", content)
    def test_screening_language_and_subtitle_template_fields(self):
        payload = {
            "topic_id": "films", "film_id": "a", "film": {"title": "Alfa"},
            "screening": {
                "starts_at": "2026-12-25T18:00:00+02:00",
                "language": {"dialogue": "hi", "subtitles": ["fi", "en"]}
            },
            "venue": {"name": "Kino", "city": "Helsinki"}
        }
        template = "{{#movies}}{{#cities}}{{#screenings}}{{dialogue_language}}|{{subtitle_languages}}{{/screenings}}{{/cities}}{{/movies}}"
        content = MODULE.render_template(template, MODULE.screening_context([payload]))
        self.assertEqual(content, "hindi|suomi, englanti")

    def test_default_screening_template_includes_optional_languages(self):
        payload = {
            "topic_id": "films", "film_id": "a", "film": {"title": "Alfa"},
            "screening": {
                "date": "2026-12-25", "time": "18:00",
                "language": {"dialogue": "hi", "subtitles": ["fi"]}
            },
            "venue": {"name": "Kino", "city": "Helsinki"}
        }
        content = MODULE.render_notification("screening-created", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertIn(" – hindi (tekstitys: suomi)", content)


    def test_film_reference_urls_are_template_variables(self):
        payload = {
            "topic_id": "films", "film_id": "a",
            "film": {"title": "Alfa", "tmdb_id": 123, "imdb_id": "tt456"},
            "screening": {"date": "2026-12-25"},
            "venue": {"name": "Kino", "municipality": "Helsinki"}
        }
        screening_template = "{{#movies}}{{title}}: {{#film.letterboxd_url}}LB={{film.letterboxd_url}} {{/film.letterboxd_url}}{{#film.tmdb_url}}TMDb={{film.tmdb_url}} {{/film.tmdb_url}}{{#film.imdb_url}}IMDb={{film.imdb_url}}{{/film.imdb_url}}{{/movies}}"
        content = MODULE.render_notification("screening-created", [payload], {"screening-created": screening_template})
        self.assertEqual(content, "Alfa: LB=https://letterboxd.com/tmdb/123 TMDb=https://www.themoviedb.org/movie/123 IMDb=https://www.imdb.com/title/tt456/")

    def test_missing_film_identifiers_hide_optional_link_sections(self):
        payload = {
            "topic_id": "films", "film_id": "a", "film": {"title": "Alfa"},
            "screening": {"date": "2026-12-25"}, "venue": {"name": "Kino"}
        }
        template = "{{#movies}}{{title}}{{#film.letterboxd_url}} LB{{/film.letterboxd_url}}{{#film.tmdb_url}} TMDb{{/film.tmdb_url}}{{#film.imdb_url}} IMDb{{/film.imdb_url}}{{/movies}}"
        content = MODULE.render_notification("screening-created", [payload], {"screening-created": template})
        self.assertEqual(content, "Alfa")

    def test_screening_status_notification_templates(self):
        payload = {
            "topic_id": "films", "film_id": "a", "film": {"title": "Alfa"},
            "screening": {"date": "2026-12-25", "time": "18:00", "urls": {"screening": "https://example.test/show"}},
            "venue": {"name": "Kino", "city": "Helsinki"}
        }
        cancelled = MODULE.render_notification("screening-cancelled", [payload], MODULE.DEFAULT_TEMPLATES)
        unconfirmed = MODULE.render_notification("screening-unconfirmed", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertIn("Näytös peruttu: Alfa", cancelled)
        self.assertIn("https://example.test/show", cancelled)
        self.assertIn("vahvistamattomaksi: Alfa", unconfirmed)
        self.assertIn("ei ole tällä hetkellä vahvistettu", unconfirmed)

    def test_test_webhook_writes_rendered_markdown(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            result = MODULE.send(
                "discord:testi",
                {"title": "Testi"},
                {"discord_webhooks": {"testi": "testi"}},
                Path(directory),
                42,
                content="**Testi-ilmoitus**\nHelsinki",
            )
            self.assertEqual(result, "test")
            markdown = Path(directory) / "notification-42.md"
            self.assertTrue(markdown.is_file())
            self.assertEqual(markdown.read_text(encoding="utf-8"), "**Testi-ilmoitus**\nHelsinki\n")
            self.assertFalse((Path(directory) / "notification-42.json").exists())

    def test_publication_template_has_profiles_finnish_date_and_reader_link(self):
        payload = {
            "title": "Julkaisu A", "topic_id": "muumit", "task_type_id": "news-report",
            "published_at": "Wed, 24 Dec 2026 10:00:00 +0200", "author": "Toimittaja",
            "description": "Kuvausteksti", "guid": "urn:a", "link": "https://example.test/a",
            "categories": ["Uutiset", "Media"], "profiles": ["toimittajat", "analyytikot"],
            "metadata_fields": [{"name": "dc_rights", "value": "CC BY"}]
        }
        content = MODULE.render_notification("publication-created", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertIn("Uusi julkaisu", content)
        self.assertNotIn("Uudet julkaisut", content)
        self.assertIn("Julkaisu A", content)
        self.assertIn("**Aihe:** muumit", content)
        self.assertIn("**Tehtävätyyppi:** news-report", content)
        self.assertIn("**Profiilit:** toimittajat, analyytikot", content)
        self.assertIn("24.12.2026 klo 10.00", content)
        self.assertIn("Avaa julkaisu Lukijassa", content)
        self.assertNotIn("CC BY", content)
        publication = MODULE.publication_context([payload])["publications"][0]
        self.assertEqual(publication["metadata_fields"], [{"name": "dc_rights", "value": "CC BY"}])
        self.assertNotIn("urn:a", content)
        self.assertNotIn("GUID", content)
        self.assertNotIn("{{", content)



    def test_publication_source_and_non_finnish_language_are_shown(self):
        payload = {"title": "Julkaisu", "dc_source": "Reuters", "dc_language": "en"}
        content = MODULE.render_notification("publication-created", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertIn("Lähde:** Reuters", content)
        self.assertIn("Kieli:** en", content)

    def test_finnish_language_is_not_repeated_in_default_notification(self):
        payload = {"title": "Julkaisu", "dc_language": "fi"}
        content = MODULE.render_notification("publication-created", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertNotIn("Kieli:", content)

    def test_publication_metadata_omits_encoded_article_body(self):
        payload = {
            "title": "Julkaisu", "topic_id": "uutiset", "task_type_id": "news-report",
            "metadata_fields": [
                {"name": "encoded", "value": "<h2>Koko artikkeli</h2>"},
                {"name": "content_encoded", "value": "<p>Koko artikkeli</p>"},
                {"name": "dc_rights", "value": "CC BY"},
            ],
        }
        content = MODULE.render_notification("publication-created", [payload], MODULE.DEFAULT_TEMPLATES)
        self.assertNotIn("Koko artikkeli", content)
        self.assertNotIn("encoded", content)
        self.assertNotIn("CC BY", content)

    def test_legacy_publication_url_uses_reader_when_source_missing(self):
        payload = {"title": "Julkaisu", "topic_id": "uutiset",
                   "task_type_id": "news-report", "guid": "urn:test"}
        content = MODULE.render_notification("publication-created", [payload],
            {"publication-created": "[Avaa julkaisu]({{url}})"})
        self.assertIn("https://aiheseurain.mikko.click/lukija/?topic=uutiset", content)
        self.assertIn("guid=urn%3Atest", content)

    def test_admin_publication_template_uses_single_item_fields(self):
        payload = {"title": "Julkaisu A", "topic_id": "muumit",
                   "task_type_id": "news-report", "guid": "urn:a",
                   "link": "https://example.test/a", "description": "Kuvaus"}
        template = "**{{title}}**\\n{{#description}}{{description}}\\n{{/description}}**Aihe:** {{topic_id}} · **Tehtävätyyppi:** {{task_type_id}}\\n{{#link}}[Avaa julkaisu]({{link}}){{/link}}"
        content = MODULE.render_notification("publication-created", [payload], {"publication-created": template})
        self.assertIn("Julkaisu A", content)
        self.assertIn("Kuvaus", content)
        self.assertIn("Aihe:** muumit", content)
        self.assertIn("Tehtävätyyppi:** news-report", content)
        self.assertIn("https://example.test/a", content)

    def test_publication_reader_link_targets_the_exact_article(self):
        payload = {
            "title": "Julkaisu A", "topic_id": "muumit", "task_type_id": "news-report",
            "guid": "urn:julkaisu: ääkköset & muut"
        }
        publication = MODULE.publication_context([payload])["publications"][0]
        self.assertEqual(
            publication["reader_url"],
            "https://aiheseurain.mikko.click/lukija/?topic=muumit&type=news-report&guid=urn%3Ajulkaisu%3A+%C3%A4%C3%A4kk%C3%B6set+%26+muut",
        )
        template = "{{#publications}}{{#reader_url}}[Avaa julkaisu Lukijassa]({{reader_url}}){{/reader_url}}{{/publications}}"
        content = MODULE.render_notification("publication-created", [payload], {"publication-created": template})
        self.assertIn("guid=urn%3Ajulkaisu%3A", content)

    def test_publication_without_guid_has_no_reader_link(self):
        publication = MODULE.publication_context([{"title": "Ilman tunnistetta"}])["publications"][0]
        self.assertEqual(publication["reader_url"], "")


if __name__ == "__main__":
    unittest.main()
