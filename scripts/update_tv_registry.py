#!/usr/bin/env python3
"""Merge TV deliveries into a per-topic, normalized broadcast registry."""
import argparse
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("Timezone required")
    return dt


def empty(topic):
    return {"schema_version": "2.0", "topic_id": topic, "programs": {}, "channels": {}, "broadcasts": {}, "streaming_services": {}, "streaming": {}}


def program_key(program):
    for field in ("tmdb_id", "imdb_id"):
        if program.get(field):
            return field + "-" + str(program[field])
    title_identity = [program.get("original_title") or program["title"], program.get("year")]
    media_type = program.get("media_type")
    if media_type in ("movie", "tv"):
        return json.dumps([media_type] + title_identity, ensure_ascii=False)
    return json.dumps(title_identity, ensure_ascii=False)


def resolve_program_id(program, registry):
    """Keep an existing title/year identity when reference IDs are discovered later."""
    preferred = program_key(program)
    if preferred in registry["programs"]:
        return preferred
    title = str(program.get("title") or "").strip().casefold()
    original_title = str(program.get("original_title") or "").strip().casefold()
    year = program.get("year")
    media_type = program.get("media_type")
    matches = []
    for key, existing in registry["programs"].items():
        existing_type = existing.get("media_type")
        if media_type and existing_type and media_type != existing_type:
            continue
        existing_title = str(existing.get("title") or "").strip().casefold()
        existing_original = str(existing.get("original_title") or "").strip().casefold()
        if year is not None and existing.get("year") != year:
            continue
        if title and title == existing_title and (not original_title or not existing_original or original_title == existing_original):
            matches.append(key)
        elif original_title and original_title == existing_original and (not title or not existing_title or title == existing_title):
            matches.append(key)
    return matches[0] if len(matches) == 1 else preferred


def merge(delivery, registry, topic):
    if (delivery.get("schema_version"), delivery.get("topic_id"), delivery.get("task_type_id")) != ("1.0", topic, "tv-monitor"):
        raise ValueError("Invalid delivery identity")
    if registry.get("schema_version") != "2.0" or registry.get("topic_id") != topic:
        raise ValueError("Invalid registry")
    rows = delivery.get("broadcasts", [])
    if not isinstance(rows, list):
        raise ValueError("broadcasts must be an array")
    for row in rows:
        program, channel = row["program"], row["channel"]
        if not program.get("title") or not channel.get("name"):
            raise ValueError("Program and channel required")
        # Producers may label already-aired transmissions as "aired"; the
        # registry uses "completed" as its canonical terminal status.
        if row.get("status") == "aired":
            row["status"] = "completed"
        if row.get("status") not in ("scheduled", "completed", "cancelled", "unknown"):
            raise ValueError("Invalid status")
        observed = instant(row["observed_at"])
        start = instant(row["starts_at"]).astimezone(timezone.utc).isoformat() if row.get("starts_at") else None
        pid = resolve_program_id(program, registry)
        cid = channel["name"].strip().casefold()
        episode = row.get("episode")
        # A channel + start time identifies a slot. When the start time is
        # absent, include source ID (or source URLs) so separate records
        # for the same program/channel cannot overwrite one another.
        source_id = row.get("source_id")
        source_urls = sorted({
            str(source.get("url")) for source in (row.get("sources") or [])
            if isinstance(source, dict) and source.get("url")
        })
        fallback_identity = [source_id or "", source_urls, episode]
        if start is None and not source_id and not source_urls:
            fallback_identity.append(observed.isoformat())
        identity = json.dumps(
            [pid, cid, start if start is not None else fallback_identity, episode],
            sort_keys=True, ensure_ascii=False
        )
        old = registry["broadcasts"].get(identity)
        # A source-provided ID may identify a rescheduled broadcast, but only
        # within the same channel and program.
        if source_id:
            matches = [(k, v) for k, v in registry["broadcasts"].items()
                       if v.get("program_id") == pid
                       and v.get("channel_id") == cid
                       and v.get("source_id") == source_id]
            if len(matches) == 1:
                identity, old = matches[0]
        if old and instant(old["observed_at"]) > observed:
            continue
        registry["programs"][pid] = {**registry["programs"].get(pid, {}), **{k:v for k,v in program.items() if v is not None}}
        registry["channels"][cid] = {**registry["channels"].get(cid, {}), **channel}
        record = {k:v for k,v in row.items() if k not in ("program", "channel")}
        record.update(program_id=pid, channel_id=cid, broadcast_id=old["broadcast_id"] if old else str(uuid.uuid4()))
        if old:
            sources = list(old.get("sources") or [])
            for source in row.get("sources") or []:
                if source not in sources:
                    sources.append(source)
            record["sources"] = sources
        registry["broadcasts"][identity] = record
    # Streaming catalog entries are separate from scheduled linear broadcasts.
    registry.setdefault("streaming_services", {})
    registry.setdefault("streaming", {})
    entries = delivery.get("streaming", [])
    if not isinstance(entries, list):
        raise ValueError("streaming must be an array")
    for row in entries:
        program = row.get("program") or {}
        service = row.get("service") or {}
        if not program.get("title") or not service.get("name"):
            raise ValueError("Streaming program and service name required")
        observed = instant(row["observed_at"])
        for field in ("available_from", "available_until"):
            if row.get(field):
                row[field] = instant(row[field]).astimezone(timezone.utc).isoformat()
        if row.get("available_from") and row.get("available_until"):
            if instant(row["available_until"]) < instant(row["available_from"]):
                raise ValueError("available_until precedes available_from")
        # Use the same title/year/reference-ID resolution as linear broadcasts.
        pid = resolve_program_id(program, registry)
        sid = str(service.get("service_id") or service["name"].strip().casefold())
        url = (row.get("urls") or {}).get("program") or (row.get("urls") or {}).get("streaming") or ""
        episode = row.get("episode")
        source_id = row.get("source_id")
        available_from = row.get("available_from")
        available_until = row.get("available_until")
        # URL, source ID, or availability window distinguishes catalogue
        # entries. If none exists, observation time is the only safe fallback:
        # collapsing solely by title/service/episode can merge distinct entries.
        fallback_identity = [
            source_id or "", url, available_from or "", available_until or "", episode
        ]
        if not source_id and not url and not available_from and not available_until:
            fallback_identity.append(observed.isoformat())
        identity = json.dumps([pid, sid, fallback_identity], sort_keys=True, ensure_ascii=False)
        old = registry["streaming"].get(identity)
        # When a service publishes a new availability window for an existing
        # episode without exposing a stable source ID, update the unique
        # matching program/service/episode/page record instead of duplicating it.
        if old is None and not source_id:
            matches = []
            for key, existing in registry["streaming"].items():
                if (existing.get("program_id") != pid
                        or existing.get("service_id") != sid
                        or existing.get("episode") != episode
                        or existing.get("source_id")):
                    continue
                existing_urls = existing.get("urls") or {}
                existing_url = existing_urls.get("program") or existing_urls.get("streaming") or ""
                if existing_url == url:
                    matches.append((key, existing))
            if len(matches) == 1:
                identity, old = matches[0]
        if source_id:
            matches = [(k, v) for k, v in registry["streaming"].items()
                       if v.get("program_id") == pid
                       and v.get("service_id") == sid
                       and v.get("source_id") == source_id]
            if len(matches) == 1:
                identity, old = matches[0]
        if old and instant(old["observed_at"]) > observed:
            continue
        registry["programs"][pid] = {**registry["programs"].get(pid, {}),
                                     **{k: v for k, v in program.items() if v is not None}}
        registry["streaming_services"][sid] = {
            **registry["streaming_services"].get(sid, {}), **service
        }
        record = {k: v for k, v in row.items() if k not in ("program", "service")}
        record.update(program_id=pid, service_id=sid,
                      streaming_id=old["streaming_id"] if old else str(uuid.uuid4()))
        if old:
            sources = list(old.get("sources") or [])
            for source in row.get("sources") or []:
                if source not in sources:
                    sources.append(source)
            record["sources"] = sources
        registry["streaming"][identity] = record
    return registry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delivery", type=Path, required=True)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--root", type=Path, default=Path("data"))
    parser.add_argument("--monitor-id")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.topic):
        raise ValueError("Invalid topic")
    if not args.delivery.is_file():
        print("No TV broadcast data in delivery.")
        return
    target = args.root / args.topic / "tv-broadcasts.json"
    registry = json.loads(target.read_text(encoding="utf-8")) if target.exists() else empty(args.topic)
    updated = merge(json.loads(args.delivery.read_text(encoding="utf-8")), registry, args.topic)
    monitor_id = args.monitor_id or (args.topic + "_tv-monitor")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", monitor_id):
        raise ValueError("Invalid monitor_id")
    updated["monitor_id"] = monitor_id
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".json.tmp")
    temp.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(target)


if __name__ == "__main__":
    main()
