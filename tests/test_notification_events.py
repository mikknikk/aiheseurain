import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "notification_events.py"
SPEC = importlib.util.spec_from_file_location("notification_events", str(SCRIPT))
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class NotificationEventTests(unittest.TestCase):

    def test_monitor_rule_only_matches_its_publication_monitor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            feeds = root / "feeds"
            data = root / "data"
            (feeds / "uutiset").mkdir(parents=True)
            data.mkdir()
            (feeds / "uutiset" / "news-report.xml").write_text(
                """<?xml version="1.0" encoding="UTF-8"?>
                <rss version="2.0"><channel>
                  <item><title>Eurooppa</title><guid>urn:monitor:europe</guid>
                    <pubDate>Thu, 25 Dec 2026 10:00:00 +0200</pubDate>
                    <category domain="monitor">uutiset-eurooppa</category></item>
                  <item><title>Aasia</title><guid>urn:monitor:asia</guid>
                    <pubDate>Thu, 25 Dec 2026 10:00:00 +0200</pubDate>
                    <category domain="monitor">uutiset-aasia</category></item>
                </channel></rss>""",
                encoding="utf-8",
            )
            db = __import__("sqlite3").connect(":memory:")
            MODULE.schema(db)
            db.execute(
                "INSERT INTO notification_rules(enabled,event_type,topic_id,channel,monitor_id) VALUES (1,?,?,?,?)",
                ("publication-created", "uutiset", "discord:test", "uutiset-eurooppa"),
            )
            MODULE.process(db, feeds, data)
            rows = db.execute("SELECT event_key,payload FROM notification_queue").fetchall()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][0], "publication-created:urn:monitor:europe")
            self.assertEqual(__import__("json").loads(rows[0][1])["monitor_id"], "uutiset-eurooppa")
            db.close()

    def test_tv_streaming_entries_create_notification_events(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            feeds = root / "feeds"
            data = root / "data"
            feeds.mkdir()
            topic = data / "muumit"
            topic.mkdir(parents=True)
            (topic / "tv-broadcasts.json").write_text(__import__("json").dumps({
                "schema_version": "2.0", "topic_id": "muumit",
                "programs": {"p1": {"title": "Muumit"}},
                "streaming_services": {"areena": {"name": "Yle Areena"}},
                "broadcasts": {},
                "streaming": {
                    "one": {"streaming_id": "stream-1", "program_id": "p1", "service_id": "areena",
                            "available_from": "2027-01-02T18:00:00+02:00",
                            "available_until": "2099-02-02T18:00:00+02:00",
                            "observed_at": "2026-12-26T20:00:00+02:00"}
                }
            }), encoding="utf-8")
            observed = list(MODULE.events(feeds, data))
            self.assertEqual(len(observed), 1)
            key, kind, event_topic, payload = observed[0]
            self.assertEqual(key, "tv-streaming-created:muumit:stream-1:2027-01-02T18:00:00+02:00:2099-02-02T18:00:00+02:00")
            self.assertEqual(kind, "tv-broadcast-created")
            self.assertEqual(event_topic, "muumit")
            self.assertEqual(payload["service"]["name"], "Yle Areena")

    def test_streaming_notification_baseline_skips_preexisting_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            feeds = root / "feeds"
            data = root / "data"
            feeds.mkdir()
            topic = data / "muumit"
            topic.mkdir(parents=True)
            registry = {
                "schema_version": "2.0", "topic_id": "muumit",
                "programs": {"p": {"title": "Muumit"}},
                "streaming_services": {"areena": {"name": "Yle Areena"}},
                "broadcasts": {}, "streaming": {
                    "old": {"streaming_id": "old", "program_id": "p", "service_id": "areena",
                            "available_from": "2027-01-02T18:00:00+02:00",
                            "available_until": "2099-02-02T18:00:00+02:00",
                            "observed_at": "2026-12-26T18:00:00+02:00"},
                    "new": {"streaming_id": "new", "program_id": "p", "service_id": "areena",
                            "available_from": "2027-01-03T18:00:00+02:00",
                            "available_until": "2099-02-03T18:00:00+02:00",
                            "observed_at": "2026-12-26T21:00:00+02:00"}
                }
            }
            (topic / "tv-broadcasts.json").write_text(__import__("json").dumps(registry), encoding="utf-8")
            db = __import__("sqlite3").connect(":memory:")
            MODULE.schema(db)
            db.execute("INSERT INTO notification_rules(enabled,event_type,topic_id,channel) VALUES (1,?,?,?)",
                       ("tv-broadcast-created", "muumit", "discord:test"))
            baseline = MODULE.parse_iso_datetime("2026-12-26T19:00:00+02:00").timestamp()
            db.execute("INSERT INTO notification_state(name,value) VALUES ('tv-streaming-baseline',?)",
                       (str(baseline),))
            MODULE.process(db, feeds, data)
            rows = db.execute("SELECT payload FROM notification_queue").fetchall()
            self.assertEqual(len(rows), 1)
            self.assertEqual(__import__("json").loads(rows[0][0])["streaming_id"], "new")
            db.close()

    def test_content_encoded_is_not_exposed_as_notification_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            feeds = root / "feeds"
            data = root / "data"
            (feeds / "uutiset").mkdir(parents=True)
            data.mkdir()
            (feeds / "uutiset" / "news-report.xml").write_text(
                """<?xml version="1.0" encoding="UTF-8"?>
                <rss version="2.0"
                     xmlns:content="http://purl.org/rss/1.0/modules/content/"
                     xmlns:dc="http://purl.org/dc/elements/1.1/">
                  <channel><item>
                    <title>Uutisraportti</title>
                    <link>https://example.test/article</link>
                    <description>Lyhyt kuvaus</description>
                    <guid isPermaLink="false">urn:example:1</guid>
                    <pubDate>Thu, 25 Dec 2026 00:46:00 +0200</pubDate>
                    <dc:creator>Toimitus</dc:creator>
                    <content:encoded><![CDATA[<h2>Artikkelin koko sisältö</h2><p>Tekstiä</p>]]></content:encoded>
                  </item></channel>
                </rss>""",
                encoding="utf-8",
            )
            observed = list(MODULE.events(feeds, data))
            self.assertEqual(len(observed), 1)
            payload = observed[0][3]
            self.assertEqual(payload["title"], "Uutisraportti")
            self.assertEqual(payload["description"], "Lyhyt kuvaus")
            self.assertEqual(payload["creator"], "Toimitus")
            self.assertNotIn("encoded", payload)
            self.assertNotIn("content", payload)
            self.assertEqual(payload["metadata_fields"], [{"name": "dc_creator", "value": "Toimitus"}])
            self.assertEqual(payload["rss_metadata"], [])


if __name__ == "__main__":
    unittest.main()
