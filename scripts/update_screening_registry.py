#!/usr/bin/env python3
"""Merge one archived screening-monitor delivery into a per-topic registry."""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Expected an ISO 8601 timestamp")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Timestamp must include a timezone")
    return parsed


def identity(row):
    # Source IDs are scoped to their source; do not assume global uniqueness.
    source_id = row.get("screening_id")
    sources = row.get("sources") or []
    if source_id and sources:
        from urllib.parse import urlsplit
        hosts = sorted({urlsplit(s["url"]).netloc.lower() for s in sources if s.get("url")})
        if hosts:
            return ("source", hosts[0], str(source_id))
    film = row.get("film") or {}
    venue = row.get("venue") or {}
    start = row.get("starts_at")
    title = film.get("tmdb_id") or film.get("imdb_id") or film.get("original_title") or film.get("title")
    if not (title and venue.get("name") and venue.get("municipality") and start):
        return None
    return ("slot", str(title).casefold(), str(venue["name"]).casefold(),
            str(venue["municipality"]).casefold(), timestamp(start).isoformat())


def key_for(row):
    ident = identity(row)
    if ident is None:
        return None
    return hashlib.sha256(json.dumps(ident, ensure_ascii=False).encode()).hexdigest()


def merge(delivery, registry, topic):
    if delivery.get("schema_version") != "1.0" or delivery.get("topic_id") != topic or delivery.get("task_type_id") != "screening-monitor":
        raise ValueError("Invalid screening delivery identity or schema version")
    rows = delivery.get("screenings")
    if not isinstance(rows, list):
        raise ValueError("screenings must be an array")
    if registry.get("schema_version") != "1.0" or registry.get("topic_id") != topic or not isinstance(registry.get("screenings"), list):
        raise ValueError("Invalid registry")
    result = list(registry["screenings"])
    index = {}
    for i, row in enumerate(result):
        key = key_for(row)
        if key is not None:
            if key in index:
                raise ValueError("Duplicate registry identity")
            index[key] = i
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("film"), dict) or not isinstance(row.get("venue"), dict):
            raise ValueError("Invalid screening record")
        if row.get("status") not in ("scheduled", "completed", "cancelled", "unknown"):
            raise ValueError("Invalid screening status")
        observed = timestamp(row.get("observed_at"))
        if row.get("starts_at") is not None:
            timestamp(row["starts_at"])
        key = key_for(row)
        if key is None:
            # No reliable identity: retain exact observations without guessing.
            if row not in result:
                result.append(row)
            continue
        if key not in index:
            index[key] = len(result)
            result.append(row)
        else:
            i = index[key]
            if observed >= timestamp(result[i].get("observed_at")):
                result[i] = row
    return {**registry, "screenings": result}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delivery", type=Path, required=True)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--root", type=Path, default=Path("data"))
    args = parser.parse_args()
    import re
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.topic):
        raise ValueError("Invalid topic")
    if not args.delivery.is_file():
        print("No screening data in delivery.")
        return
    target = args.root / args.topic / "screenings.json"
    registry = load(target) if target.exists() else {
        "schema_version": "1.0", "topic_id": args.topic, "screenings": []
    }
    updated = merge(load(args.delivery), registry, args.topic)
    if updated == registry:
        print("Registry unchanged.")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
    print(f"Updated {target}")


if __name__ == "__main__":
    main()
