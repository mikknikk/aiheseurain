#!/usr/bin/env python3
"""Merge schema 1.0 deliveries into a normalized schema 2.0 registry."""
import argparse
import json
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, parse_qs


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def timestamp(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("Timestamp must include a timezone")
    return dt


def slug(value):
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def key(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def is_uuid(value):
    if not isinstance(value, str):
        return False
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError):
        return False


def empty(topic):
    return {"schema_version": "2.0", "topic_id": topic, "films": {},
            "venues": {}, "halls": {}, "screenings": {}}


def put(collection, ident, data):
    collection[ident] = {**collection.get(ident, {}),
                         **{k: v for k, v in data.items() if v is not None and v != ""}}


def venue_name(name):
    # Finnkino branding is not part of the physical venue identity.
    return re.sub(r"^finnkino\s+", "", name.strip(), flags=re.I)


def finnkino_show_id(url):
    if not url:
        return None
    parsed = urlsplit(url)
    if parsed.hostname not in ("finnkino.fi", "www.finnkino.fi"):
        return None
    value = parse_qs(parsed.query).get("showtimeId", [None])[0]
    return value if value and re.fullmatch(r"\d+-\d+", value) else None


def source_identity(record):
    urls = record.get("urls") or {}
    show = finnkino_show_id(urls.get("ticket")) or finnkino_show_id(urls.get("screening"))
    if show:
        return ("finnkino", show)
    for source in record.get("sources") or []:
        show = finnkino_show_id(source.get("url"))
        if show:
            return ("finnkino", show)
    return None


def canonical_venue(registry, name, municipality):
    normalized = slug(venue_name(name))
    city = slug(municipality)
    matches = [vid for vid, v in registry["venues"].items()
               if slug(venue_name(v.get("name", ""))) == normalized
               and slug(v.get("municipality", "")) == city]
    # Prefer the branded existing identifier if both variants exist.
    preferred = slug(name) + "--" + city
    return preferred if preferred in matches else (sorted(matches)[0] if matches else preferred)


def merge_rows(rows, registry):
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("film"), dict) or not isinstance(row.get("venue"), dict):
            raise ValueError("Invalid screening record")
        if row.get("status") not in ("scheduled", "completed", "cancelled", "unknown"):
            raise ValueError("Invalid screening status")
        observed = timestamp(row["observed_at"])
        start = timestamp(row["starts_at"]) if row.get("starts_at") else None
        film = row["film"]
        if film.get("tmdb_id"):
            fid = "tmdb-" + str(film["tmdb_id"])
        elif film.get("imdb_id"):
            fid = "imdb-" + str(film["imdb_id"])
        else:
            title = film.get("original_title") or film.get("title")
            if not title:
                raise ValueError("Film title required")
            fid = "film-" + key([title, film.get("year")])
        venue = row["venue"]
        name, municipality = venue.get("name") or "", venue.get("municipality") or ""
        match = re.search(r",\s*(?:sali|hall)\s+(\d+)\s*$", name, re.I)
        hall = "Sali " + match.group(1) if match else None
        if match:
            name = name[:match.start()].strip()
        suffix = " " + municipality
        if municipality and name.casefold().endswith(suffix.casefold()):
            name = name[:-len(suffix)].strip()
        if not slug(name) or not slug(municipality):
            raise ValueError("Venue name and municipality required")
        vid = canonical_venue(registry, name, municipality)
        hid = vid + "--" + slug(hall) if hall else None
        put(registry["films"], fid, film)
        put(registry["venues"], vid, {**venue, "name": name, "municipality": municipality})
        if hid:
            put(registry["halls"], hid, {"venue_id": vid, "name": hall})
        urls = dict(row.get("urls") or {})
        film_url = urls.pop("film", None)
        if film_url:
            put(registry["films"], fid, {"url": film_url})
        source_id = row.get("screening_id")
        hosts = sorted({urlsplit(s["url"]).netloc.lower() for s in row.get("sources", []) if s.get("url")})
        if source_id and hosts:
            identity = ["source", hosts[0], str(source_id)]
        elif start:
            identity = ["slot", fid, vid, start.astimezone(timezone.utc).isoformat()]
        else:
            identity = ["observation", row]
        sid = key(identity)
        data = {k: v for k, v in row.items() if k not in ("film", "venue", "urls", "screening_id")}
        data.update(film_id=fid, venue_id=vid, hall_id=hid, urls=urls)
        if source_id is not None:
            data["source_screening_id"] = str(source_id)
        # A delivery may have a different source key or venue spelling.
        # Prefer an exact provider show ID; otherwise match the same film,
        # physical venue and instant, provided known halls do not conflict.
        incoming_provider = source_identity(row)
        candidates = []
        for existing_key, existing in registry["screenings"].items():
            if existing_key == sid:
                candidates.append((0, existing_key))
                continue
            existing_provider = source_identity(existing)
            if incoming_provider and existing_provider == incoming_provider:
                candidates.append((1, existing_key))
                continue
            if incoming_provider and existing_provider and incoming_provider != existing_provider:
                continue
            if not start or not existing.get("starts_at") or existing.get("film_id") != fid:
                continue
            ev = registry["venues"].get(existing.get("venue_id"), {})
            if not ev or canonical_venue(registry, ev.get("name", ""), ev.get("municipality", "")) != vid:
                continue
            if timestamp(existing["starts_at"]) != start:
                continue
            # A missing hall is unknown, not a distinct hall.
            old_hall = registry["halls"].get(existing.get("hall_id"), {}).get("name")
            if hall and old_hall and slug(hall) != slug(old_hall):
                continue
            candidates.append((2, existing_key))
        if candidates:
            best = min(rank for rank, _ in candidates)
            matches = [k for rank, k in candidates if rank == best]
            if len(matches) == 1:
                sid = matches[0]
        old = registry["screenings"].get(sid)
        if old and old.get("missing_checked_at") and observed < timestamp(old["missing_checked_at"]):
            continue
        if old is None or observed >= timestamp(old["observed_at"]):
            if old:
                internal_id = old.get("screening_id")
                if not is_uuid(internal_id):
                    internal_id = str(uuid.uuid4())
                data["screening_id"] = internal_id
                if not hid:
                    data["hall_id"] = old.get("hall_id")
                # Preserve all source references when refreshing a screening.
                sources = list(old.get("sources") or [])
                for source in data.get("sources") or []:
                    if not any(x.get("url") == source.get("url") for x in sources):
                        sources.append(source)
                data["sources"] = sources
                data["urls"] = {**(old.get("urls") or {}), **{k: v for k, v in urls.items() if v}}
                if old.get("source_screening_id") and not data.get("source_screening_id"):
                    data["source_screening_id"] = old["source_screening_id"]
            else:
                data["screening_id"] = str(uuid.uuid4())
            if data.get("status") == "scheduled":
                for field in ("missing_since", "missing_checked_at", "missing_checked_sources"):
                    data.pop(field, None)
            registry["screenings"][sid] = data
    return registry


def merge(delivery, registry, topic):
    if delivery.get("schema_version") != "1.0" or delivery.get("topic_id") != topic or delivery.get("task_type_id") != "screening-monitor":
        raise ValueError("Invalid delivery identity or schema")
    if registry.get("topic_id") != topic:
        raise ValueError("Invalid registry topic")
    if registry.get("schema_version") == "1.0":
        registry = merge_rows(registry["screenings"], empty(topic))
    if registry.get("schema_version") != "2.0":
        raise ValueError("Invalid registry schema")
    for record in registry["screenings"].values():
        if not isinstance(record, dict):
            raise ValueError("Invalid screening record in registry")
        legacy_id = record.get("screening_id")
        if not is_uuid(legacy_id):
            if legacy_id and not record.get("source_screening_id"):
                record["source_screening_id"] = str(legacy_id)
            record["screening_id"] = str(uuid.uuid4())
    if not isinstance(delivery.get("screenings"), list):
        raise ValueError("screenings must be an array")
    registry = merge_rows(delivery["screenings"], registry)
    reconcile_missing(delivery.get("missing_screenings", []), registry)
    return registry


def reconcile_missing(entries, registry):
    """Only explicit, fully checked observations may hide a future screening."""
    if not isinstance(entries, list):
        raise ValueError("missing_screenings must be an array")
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("all_sources_checked") is not True:
            raise ValueError("Missing screening requires completed source checks")
        checked = timestamp(entry["checked_at"])
        ident = entry.get("screening_id")
        matches = [r for r in registry["screenings"].values()
                   if r.get("screening_id") == ident]
        if len(matches) != 1:
            raise ValueError("Unknown or ambiguous screening_id")
        record = matches[0]
        sources = entry.get("checked_sources")
        if not isinstance(sources, list) or not sources or not all(
                isinstance(u, str) and u.startswith(("https://", "http://")) for u in sources):
            raise ValueError("Missing screening requires checked source URLs")
        if not record.get("starts_at") or timestamp(record["starts_at"]) <= checked:
            continue
        if record.get("status") not in ("scheduled", "unconfirmed"):
            continue
        if timestamp(record["observed_at"]) > checked:
            continue
        if record.get("missing_checked_at") and timestamp(record["missing_checked_at"]) > checked:
            continue
        record["status"] = "unconfirmed"
        record.setdefault("missing_since", entry["checked_at"])
        record["missing_checked_at"] = entry["checked_at"]
        record["missing_checked_sources"] = sources


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delivery", type=Path, required=True)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--root", type=Path, default=Path("data"))
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.topic):
        raise ValueError("Invalid topic")
    if not args.delivery.is_file():
        print("No screening data in delivery.")
        return
    target = args.root / args.topic / "screenings.json"
    registry = load(target) if target.exists() else empty(args.topic)
    updated = merge(load(args.delivery), registry, args.topic)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
    print(f"Updated {target}")


if __name__ == "__main__":
    main()
