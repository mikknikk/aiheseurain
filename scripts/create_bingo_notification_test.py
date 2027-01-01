#!/usr/bin/env python3
"""Create one clearly marked bingo notification preview in the test channel."""
import argparse
import sqlite3
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import send_notifications


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--test-id", required=True)
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("Database must already exist")

    payload = {
        "topic_id": "tulevaisuus",
        "monitor_id": "tulevaisuus_bingo-monitor_tulevaisuusbingo-2027",
        "event_id": "bingo-notification-test",
        "statement": "USA:n ja EU:n välinen kauppasota pahenee",
        "fulfillment": {
            "occurred_at": "2027-01-02T12:34:00+02:00",
            "occurred_at_precision": "estimated",
            "confirmed_at": "2027-01-02T13:00:00+02:00",
            "sources": [{
                "url": "https://example.com/bingo-test-source",
                "title": "Testilähde – esimerkkilinkki",
                "publisher": "Aiheseurainin testiaineisto",
                "published_at": "2027-01-02T12:45:00+02:00",
                "accessed_at": "2027-01-02T13:00:00+02:00",
                "role": "primary"
            }]
        }
    }

    with sqlite3.connect(str(args.database), timeout=5) as db:
        templates = send_notifications.load_templates(db)
        content = send_notifications.render_notification(
            "bingo-event-fulfilled", [payload], templates
        )
        content = "**TESTI – esimerkkisisältö, ei todellinen toteutuminen.**\\n\\n" + content
        db.execute("""CREATE TABLE IF NOT EXISTS notification_messages (
            id INTEGER PRIMARY KEY,
            message_key TEXT NOT NULL UNIQUE,
            event_type TEXT NOT NULL,
            channel TEXT NOT NULL,
            topic_id TEXT,
            content TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            queue_ids TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            sent_at TEXT,
            attempts INTEGER NOT NULL DEFAULT 0
        )""")
        message_key = "bingo-notification-test|discord:testi|" + args.test_id
        db.execute(
            """INSERT OR IGNORE INTO notification_messages
               (message_key,event_type,channel,topic_id,content,status,queue_ids)
               VALUES (?,?,?,?,?,'test','[]')""",
            (message_key, "bingo-event-fulfilled", "discord:testi", "tulevaisuus", content)
        )
        row = db.execute(
            "SELECT id,content FROM notification_messages WHERE message_key=?",
            (message_key,)
        ).fetchone()
        if not row:
            raise RuntimeError("Test notification was not stored")
        message_id, stored_content = row
        db.commit()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    target = args.output_dir / ("notification-" + str(message_id) + ".md")
    temporary = target.with_suffix(".tmp")
    temporary.write_text(stored_content.rstrip() + "\\n", encoding="utf-8")
    temporary.replace(target)
    print("BINGO_NOTIFICATION_TEST_CREATED", message_id, str(target))


if __name__ == "__main__":
    main()
