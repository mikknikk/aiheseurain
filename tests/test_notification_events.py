import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "notification_events.py"
SPEC = importlib.util.spec_from_file_location("notification_events", str(SCRIPT))
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class NotificationEventTests(unittest.TestCase):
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
            self.assertEqual(payload["rss_metadata"], [{"name": "guid.isPermaLink", "value": "false"}])


if __name__ == "__main__":
    unittest.main()
