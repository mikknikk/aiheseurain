#!/usr/bin/env python3
"""Deliver queued notifications. Channel settings are private server configuration."""
import argparse
import json
import sqlite3
import urllib.request
from pathlib import Path


def screening_content(payloads):
    films = {}
    for p in payloads:
        title = (p.get("film") or {}).get("title") or p.get("film_id") or "Elokuva"
        films.setdefault((str(title), str(p.get("film_id", ""))), []).append(p)
    lines = ["Uusia elokuvanäytöksiä"]
    for (title, _), items in sorted(films.items(), key=lambda x: x[0][0].casefold()):
        lines.append("\n**" + title + "**")
        def order(p):
            sc = p.get("screening") or {}
            return (str(sc.get("date") or sc.get("starts_at") or sc.get("start_time") or ""), str(sc.get("time") or ""))
        for p in sorted(items, key=order):
            sc, venue = p.get("screening") or {}, p.get("venue") or {}
            date = sc.get("date") or sc.get("starts_at") or sc.get("start_time") or ""
            clock = sc.get("time") or ""
            room = sc.get("room") or sc.get("hall") or sc.get("auditorium") or ""
            place = ", ".join(str(v) for v in (venue.get("name") or sc.get("venue_id"), venue.get("city"), room) if v)
            lines.append("- " + str(date) + (" klo " + str(clock) if clock else "") + (" – " + place if place else ""))
    return "\n".join(lines)


def send(channel, payload, config, test_dir, queue_id, force_test=False, content=None):
    title = payload.get("title") or payload.get("film", {}).get("title") or payload.get("film_id") or "Aiheseurain"
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    content = content if content is not None else (str(title) + "\n" + body)[:1900]
    name = channel.split(":", 1)[1] if channel.startswith("discord:") else None
    url = config.get("discord_webhooks", {}).get(name) if name else None
    if force_test or channel == "testi" or name == "testi" or url == "testi":
        test_dir.mkdir(parents=True, exist_ok=True)
        target = test_dir / ("notification-" + str(queue_id) + ".json")
        if not target.is_file():
            temporary = target.with_suffix(".tmp")
            temporary.write_text(json.dumps({"channel": channel, "content": content, "payload": payload}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            temporary.replace(target)
        return "test"
    if channel.startswith("discord:"):
        if not url:
            raise ValueError("Missing Discord webhook")
        data = json.dumps({"content": content, "allowed_mentions": {"parse": []}}).encode()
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
    with sqlite3.connect(str(args.database), timeout=5) as db:
        # Serialize workers, including the delivery attempt.
        db.execute("BEGIN IMMEDIATE")
        test_dir = args.config.parent.parent / "test-notifications"
        # Preserve existing test payloads when upgrading the directory name.
        old_test_dir = args.config.parent.parent / "test_notifications"
        if old_test_dir.is_dir() and not test_dir.exists():
            old_test_dir.rename(test_dir)
        # Test mode never consumes the queue. Reactivate rows from the older test implementation.
        db.execute("UPDATE notification_queue SET status='pending' WHERE status='test'")
        rows = db.execute("SELECT id,event_key,channel,payload FROM notification_queue WHERE status='pending' ORDER BY id").fetchall()
        groups = {}
        for ident, key, channel, raw in rows:
            payload = json.loads(raw)
            group = ("screenings", channel, payload.get("topic_id")) if key.startswith("screening-created:") else ("single", ident, channel)
            groups.setdefault(group, []).append((ident, channel, payload))
        for group, items in groups.items():
            chunks = []
            chunk = []
            for item in items:
                candidate = chunk + [item]
                if group[0] == "screenings" and chunk and len(screening_content([x[2] for x in candidate])) > 1900:
                    chunks.append(chunk)
                    chunk = [item]
                else:
                    chunk = candidate
            if chunk:
                chunks.append(chunk)
            for chunk in chunks:
                ident, channel, payload = chunk[0]
                content = screening_content([x[2] for x in chunk]) if group[0] == "screenings" else None
                try:
                    result = send(channel, payload, config, test_dir, ident, content=content)
                except Exception:
                    for row_id, _, _ in chunk:
                        db.execute("UPDATE notification_queue SET attempts=attempts+1, status=CASE WHEN attempts+1>=5 THEN 'failed' ELSE 'pending' END WHERE id=?", (row_id,))
                else:
                    if result == "sent":
                        for row_id, _, _ in chunk:
                            db.execute("UPDATE notification_queue SET attempts=attempts+1,status='sent' WHERE id=?", (row_id,))


if __name__ == "__main__":
    main()
