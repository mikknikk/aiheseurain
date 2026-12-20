#!/usr/bin/env python3
"""Detect new publications and screenings; enqueue matching shared rules.

Run after a complete deploy. The first run establishes a baseline.
"""
import argparse
import json
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path


def schema(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS notification_seen (
        event_key TEXT PRIMARY KEY
    );
    CREATE TABLE IF NOT EXISTS notification_state (
        name TEXT PRIMARY KEY, value TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS notification_rules (
        id INTEGER PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 1,
        event_type TEXT NOT NULL, topic_id TEXT, channel TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS notification_queue (
        id INTEGER PRIMARY KEY, event_key TEXT NOT NULL, channel TEXT NOT NULL,
        payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
        attempts INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(event_key, channel)
    );
    """)


def events(feeds, data):
    for path in sorted(feeds.glob("*/*.xml")):
        root = ET.parse(path).getroot()
        for item in root.findall("./channel/item"):
            guid = item.findtext("guid")
            if not guid:
                continue
            yield ("publication-created:" + guid, "publication-created", path.parent.name,
                   {"guid": guid, "topic_id": path.parent.name, "task_type_id": path.stem,
                    "title": item.findtext("title"), "link": item.findtext("link")})
    for path in sorted(data.glob("*/screenings.json")):
        registry = json.loads(path.read_text(encoding="utf-8"))
        if registry.get("schema_version") != "2.0":
            continue
        topic = registry["topic_id"]
        screened_films = set()
        for screening in registry["screenings"].values():
            sid = screening.get("screening_id")
            fid = screening.get("film_id")
            if not sid or not fid or screening.get("status") != "scheduled":
                continue
            screened_films.add(fid)
            film = registry["films"].get(fid, {})
            yield ("screening-created:" + topic + ":" + sid, "screening-created", topic,
                   {"topic_id": topic, "screening_id": sid, "film_id": fid, "film": film,
                    "screening": screening, "venue": registry["venues"].get(screening.get("venue_id"), {})})
        for fid in sorted(screened_films):
            film = registry["films"].get(fid, {})
            yield ("movie-first-screening:" + topic + ":" + fid, "movie-first-screening", topic,
                   {"topic_id": topic, "film_id": fid, "film": film})


def process(db, feeds, data):
    # Collect and parse everything before committing any changes.
    observed = list(events(feeds, data))
    with db:
        initialized = db.execute("SELECT 1 FROM notification_state WHERE name='initialized'").fetchone()
        rules = db.execute("SELECT event_type, topic_id, channel FROM notification_rules WHERE enabled=1").fetchall()
        for key, kind, topic, payload in observed:
            inserted = db.execute("INSERT OR IGNORE INTO notification_seen(event_key) VALUES (?)", (key,)).rowcount
            if not inserted or not initialized:
                continue
            channels = {channel for event_type, topic_id, channel in rules
                        if event_type == kind and (not topic_id or topic_id == topic)}
            for channel in channels:
                db.execute("INSERT OR IGNORE INTO notification_queue(event_key,channel,payload) VALUES (?,?,?)",
                           (key, channel, json.dumps(payload, ensure_ascii=False)))
        db.execute("INSERT OR IGNORE INTO notification_state(name,value) VALUES ('initialized','1')")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--feeds", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    args = parser.parse_args()
    if not args.database.is_file() or not args.feeds.is_dir() or not args.data.is_dir():
        parser.error("Database and both source directories must already exist")
    with sqlite3.connect(args.database, timeout=5) as db:
        schema(db)
        process(db, args.feeds, args.data)


if __name__ == "__main__":
    main()
