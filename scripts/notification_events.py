#!/usr/bin/env python3
"""Detect new publications, TV broadcasts, streaming availability and screenings; enqueue matching shared rules.

Run after a complete deploy. Rule time limits and seen events control delivery.
"""
import argparse
from datetime import datetime
from email.utils import parsedate_to_datetime
import os
import time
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
    # Legacy baselines are no longer used. Remove only those state entries.
    if db.execute("SELECT 1 FROM notification_state WHERE name LIKE 'baseline:%' LIMIT 1").fetchone():
        db.execute("DELETE FROM notification_state WHERE name LIKE 'baseline:%'")
    columns = {row[1] for row in db.execute("PRAGMA table_info(notification_rules)")}
    if "publication_after" not in columns:
        db.execute("ALTER TABLE notification_rules ADD COLUMN publication_after TEXT")
    if "screening_after" not in columns:
        db.execute("ALTER TABLE notification_rules ADD COLUMN screening_after TEXT")
    if "monitor_id" not in columns:
        db.execute("ALTER TABLE notification_rules ADD COLUMN monitor_id TEXT")
    # Streaming belongs to the existing TV notification rule, not a separate rule.
    db.execute("UPDATE notification_rules SET event_type='tv-broadcast-created' WHERE event_type='tv-streaming-created'")


def screening_is_future(screening):
    """Return whether a screening has a parseable future start time in Helsinki."""
    value = None
    for key in ("starts_at", "start_at", "start_time", "datetime", "date_time"):
        if screening.get(key):
            value = screening[key]
            break
    if not value and screening.get("date") and screening.get("time"):
        value = str(screening["date"]) + "T" + str(screening["time"])
    if not value:
        return False
    try:
        iso_value = str(value).replace("Z", "+00:00")
        # Python 3.6's strptime requires offsets without the colon.
        if len(iso_value) >= 6 and iso_value[-6] in "+-" and iso_value[-3] == ":":
            iso_value = iso_value[:-3] + iso_value[-2:]
        try:
            start = datetime.fromisoformat(iso_value)
        except (AttributeError, ValueError):
            # datetime.fromisoformat was added in Python 3.7 and had limited
            # ISO-8601 support initially. Keep compatibility with older hosts.
            start = None
            for pattern in (
                "%Y-%m-%dT%H:%M:%S.%f%z",
                "%Y-%m-%dT%H:%M:%S%z",
                "%Y-%m-%d %H:%M:%S%z",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M",
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d",
            ):
                try:
                    start = datetime.strptime(iso_value, pattern)
                    break
                except ValueError:
                    continue
            if start is None:
                return False
        if start.tzinfo is None:
            # Python versions before 3.9 do not provide zoneinfo. Interpret
            # naive screening times using the server's IANA Helsinki timezone.
            previous_tz = os.environ.get("TZ")
            had_tz = "TZ" in os.environ
            try:
                os.environ["TZ"] = "Europe/Helsinki"
                time.tzset()
                start_timestamp = time.mktime(start.timetuple())
            finally:
                if had_tz:
                    os.environ["TZ"] = previous_tz
                else:
                    os.environ.pop("TZ", None)
                time.tzset()
        else:
            start_timestamp = start.timestamp()
        return start_timestamp > time.time()
    except (TypeError, ValueError, OverflowError):
        return False

def parse_iso_datetime(value):
    """Parse ISO timestamps on Python 3.6 as well as newer versions."""
    value = value.strip().replace("Z", "+00:00")
    if len(value) >= 6 and value[-6] in "+-" and value[-3] == ":":
        value = value[:-3] + value[-2:]
    for pattern in (
        "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M%z", "%Y-%m-%d %H:%M:%S%z",
        "%Y-%m-%d %H:%M%z", "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M",
        "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(value, pattern)
        except ValueError:
            pass
    raise ValueError("Invalid ISO timestamp")


def event_timestamp(kind, payload):
    try:
        if kind == "publication-created":
            value = payload.get("published_at")
            if not value:
                return None
            parsed = parsedate_to_datetime(value)
        elif kind == "tv-streaming-created" or (kind == "tv-broadcast-created" and payload.get("streaming")):
            streaming = payload.get("streaming") or {}
            value = streaming.get("available_from") or streaming.get("observed_at")
            parsed = parse_iso_datetime(str(value)) if value else None
            if parsed is None:
                return None
            if parsed.tzinfo is not None:
                return parsed.timestamp()
            old_tz = os.environ.get("TZ")
            had_tz = "TZ" in os.environ
            try:
                os.environ["TZ"] = "Europe/Helsinki"
                time.tzset()
                return time.mktime(parsed.timetuple())
            finally:
                if had_tz:
                    os.environ["TZ"] = old_tz
                else:
                    os.environ.pop("TZ", None)
                time.tzset()
        else:
            screening = payload.get("screening") or payload.get("broadcast") or {}
            value = next((str(screening[k]) for k in ("starts_at", "start_at", "start_time", "datetime", "date_time") if screening.get(k)), None)
            if not value and screening.get("date"):
                value = str(screening["date"]) + "T" + str(screening.get("time") or "00:00")
            if not value:
                return None
            parsed = parse_iso_datetime(value)
        if parsed.tzinfo is not None:
            return parsed.timestamp()
        old = os.environ.get("TZ")
        had = "TZ" in os.environ
        try:
            os.environ["TZ"] = "Europe/Helsinki"
            time.tzset()
            return time.mktime(parsed.timetuple())
        finally:
            if had:
                os.environ["TZ"] = old
            else:
                os.environ.pop("TZ", None)
            time.tzset()
    except (TypeError, ValueError, OverflowError):
        return None


def events(feeds, data):
    for path in sorted(feeds.glob("*/*.xml")):
        root = ET.parse(path).getroot()
        for item in root.findall("./channel/item"):
            guid = item.findtext("guid")
            if not guid:
                continue
            published = item.findtext("pubDate") or item.findtext("{http://purl.org/dc/elements/1.1/}date")
            payload = {
                "guid": guid, "topic_id": path.parent.name, "task_type_id": path.stem,
                "title": item.findtext("title"), "link": item.findtext("link"),
                "published_at": published, "description": item.findtext("description"),
                "author": item.findtext("author"), "creator": item.findtext("{http://purl.org/dc/elements/1.1/}creator"),
                "categories": [], "enclosures": [], "metadata_fields": [], "rss_metadata": []
            }
            excluded = {"title", "link", "description", "guid", "pubdate", "author", "encoded", "content"}
            for child in list(item):
                tag = child.tag
                if not isinstance(tag, str):
                    continue
                local_name = tag.rsplit("}", 1)[-1]
                namespace = tag[1:].split("}", 1)[0] if tag.startswith("{") else ""
                value = (child.text or "").strip()
                # RSS content:encoded is the full HTML article body, not notification metadata.
                # Ignore the Content module entirely so neither its body nor attributes leak
                # into the generic metadata_fields list.
                if namespace == "http://purl.org/rss/1.0/modules/content/" or local_name.lower() in ("encoded", "content"):
                    continue
                if local_name.lower() == "category" and value:
                    category_domain = " ".join(str(v) for k, v in child.attrib.items() if k.lower() in ("domain", "scheme")).lower()
                    if "profile" in category_domain:
                        payload.setdefault("profiles", []).append(value)
                    elif category_domain == "monitor":
                        payload["monitor_id"] = value
                    else:
                        payload["categories"].append(value)
                    for attr, attr_value in child.attrib.items():
                        payload["rss_metadata"].append({"name": "category." + attr, "value": attr_value})
                elif local_name.lower() == "profile" and value:
                    payload.setdefault("profiles", []).append(value)
                elif local_name.lower() == "profiles":
                    nested = [((node.text or "").strip()) for node in list(child)]
                    payload.setdefault("profiles", []).extend(value for value in nested if value)
                    if not nested and value:
                        payload.setdefault("profiles", []).extend(part.strip() for part in value.split(",") if part.strip())
                elif local_name.lower() == "enclosure":
                    payload["enclosures"].append(dict(child.attrib))
                elif value and local_name.lower() not in excluded:
                    prefix = "dc_" if namespace == "http://purl.org/dc/elements/1.1/" else ""
                    field_name = prefix + local_name.lower().replace("-", "_")
                    payload.setdefault(field_name, value)
                    if local_name.lower() not in ("pubdate", "date"):
                        payload["metadata_fields"].append({"name": field_name, "value": value})
                elif child.attrib and local_name.lower() not in excluded:
                    prefix = "dc_" if namespace == "http://purl.org/dc/elements/1.1/" else ""
                    field_name = prefix + local_name.lower().replace("-", "_")
                    for attr, attr_value in child.attrib.items():
                        payload["rss_metadata"].append({"name": field_name + "." + attr, "value": attr_value})
            payload["categories"] = list(dict.fromkeys(payload["categories"]))
            payload["profiles"] = list(dict.fromkeys(payload.get("profiles", [])))
            yield ("publication-created:" + guid, "publication-created", path.parent.name, payload)
    for path in sorted(data.glob("*/tv-broadcasts.json")):
        registry = json.loads(path.read_text(encoding="utf-8"))
        if registry.get("schema_version") != "2.0":
            continue
        topic = registry["topic_id"]
        for broadcast in registry.get("broadcasts", {}).values():
            bid = broadcast.get("broadcast_id")
            if not bid or broadcast.get("status") != "scheduled" or not screening_is_future(broadcast):
                continue
            pid = broadcast.get("program_id")
            payload = {"topic_id": topic, "monitor_id": registry.get("monitor_id") or (topic + "_tv-monitor"),
                       "broadcast_id": bid, "program": registry.get("programs", {}).get(pid, {}),
                       "channel": registry.get("channels", {}).get(broadcast.get("channel_id"), {}),
                       "broadcast": broadcast}
            yield ("tv-broadcast-created:" + topic + ":" + bid, "tv-broadcast-created", topic, payload)
        for streaming in registry.get("streaming", {}).values():
            streaming_id = streaming.get("streaming_id")
            if not streaming_id:
                continue
            until = streaming.get("available_until")
            if until:
                try:
                    expiry = parse_iso_datetime(str(until))
                    expiry_timestamp = expiry.timestamp() if expiry.tzinfo else time.mktime(expiry.timetuple())
                    if expiry_timestamp <= time.time():
                        continue
                except (TypeError, ValueError, OverflowError):
                    pass
            pid = streaming.get("program_id")
            sid = streaming.get("service_id")
            payload = {"topic_id": topic, "monitor_id": registry.get("monitor_id") or (topic + "_tv-monitor"),
                       "streaming_id": streaming_id, "program": registry.get("programs", {}).get(pid, {}),
                       "service": registry.get("streaming_services", {}).get(sid, {}),
                       "streaming": streaming}
            yield ("tv-streaming-created:" + topic + ":" + streaming_id + ":" + str(streaming.get("available_from") or "") + ":" + str(streaming.get("available_until") or ""), "tv-broadcast-created", topic, payload)
    for path in sorted(data.glob("*/screenings.json")):
        registry = json.loads(path.read_text(encoding="utf-8"))
        if registry.get("schema_version") != "2.0":
            continue
        topic = registry["topic_id"]
        upcoming_films = {}
        for screening in registry["screenings"].values():
            sid = screening.get("screening_id")
            fid = screening.get("film_id")
            if not sid or not fid:
                continue
            film = registry["films"].get(fid, {})
            payload = {"topic_id": topic, "monitor_id": registry.get("monitor_id") or (topic + "-screening-monitor"), "screening_id": sid, "film_id": fid, "film": film,
                       "screening": screening, "venue": registry["venues"].get(screening.get("venue_id"), {})}
            yield ("screening-status:" + topic + ":" + sid, "screening-status", topic,
                   {"topic_id": topic, "monitor_id": registry.get("monitor_id") or (topic + "-screening-monitor"), "screening_id": sid, "status": screening.get("status")})
            if screening.get("status") != "scheduled":
                continue
            if screening_is_future(screening):
                current = upcoming_films.get(fid)
                candidate_time = str(screening.get("starts_at") or screening.get("date") or "") + str(screening.get("time") or "")
                current_time = (str(current.get("starts_at") or current.get("date") or "") + str(current.get("time") or "")) if current else None
                if current is None or candidate_time < current_time:
                    upcoming_films[fid] = screening
            yield ("screening-created:" + topic + ":" + sid, "screening-created", topic, payload)
        for fid in sorted(upcoming_films):
            film = registry["films"].get(fid, {})
            screening = upcoming_films[fid]
            yield ("movie-first-screening:" + topic + ":" + fid, "movie-first-screening", topic,
                   {"topic_id": topic, "monitor_id": registry.get("monitor_id") or (topic + "-screening-monitor"), "film_id": fid, "film": film, "screening": screening,
                    "venue": registry["venues"].get(screening.get("venue_id"), {})})

    # A fulfilled bingo event requires its dedicated fulfillment object and a verifying URL.
    for path in sorted(data.glob("*/bingo-events.json")):
        try:
            registry = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        topic = registry.get("topic_id") or path.parent.name
        for monitor_id, monitor in (registry.get("monitors") or {}).items():
            for event in monitor.get("events", []):
                if event.get("status") != "fulfilled":
                    continue
                fulfillment = event.get("fulfillment")
                if not isinstance(fulfillment, dict) or not fulfillment.get("occurred_at"):
                    continue
                sources = [
                    source for source in (fulfillment.get("sources") or [])
                    if isinstance(source, dict)
                    and isinstance(source.get("url"), str)
                    and source["url"].startswith(("https://", "http://"))
                ]
                if not sources:
                    continue
                payload = {
                    "topic_id": topic,
                    "monitor_id": monitor.get("monitor_id") or monitor_id,
                    "event_id": event.get("event_id"),
                    "statement": event.get("statement") or "",
                    "fulfillment": dict(fulfillment, sources=sources),
                }
                if not payload["event_id"] or not payload["statement"]:
                    continue
                key = "bingo-event-fulfilled:" + topic + ":" + str(payload["monitor_id"]) + ":" + str(payload["event_id"])
                yield (key, "bingo-event-fulfilled", topic, payload)


def process(db, feeds, data):
    # Parse all source data before changing the database.
    observed = list(events(feeds, data))
    with db:
        rules = db.execute(
            "SELECT event_type, topic_id, channel, publication_after, screening_after, monitor_id FROM notification_rules WHERE enabled=1"
        ).fetchall()
        # Establish a one-time baseline so existing streaming catalog entries
        # are not enqueued as new TV notifications when streaming support is enabled.
        baseline_row = db.execute(
            "SELECT value FROM notification_state WHERE name='tv-streaming-baseline'"
        ).fetchone()
        if baseline_row is None:
            streaming_baseline = time.time()
            db.execute(
                "INSERT INTO notification_state(name,value) VALUES ('tv-streaming-baseline',?)",
                (str(streaming_baseline),)
            )
        else:
            streaming_baseline = float(baseline_row[0])
        topics = {path.parent.name for path in feeds.glob("*/*.xml")}
        topics.update(path.parent.name for path in data.glob("*/screenings.json"))
        deliverable = []
        for key, kind, topic, payload in observed:
            if kind != "screening-status":
                deliverable.append((key, kind, topic, payload))
                continue
            state_name = "screening-status:" + topic + ":" + payload["screening_id"]
            previous_row = db.execute("SELECT value FROM notification_state WHERE name=?", (state_name,)).fetchone()
            previous = previous_row[0] if previous_row else None
            current = str(payload.get("status") or "unknown")
            db.execute("INSERT OR REPLACE INTO notification_state(name,value) VALUES (?,?)", (state_name, current))
            transition = None
            if previous == "scheduled" and current == "cancelled":
                transition = "screening-cancelled"
            elif previous == "scheduled" and current in ("unconfirmed", "unknown"):
                transition = "screening-unconfirmed"
            if transition:
                screening = next((p for k, t, tp, p in observed
                                  if t == "screening-created" and p.get("screening_id") == payload["screening_id"]
                                  and tp == topic), None)
                if screening is None:
                    # Non-scheduled screenings are not screening-created events; rebuild
                    # their full context from the current registry below.
                    for path in sorted(data.glob(topic + "/screenings.json")):
                        registry = json.loads(path.read_text(encoding="utf-8"))
                        record = next((item for item in registry.get("screenings", {}).values()
                                       if item.get("screening_id") == payload["screening_id"]), None)
                        if record:
                            fid = record.get("film_id")
                            screening = {"topic_id": topic, "screening_id": payload["screening_id"],
                                         "film_id": fid, "film": registry.get("films", {}).get(fid, {}),
                                         "screening": record,
                                         "monitor_id": registry.get("monitor_id") or (topic + "-screening-monitor"),
                                         "venue": registry.get("venues", {}).get(record.get("venue_id"), {})}
                            break
                if screening:
                    event_key = transition + ":" + topic + ":" + payload["screening_id"]
                    screening["previous_status"] = previous
                    deliverable.append((event_key, transition, topic, screening))
        for key, kind, topic, payload in deliverable:
            if kind == "tv-broadcast-created" and payload.get("streaming"):
                observed_at = (payload.get("streaming") or {}).get("observed_at")
                observed_timestamp = event_timestamp(
                    kind, {"streaming": {"available_from": observed_at}}
                ) if observed_at else None
                if observed_timestamp is None or observed_timestamp <= streaming_baseline:
                    continue
            timestamp = event_timestamp(kind, payload)
            cutoff_index = 3 if kind == "publication-created" else 4
            channels = set()
            for rule in rules:
                event_type, topic_id, channel = rule[:3]
                cutoff = rule[cutoff_index]
                monitor_id = rule[5] if len(rule) > 5 else None
                if event_type != kind or (topic_id and topic_id != topic) or (monitor_id and monitor_id != payload.get("monitor_id")):
                    continue
                if cutoff:
                    try:
                        parsed = parse_iso_datetime(cutoff)
                        old = os.environ.get("TZ")
                        had = "TZ" in os.environ
                        try:
                            if parsed.tzinfo is None:
                                os.environ["TZ"] = "Europe/Helsinki"
                                time.tzset()
                                cutoff_timestamp = time.mktime(parsed.timetuple())
                            else:
                                cutoff_timestamp = parsed.timestamp()
                        finally:
                            if had:
                                os.environ["TZ"] = old
                            else:
                                os.environ.pop("TZ", None)
                            time.tzset()
                        if timestamp is None or timestamp <= cutoff_timestamp:
                            continue
                    except (TypeError, ValueError, OverflowError):
                        continue
                channels.add(channel)
            if not channels:
                continue

            for channel in channels:
                # Deduplicate per destination, not globally. Existing queue rows
                # also cover deliveries made before per-channel tracking.
                seen_key = json.dumps([key, channel], ensure_ascii=False, separators=(",", ":"))
                if db.execute(
                    "SELECT 1 FROM notification_queue WHERE event_key=? AND channel=?",
                    (key, channel)
                ).fetchone():
                    continue
                inserted = db.execute(
                    "INSERT OR IGNORE INTO notification_seen(event_key) VALUES (?)", (seen_key,)
                ).rowcount
                if not inserted:
                    continue
                db.execute(
                    "INSERT OR IGNORE INTO notification_queue(event_key,channel,payload) VALUES (?,?,?)",
                    (key, channel, json.dumps(payload, ensure_ascii=False))
                )



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--feeds", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--reset-seen", action="store_true", help="Clear the event observation history before processing current sources")
    args = parser.parse_args()
    if not args.database.is_file() or not args.feeds.is_dir() or not args.data.is_dir():
        parser.error("Database and both source directories must already exist")
    with sqlite3.connect(str(args.database), timeout=5) as db:
        schema(db)
        # Remove obsolete baseline state; preserve seen events and queued messages.
        db.execute("DELETE FROM notification_state WHERE name LIKE 'baseline:%'")
        if args.reset_seen:
            db.execute("DELETE FROM notification_seen")
        process(db, args.feeds, args.data)


if __name__ == "__main__":
    main()
