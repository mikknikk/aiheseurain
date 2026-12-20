#!/usr/bin/env python3
"""Deliver queued notifications. Channel settings are private server configuration."""
import argparse
import json
import sqlite3
import urllib.request
from pathlib import Path


def send(channel, payload, config, test_dir, queue_id, force_test=False):
    title = payload.get("title") or payload.get("film", {}).get("title") or payload.get("film_id") or "Aiheseurain"
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    name = channel.split(":", 1)[1] if channel.startswith("discord:") else None
    url = config.get("discord_webhooks", {}).get(name) if name else None
    if force_test or channel == "testi" or name == "testi" or url == "testi":
        test_dir.mkdir(parents=True, exist_ok=True)
        target = test_dir / ("notification-" + str(queue_id) + ".json")
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps({"channel": channel, "content": (str(title) + "\n" + body)[:1900], "payload": payload}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(target)
        return "test"
    if channel.startswith("discord:"):
        if not url:
            raise ValueError("Missing Discord webhook")
        data = json.dumps({"content": (str(title) + "\n" + body)[:1900], "allowed_mentions": {"parse": []}}).encode()
        request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "Aiheseurain/1.0"})
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()
    else:
        raise ValueError("Unknown notification channel")
    return "sent"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("Database must already exist")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    with sqlite3.connect(args.database, timeout=5) as db:
        # Serialize workers, including the delivery attempt.
        db.execute("BEGIN IMMEDIATE")
        test_dir = args.config.parent / "test_notifications"
        # Test records remain in the queue; recreate deleted files locally only.
        tests = db.execute("SELECT id,channel,payload FROM notification_queue WHERE status='test' ORDER BY id").fetchall()
        for ident, channel, payload in tests:
            if not (test_dir / ("notification-" + str(ident) + ".json")).is_file():
                send(channel, json.loads(payload), config, test_dir, ident, force_test=True)
        rows = db.execute("SELECT id,channel,payload FROM notification_queue WHERE status='pending' ORDER BY id LIMIT 20").fetchall()
        for ident, channel, payload in rows:
            try:
                result = send(channel, json.loads(payload), config, args.config.parent / "test_notifications", ident)
            except Exception:
                db.execute("UPDATE notification_queue SET attempts=attempts+1, status=CASE WHEN attempts+1>=5 THEN 'failed' ELSE 'pending' END WHERE id=?", (ident,))
            else:
                db.execute("UPDATE notification_queue SET attempts=attempts+1,status=? WHERE id=?", (result, ident))


if __name__ == "__main__":
    main()
