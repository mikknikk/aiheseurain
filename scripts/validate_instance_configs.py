"""Validoi Aiheseuranta-instanssin vaiheen 3 määritykset.

Tarkistus käy läpi tehtävätyypit, profiilit, aiheet, ylläpitotehtävät ja
yhteisen lähderekisterin. Se tarkistaa JSON-rakenteiden lisäksi pysyvät
tunnisteet, määritysten väliset viittaukset, ohjetiedostot ja suojattujen
asetusten rajat. Skripti on tarkoitettu suoritettavaksi ohjelmistoreposta
instanssirepon sisältöä vasten. Se ei muuta tiedostoja eikä käynnistä tehtäviä.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path
from urllib.parse import urlparse


SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA = re.compile(r"^[0-9a-f]{40}$")
PROTECTED_PATHS = {
    "/timezone", "/topic_id", "/task_type", "/run_id", "/tracking_id",
    "/software_revision", "/instance_revision", "/schema_version",
}


def read_json(path: Path, errors: list[str]) -> object | None:
    """Lue JSON-tiedosto ja kerää virhe ilman, että tarkistus keskeytyy."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"{path}: tiedostoa ei löydy")
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"{path}: JSON-tiedoston lukeminen epäonnistui: {error}")
    return None


def is_uuid4(value: object) -> bool:
    """Tarkista UUIDv4-tunnisteen muoto ja versionumero."""
    if not isinstance(value, str):
        return False
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError):
        return False
    return parsed.version == 4 and str(parsed) == value.lower()


def valid_url(value: object) -> bool:
    """Hyväksy vain absoluuttiset HTTP- ja HTTPS-osoitteet."""
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def check_instruction(root: Path, value: object, location: str, errors: list[str]) -> None:
    """Varmista, että ohjeviittaus on instanssirepon olemassa oleva Markdown-tiedosto."""
    if not isinstance(value, str) or not value.endswith(".md"):
        errors.append(f"{location}: instruction-viittauksen on oltava .md-polku")
        return
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        errors.append(f"{location}: instruction-polku poistuu instanssireposta")
        return
    if not candidate.is_file():
        errors.append(f"{location}: ohjetiedostoa ei löydy ({value})")


def validate_registry(root: Path, errors: list[str]) -> dict[str, dict]:
    """Tarkista lähderekisterin perustiedot ja palauta lähteet viittaustarkistuksiin."""
    path = root / "data/sources/registry.json"
    data = read_json(path, errors)
    if not isinstance(data, dict):
        errors.append(f"{path}: juuren on oltava JSON-objekti")
        return {}
    if set(data) != {"schema_version", "sources"}:
        errors.append(f"{path}: sallitut juurikentät ovat schema_version ja sources")
    if data.get("schema_version") != "1.0.0":
        errors.append(f"{path}: schema_version-arvon on oltava 1.0.0")
    sources = data.get("sources")
    if not isinstance(sources, list):
        errors.append(f"{path}: sources-arvon on oltava taulukko")
        return {}

    by_id: dict[str, dict] = {}
    channel_ids: set[str] = set()
    source_types = {
        "news_media", "official_source", "social_media", "forum", "blog",
        "database", "video_platform", "event_listing", "other",
    }
    channel_types = {
        "website", "rss", "api", "social_profile", "video_channel",
        "database_endpoint", "event_calendar", "other",
    }
    reliability_values = {"high", "medium", "low", "unassessed"}

    for index, source in enumerate(sources):
        loc = f"{path}:sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{loc}: lähteen on oltava objekti")
            continue
        source_id = source.get("id")
        if not isinstance(source_id, str) or not SLUG.fullmatch(source_id):
            errors.append(f"{loc}.id: virheellinen slug-tunniste")
        elif source_id in by_id:
            errors.append(f"{loc}.id: duplikaattitunniste {source_id}")
        else:
            by_id[source_id] = source

        for field in ("name", "publisher", "description", "reliability_notes"):
            if not isinstance(source.get(field), str) or not source[field].strip():
                errors.append(f"{loc}.{field}: ei saa olla tyhjä")
        if source.get("source_type") not in source_types:
            errors.append(f"{loc}.source_type: tuntematon lähdetyyppi")
        if source.get("reliability") not in reliability_values:
            errors.append(f"{loc}.reliability: tuntematon luotettavuusluokka")
        if not valid_url(source.get("homepage_url")):
            errors.append(f"{loc}.homepage_url: vaaditaan absoluuttinen HTTP(S)-osoite")
        if not isinstance(source.get("languages"), list):
            errors.append(f"{loc}.languages: arvon on oltava taulukko")
        if not isinstance(source.get("regions"), list):
            errors.append(f"{loc}.regions: arvon on oltava taulukko")

        if ("timezone" in source) != ("timezone_basis" in source):
            errors.append(f"{loc}: timezone ja timezone_basis on annettava yhdessä")

        channels = source.get("channels")
        if not isinstance(channels, list) or not channels:
            errors.append(f"{loc}.channels: lähteellä on oltava vähintään yksi kanava")
            continue
        for channel_index, channel in enumerate(channels):
            channel_loc = f"{loc}.channels[{channel_index}]"
            if not isinstance(channel, dict):
                errors.append(f"{channel_loc}: kanavan on oltava objekti")
                continue
            channel_id = channel.get("channel_id")
            if not isinstance(channel_id, str) or not SLUG.fullmatch(channel_id):
                errors.append(f"{channel_loc}.channel_id: virheellinen slug-tunniste")
            elif channel_id in channel_ids:
                errors.append(f"{channel_loc}.channel_id: tunniste ei ole globaalisti yksilöllinen")
            else:
                channel_ids.add(channel_id)
            for field in ("name", "content_scope"):
                if not isinstance(channel.get(field), str) or not channel[field].strip():
                    errors.append(f"{channel_loc}.{field}: ei saa olla tyhjä")
            if channel.get("channel_type") not in channel_types:
                errors.append(f"{channel_loc}.channel_type: tuntematon kanavatyyppi")
            if not valid_url(channel.get("url")):
                errors.append(f"{channel_loc}.url: vaaditaan absoluuttinen HTTP(S)-osoite")
            if ("timezone" in channel) != ("timezone_basis" in channel):
                errors.append(f"{channel_loc}: timezone ja timezone_basis on annettava yhdessä")
    return by_id


def validate_instance_configs(root: Path) -> list[str]:
    """Tarkista instanssin määritysten tunnisteet, viittaukset ja turvalliset esimerkit."""
    errors: list[str] = []
    root = root.resolve()
    registry = validate_registry(root, errors)

    task_types: dict[str, dict] = {}
    task_type_dir = root / "config/task-types"
    if task_type_dir.exists():
        for path in sorted(task_type_dir.glob("*.json")):
            data = read_json(path, errors)
            loc = str(path.relative_to(root))
            if not isinstance(data, dict):
                errors.append(f"{loc}: juuren on oltava JSON-objekti")
                continue
            required = {
                "schema_version", "id", "description", "config_schema", "defaults",
                "overridable_paths", "processing", "reporting", "default_sources",
                "required_sources", "instruction",
            }
            if set(data) != required:
                errors.append(f"{loc}: kenttäjoukko ei vastaa tehtävätyypin sopimusta")
            task_id = data.get("id")
            if not isinstance(task_id, str) or not SLUG.fullmatch(task_id):
                errors.append(f"{loc}.id: virheellinen slug-tunniste")
            elif task_id in task_types:
                errors.append(f"{loc}.id: duplikaattitunniste {task_id}")
            else:
                task_types[task_id] = data
            if data.get("schema_version") != "1.0.0":
                errors.append(f"{loc}.schema_version: odotetaan arvoa 1.0.0")
            if not isinstance(data.get("description"), str) or not data["description"].strip():
                errors.append(f"{loc}.description: ei saa olla tyhjä")
            ref = data.get("config_schema")
            if not isinstance(ref, dict) or ref.get("repository") != "software" or not str(ref.get("path", "")).startswith("schemas/"):
                errors.append(f"{loc}.config_schema: viitteen on osoitettava ohjelmistorepon schemas/-polkuun")
            for field in ("defaults", "processing", "reporting"):
                if not isinstance(data.get(field), dict):
                    errors.append(f"{loc}.{field}: arvon on oltava objekti")
            paths = data.get("overridable_paths")
            if not isinstance(paths, list) or any(not isinstance(item, str) or not item.startswith("/") for item in paths):
                errors.append(f"{loc}.overridable_paths: käytä JSON Pointer -polkuja")
            elif any(item in PROTECTED_PATHS or any(item.startswith(p + "/") for p in PROTECTED_PATHS) for item in paths):
                errors.append(f"{loc}.overridable_paths: suojattua asetusta ei saa ylikirjoittaa")
            for field in ("default_sources", "required_sources"):
                if not isinstance(data.get(field), list):
                    errors.append(f"{loc}.{field}: arvon on oltava taulukko")
            check_instruction(root, data.get("instruction"), f"{loc}.instruction", errors)

            defaults = data.get("default_sources", [])
            required_sources = data.get("required_sources", [])
            if isinstance(defaults, list) and isinstance(required_sources, list):
                default_pairs = set()
                for source_ref in defaults:
                    if not isinstance(source_ref, dict):
                        errors.append(f"{loc}.default_sources: lähdeviittauksen on oltava objekti")
                        continue
                    source_id = source_ref.get("source_id")
                    source = registry.get(source_id) if isinstance(source_id, str) else None
                    if source is None:
                        errors.append(f"{loc}.default_sources: tuntematon source_id {source_id}")
                        continue
                    channels = source_ref.get("channels")
                    known_channels = {item.get("channel_id") for item in source.get("channels", []) if isinstance(item, dict)}
                    if not isinstance(channels, list) or not channels:
                        errors.append(f"{loc}.default_sources: kanavat on valittava eksplisiittisesti")
                    else:
                        for channel_id in channels:
                            if channel_id not in known_channels:
                                errors.append(f"{loc}.default_sources: {source_id}/{channel_id} ei kuulu lähteeseen")
                            default_pairs.add((source_id, channel_id))
                for required_ref in required_sources:
                    if not isinstance(required_ref, dict):
                        errors.append(f"{loc}.required_sources: pakollisen parin on oltava objekti")
                        continue
                    pair = (required_ref.get("source_id"), required_ref.get("channel_id"))
                    if pair not in default_pairs:
                        errors.append(f"{loc}.required_sources: pakollisen lähde-kanavaparin on esiinnyttävä default_sources-listassa")

    profiles: dict[str, dict] = {}
    profile_dir = root / "config/profiles"
    if profile_dir.exists():
        for path in sorted(profile_dir.glob("*.json")):
            data = read_json(path, errors)
            loc = str(path.relative_to(root))
            if not isinstance(data, dict):
                errors.append(f"{loc}: juuren on oltava JSON-objekti")
                continue
            if set(data) != {"schema_version", "id", "task_type", "description", "settings", "instruction"}:
                errors.append(f"{loc}: kenttäjoukko ei vastaa profiilin sopimusta")
            profile_id = data.get("id")
            if not isinstance(profile_id, str) or not SLUG.fullmatch(profile_id):
                errors.append(f"{loc}.id: virheellinen slug-tunniste")
            elif profile_id in profiles:
                errors.append(f"{loc}.id: duplikaattitunniste {profile_id}")
            else:
                profiles[profile_id] = data
            if data.get("schema_version") != "1.0.0":
                errors.append(f"{loc}.schema_version: odotetaan arvoa 1.0.0")
            if data.get("task_type") not in task_types:
                errors.append(f"{loc}.task_type: tuntematon tehtävätyyppi")
            if not isinstance(data.get("settings"), dict):
                errors.append(f"{loc}.settings: arvon on oltava objekti")
            check_instruction(root, data.get("instruction"), f"{loc}.instruction", errors)

    topic_ids: set[str] = set()
    tracking_ids: set[str] = set()
    topic_dir = root / "config/topics"
    if topic_dir.exists():
        for path in sorted(topic_dir.glob("*.json")):
            data = read_json(path, errors)
            loc = str(path.relative_to(root))
            if not isinstance(data, dict):
                errors.append(f"{loc}: juuren on oltava JSON-objekti")
                continue
            required = {
                "schema_version", "topic_id", "tracking_id", "task_type", "enabled",
                "profiles", "interval", "settings", "source_registry",
                "source_selection", "instruction",
            }
            if set(data) != required:
                errors.append(f"{loc}: kenttäjoukko ei vastaa aihekohtaisen määrityksen sopimusta")
            topic_id = data.get("topic_id")
            tracking_id = data.get("tracking_id")
            if not isinstance(topic_id, str) or not SLUG.fullmatch(topic_id) or topic_id in topic_ids:
                errors.append(f"{loc}.topic_id: virheellinen tai duplikaatti")
            else:
                topic_ids.add(topic_id)
            if not is_uuid4(tracking_id) or tracking_id in tracking_ids:
                errors.append(f"{loc}.tracking_id: tunnisteen on oltava yksilöllinen UUIDv4")
            else:
                tracking_ids.add(tracking_id)
            if data.get("schema_version") != "1.0.0":
                errors.append(f"{loc}.schema_version: odotetaan arvoa 1.0.0")
            task_type = data.get("task_type")
            if task_type not in task_types:
                errors.append(f"{loc}.task_type: tuntematon tehtävätyyppi")
            profile_list = data.get("profiles")
            if not isinstance(profile_list, list):
                errors.append(f"{loc}.profiles: arvon on oltava järjestetty taulukko")
            else:
                seen_profiles: set[str] = set()
                for profile_id in profile_list:
                    profile = profiles.get(profile_id) if isinstance(profile_id, str) else None
                    if profile is None:
                        errors.append(f"{loc}.profiles: tuntematon profiili {profile_id}")
                    elif profile.get("task_type") != task_type:
                        errors.append(f"{loc}.profiles: profiilin {profile_id} tehtävätyyppi ei vastaa aihetta")
                    if profile_id in seen_profiles:
                        errors.append(f"{loc}.profiles: profiili {profile_id} esiintyy kahdesti")
                    seen_profiles.add(profile_id)
            if not isinstance(data.get("enabled"), bool):
                errors.append(f"{loc}.enabled: arvon on oltava totuusarvo")
            interval = data.get("interval")
            if not isinstance(interval, dict) or set(interval) != {"value", "unit"}:
                errors.append(f"{loc}.interval: odotetaan value- ja unit-kentät")
            elif not isinstance(interval.get("value"), int) or interval["value"] < 1 or interval.get("unit") not in {"hour", "day", "week"}:
                errors.append(f"{loc}.interval: arvo tai yksikkö ei ole kelvollinen")
            if not isinstance(data.get("settings"), dict):
                errors.append(f"{loc}.settings: arvon on oltava objekti")
            registry_ref = data.get("source_registry")
            if registry_ref != {"repository": "instance", "path": "data/sources/registry.json"}:
                errors.append(f"{loc}.source_registry: viittauksen on osoitettava instanssin yhteiseen lähderekisteriin")
            selection = data.get("source_selection")
            if not isinstance(selection, dict) or selection.get("mode") not in {"inherit", "extend", "replace"} or not isinstance(selection.get("entries"), list):
                errors.append(f"{loc}.source_selection: virheellinen mode/entries-rakenne")
            elif selection["mode"] == "inherit" and selection["entries"]:
                errors.append(f"{loc}.source_selection: inherit ei salli entries-merkintöjä")
            check_instruction(root, data.get("instruction"), f"{loc}.instruction", errors)
            if data.get("enabled") is True and "example" in path.stem:
                errors.append(f"{loc}: esimerkkiaihetta ei saa aktivoida")

    maintenance_ids: set[str] = set()
    maintenance_dir = root / "config/maintenance-tasks"
    if maintenance_dir.exists():
        for path in sorted(maintenance_dir.glob("*.json")):
            data = read_json(path, errors)
            loc = str(path.relative_to(root))
            if not isinstance(data, dict):
                errors.append(f"{loc}: juuren on oltava JSON-objekti")
                continue
            required = {
                "schema_version", "maintenance_task_id", "maintenance_type_id",
                "description", "enabled", "scope", "trigger", "settings", "instruction",
            }
            if set(data) != required:
                errors.append(f"{loc}: kenttäjoukko ei vastaa ylläpitotehtävän sopimusta")
            task_id = data.get("maintenance_task_id")
            if not is_uuid4(task_id) or task_id in maintenance_ids:
                errors.append(f"{loc}.maintenance_task_id: tunnisteen on oltava yksilöllinen UUIDv4")
            else:
                maintenance_ids.add(task_id)
            if data.get("schema_version") != "1.0.0":
                errors.append(f"{loc}.schema_version: odotetaan arvoa 1.0.0")
            if not isinstance(data.get("maintenance_type_id"), str) or not SLUG.fullmatch(data["maintenance_type_id"]):
                errors.append(f"{loc}.maintenance_type_id: virheellinen slug-tunniste")
            if not isinstance(data.get("description"), str) or not data["description"].strip():
                errors.append(f"{loc}.description: ei saa olla tyhjä")
            if not isinstance(data.get("enabled"), bool):
                errors.append(f"{loc}.enabled: arvon on oltava totuusarvo")
            scope = data.get("scope")
            if not isinstance(scope, dict) or scope.get("kind") not in {"instance", "tracking_ids", "paths"}:
                errors.append(f"{loc}.scope: laajuuden on oltava eksplisiittinen")
            trigger = data.get("trigger")
            if not isinstance(trigger, dict) or trigger.get("mode") not in {"scheduled", "event", "manual"}:
                errors.append(f"{loc}.trigger: tuntematon käynnistystapa")
            elif trigger["mode"] == "manual" and not trigger.get("requester_id"):
                errors.append(f"{loc}.trigger: manual edellyttää requester_id-viitettä")
            elif trigger["mode"] == "event" and not trigger.get("event_id"):
                errors.append(f"{loc}.trigger: event edellyttää event_id-viitettä")
            elif trigger["mode"] == "scheduled" and not trigger.get("schedule_id"):
                errors.append(f"{loc}.trigger: scheduled edellyttää schedule_id-viitettä")
            settings = data.get("settings")
            if not isinstance(settings, dict):
                errors.append(f"{loc}.settings: arvon on oltava objekti")
            else:
                if settings.get("activity_level") not in {"advisory", "preparatory", "bounded_autonomous"}:
                    errors.append(f"{loc}.settings.activity_level: tuntematon toimintataso")
                if not isinstance(settings.get("allowed_actions"), list):
                    errors.append(f"{loc}.settings.allowed_actions: arvon on oltava allowlist-taulukko")
                if settings.get("activity_level") != "bounded_autonomous" and settings.get("allowed_actions"):
                    errors.append(f"{loc}.settings.allowed_actions: allowlist on sallittu vain rajatussa itsenäisessä tilassa")
            check_instruction(root, data.get("instruction"), f"{loc}.instruction", errors)

    return errors


def main() -> int:
    """Käsittele komentorivivalitsin ja palauta validoinnin tulos."""
    parser = argparse.ArgumentParser(description="Validoi Aiheseurannan vaiheen 3 määritykset.")
    parser.add_argument("--instance-root", type=Path, default=Path("../instance"))
    args = parser.parse_args()
    errors = validate_instance_configs(args.instance_root)
    if errors:
        for error in errors:
            print(f"Virhe: {error}", file=sys.stderr)
        return 1
    print("Instanssin määritysten tunnisteet, viittaukset ja peruseheys ovat kunnossa.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
