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
from datetime import datetime
import re
import sys
import uuid
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    from .task_queue import parse_cron
except ImportError:  # Suora suoritus GitHub Actionsissa.
    from task_queue import parse_cron


SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]*$")
SHA = re.compile(r"^[0-9a-f]{40}$")
PROTECTED_KEYS = {
    "timezone", "topic_id", "task_type", "run_id", "tracking_id",
    "software_revision", "instance_revision", "schema_version",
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



def check_protected_keys(value: object, location: str, errors: list[str]) -> None:
    """Estä tunnisteiden, revisioiden ja järjestelmätason asetusten ylikirjoitus."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key in PROTECTED_KEYS:
                errors.append(f"{location}: suojattua avainta ei saa määrittää tässä tasossa ({key})")
            check_protected_keys(child, f"{location}/{key}", errors)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            check_protected_keys(child, f"{location}[{index}]", errors)


def validate_source_entries(entries: object, registry: dict[str, dict], location: str,
                            errors: list[str]) -> set[tuple[str, str]]:
    """Tarkista lähdevalintojen rekisteri- ja kanavaviittaukset."""
    pairs: set[tuple[str, str]] = set()
    if not isinstance(entries, list):
        errors.append(f"{location}: arvon on oltava taulukko")
        return pairs
    for index, entry in enumerate(entries):
        loc = f"{location}[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{loc}: lähdeviittauksen on oltava objekti")
            continue
        source_id = entry.get("source_id")
        source = registry.get(source_id) if isinstance(source_id, str) else None
        if source is None:
            errors.append(f"{loc}: tuntematon source_id {source_id}")
            continue
        channels = entry.get("channels")
        if not isinstance(channels, list) or not channels:
            errors.append(f"{loc}: kanavat on valittava eksplisiittisesti")
            continue
        known = {
            channel.get("channel_id")
            for channel in source.get("channels", [])
            if isinstance(channel, dict)
        }
        for channel_id in channels:
            pair = (source_id, channel_id)
            if not isinstance(channel_id, str) or channel_id not in known:
                errors.append(f"{loc}: {source_id}/{channel_id} ei kuulu lähteeseen")
            elif pair in pairs:
                errors.append(f"{loc}: sama lähde–kanavapari esiintyy useammin kuin kerran")
            else:
                pairs.add(pair)
    return pairs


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
        elif any(not isinstance(region, str) or not re.fullmatch(r"[A-Z]{2}|global", region) for region in source["regions"]):
            errors.append(f"{loc}.regions: käytä ISO 3166-1 alpha-2 -koodeja tai arvoa global")
        if isinstance(source.get("languages"), list) and any(
            not isinstance(language, str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", language)
            for language in source["languages"]
        ):
            errors.append(f"{loc}.languages: käytä BCP 47 -kielitunnisteita")
        if not isinstance(source.get("technical_access"), dict):
            errors.append(f"{loc}.technical_access: arvon on oltava objekti")

        if ("timezone" in source) != ("timezone_basis" in source):
            errors.append(f"{loc}: timezone ja timezone_basis on annettava yhdessä")
        if "timezone" in source and isinstance(source.get("timezone"), str):
            try:
                ZoneInfo(source["timezone"])
            except ZoneInfoNotFoundError:
                errors.append(f"{loc}.timezone: virheellinen IANA-aikavyöhyketunniste")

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
            if not isinstance(channel.get("technical_access"), dict):
                errors.append(f"{channel_loc}.technical_access: arvon on oltava objekti")
            for optional_list in ("languages", "regions"):
                values = channel.get(optional_list)
                if values is not None and not isinstance(values, list):
                    errors.append(f"{channel_loc}.{optional_list}: arvon on oltava taulukko")
            if ("timezone" in channel) != ("timezone_basis" in channel):
                errors.append(f"{channel_loc}: timezone ja timezone_basis on annettava yhdessä")
            if "timezone" in channel and isinstance(channel.get("timezone"), str):
                try:
                    ZoneInfo(channel["timezone"])
                except ZoneInfoNotFoundError:
                    errors.append(f"{channel_loc}.timezone: virheellinen IANA-aikavyöhyketunniste")
    return by_id



def validate_markdown_links(root: Path, errors: list[str]) -> None:
    """Tarkista instanssin Markdown-tiedostojen suhteelliset sisäiset linkit."""
    link_pattern = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
    for markdown in sorted(root.rglob("*.md")):
        try:
            content = markdown.read_text(encoding="utf-8")
        except OSError as error:
            errors.append(f"{markdown.relative_to(root)}: Markdown-tiedoston lukeminen epäonnistui: {error}")
            continue
        # Koodiaidoissa olevat esimerkit eivät ole dokumentin navigointilinkkejä.
        content = re.sub(r"^\s*\x60{3}.*?^\s*\x60{3}\s*$", "", content, flags=re.MULTILINE | re.DOTALL)
        for target in link_pattern.findall(content):
            target = target.strip().strip("<>")
            if not target or target.startswith(("#", "http://", "https://", "mailto:", "tel:")):
                continue
            local_path = target.split("#", 1)[0].split("?", 1)[0]
            if not local_path:
                continue
            resolved = (markdown.parent / local_path).resolve()
            try:
                resolved.relative_to(root.resolve())
            except ValueError:
                errors.append(f"{markdown.relative_to(root)}: linkki poistuu instanssireposta ({target})")
                continue
            if not resolved.exists():
                errors.append(f"{markdown.relative_to(root)}: rikkinäinen sisäinen linkki ({target})")


def validate_execution_policy(
    value: object, location: str, errors: list[str], *, require_claim: bool = False,
) -> None:
    """Varmista tehtävä-/vastaanottopolitiikka ja tarvittaessa V2-tuottajan claim-rajat."""
    if not isinstance(value, dict) or set(value) != {"task", "receiver"}:
        errors.append(f"{location}: vaaditaan task- ja receiver-politiikat")
        return
    for phase in ("task", "receiver"):
        policy = value.get(phase)
        loc = f"{location}.{phase}"
        base_fields = {"deadline_seconds", "retry"}
        claim_fields = {"claim_lease_seconds", "heartbeat_interval_seconds", "max_claim_attempts"}
        expected = base_fields | (claim_fields if phase == "task" and require_claim else set())
        allowed = base_fields | (claim_fields if phase == "task" else set())
        if not isinstance(policy, dict):
            errors.append(f"{loc}: politiikan on oltava olio")
            continue
        if phase == "task" and require_claim and not claim_fields.issubset(policy):
            errors.append(f"{loc}: claim-lease-asetukset on annettava yhtenä kokonaisuutena ({sorted(claim_fields)})")
            continue
        if not expected.issubset(policy) or set(policy) - allowed:
            errors.append(f"{loc}: vaaditut kentät ovat {sorted(expected)}; sallitut kentät {sorted(allowed)}")
            continue
        if phase == "task" and bool(claim_fields.intersection(policy)) and not claim_fields.issubset(policy):
            errors.append(f"{loc}: claim-lease-asetukset on annettava yhtenä kokonaisuutena")
        if type(policy.get("deadline_seconds")) is not int or policy["deadline_seconds"] < 1:
            errors.append(f"{loc}.deadline_seconds: arvon on oltava positiivinen kokonaisluku")
        retry = policy.get("retry")
        fields = {"max_attempts", "initial_delay_seconds", "multiplier", "max_delay_seconds", "jitter_percent"}
        if not isinstance(retry, dict) or set(retry) != fields:
            errors.append(f"{loc}.retry: retry-kenttien on oltava täsmälleen {sorted(fields)}")
            continue
        for field in ("max_attempts", "initial_delay_seconds", "max_delay_seconds"):
            if type(retry.get(field)) is not int or retry[field] < 1:
                errors.append(f"{loc}.retry.{field}: arvon on oltava positiivinen kokonaisluku")
        if type(retry.get("multiplier")) not in (int, float) or retry["multiplier"] < 1:
            errors.append(f"{loc}.retry.multiplier: arvon on oltava vähintään 1")
        if type(retry.get("jitter_percent")) is not int or not 0 <= retry["jitter_percent"] <= 100:
            errors.append(f"{loc}.retry.jitter_percent: arvon on oltava kokonaisluku 0–100")
        if phase == "task" and claim_fields.issubset(policy):
            lease = policy["claim_lease_seconds"]
            heartbeat = policy["heartbeat_interval_seconds"]
            attempts = policy["max_claim_attempts"]
            if type(lease) is not int or lease < 30:
                errors.append(f"{loc}.claim_lease_seconds: arvon on oltava kokonaisluku vähintään 30")
            if type(heartbeat) is not int or heartbeat < 10:
                errors.append(f"{loc}.heartbeat_interval_seconds: arvon on oltava kokonaisluku vähintään 10")
            elif type(lease) is int and heartbeat >= lease:
                errors.append(f"{loc}.heartbeat_interval_seconds: arvon on oltava claim-leasea lyhyempi")
            if type(attempts) is not int or attempts < 1:
                errors.append(f"{loc}.max_claim_attempts: arvon on oltava positiivinen kokonaisluku")



def leaves(value: object, prefix: str = "") -> list[str]:
    """Palauta asetusten lehtipolut JSON Pointer -muodossa."""
    if isinstance(value, dict):
        return [
            path
            for key, child in value.items()
            for path in leaves(child, prefix + "/" + str(key).replace("~", "~0").replace("/", "~1"))
        ] or ([prefix] if prefix else [])
    return [prefix]


def merge(base: dict, override: dict) -> dict:
    """Yhdistä asetukset deterministisesti siten, että myöhempi arvo voittaa."""
    result = json.loads(json.dumps(base))
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge(result[key], value)
        else:
            result[key] = value
    return result


def validate_publication_targets(value: object, location: str, errors: list[str]) -> None:
    """Tarkista julkaisukohteiden yhteiset tunniste- ja adapterikentät."""
    if not isinstance(value, list):
        errors.append(f"{location}: arvon on oltava taulukko")
        return
    seen: set[str] = set()
    for index, target in enumerate(value):
        loc = f"{location}[{index}]"
        if not isinstance(target, dict):
            errors.append(f"{loc}: julkaisukohteen on oltava objekti")
            continue
        target_id = target.get("id")
        if not isinstance(target_id, str) or not SLUG.fullmatch(target_id):
            errors.append(f"{loc}.id: virheellinen julkaisukohteen slug-tunniste")
        elif target_id in seen:
            errors.append(f"{loc}.id: julkaisukohteen tunniste esiintyy kahdesti")
        else:
            seen.add(target_id)
        if target.get("format") not in {"rss", "html"}:
            errors.append(f"{loc}.format: tuntematon julkaisumuoto")
        if not isinstance(target.get("enabled"), bool):
            errors.append(f"{loc}.enabled: arvon on oltava totuusarvo")
        if not isinstance(target.get("settings"), dict):
            errors.append(f"{loc}.settings: arvon on oltava objekti")


def validate_instance_configs(root: Path) -> list[str]:
    """Tarkista instanssin määritysten tunnisteet, viittaukset ja turvalliset esimerkit."""
    errors: list[str] = []
    root = root.resolve()
    registry = validate_registry(root, errors)
    validate_markdown_links(root, errors)
    instance_config = read_json(root / "config/instance.json", errors) if (root / "config/instance.json").exists() else {}
    timezone_name = instance_config.get("timezone") if isinstance(instance_config, dict) else None
    queue_workflow = root / ".github/workflows/queue-check.yml"
    if queue_workflow.exists():
        workflow_text = queue_workflow.read_text(encoding="utf-8")
        if re.search(r"(?m)^\s*schedule:\s*$", workflow_text):
            errors.append(
                f"{queue_workflow}: GitHub Actions schedule ei ole sallittu; "
                "kaikki Aiheseuraimen ajastetut tarkistukset käynnistää ulkoinen cron."
            )

    task_types: dict[str, dict] = {}
    task_type_dir = root / "config/task-types"
    if task_type_dir.exists():
        for path in sorted(task_type_dir.glob("*.json")):
            data = read_json(path, errors)
            loc = str(path.relative_to(root))
            if not isinstance(data, dict):
                errors.append(f"{loc}: juuren on oltava JSON-objekti")
                continue
            schema_version = data.get("schema_version")
            if schema_version == "1.0.0":
                required = {
                    "schema_version", "id", "description", "config_schema", "defaults",
                    "overridable_paths", "processing", "reporting", "default_sources",
                    "required_sources", "instruction", "execution_policy",
                }
            elif schema_version == "2.0.0":
                required = {
                    "schema_version", "id", "description", "config_schema", "defaults",
                    "overridable_paths", "processing", "default_sources",
                    "required_sources", "instruction", "execution_policy",
                }
            else:
                required = set()
                errors.append(f"{loc}.schema_version: tuettu tehtävätyypin versio on 1.0.0 tai 2.0.0")
            if set(data) != required:
                errors.append(f"{loc}: kenttäjoukko ei vastaa tehtävätyypin sopimusta {schema_version}")
            task_id = data.get("id")
            if not isinstance(task_id, str) or not SLUG.fullmatch(task_id):
                errors.append(f"{loc}.id: virheellinen slug-tunniste")
            elif task_id in task_types:
                errors.append(f"{loc}.id: duplikaattitunniste {task_id}")
            else:
                task_types[task_id] = data
            if not isinstance(data.get("description"), str) or not data["description"].strip():
                errors.append(f"{loc}.description: ei saa olla tyhjä")
            ref = data.get("config_schema")
            if not isinstance(ref, dict) or ref.get("repository") != "software" or not str(ref.get("path", "")).startswith("schemas/"):
                errors.append(f"{loc}.config_schema: viitteen on osoitettava ohjelmistorepon schemas/-polkuun")
            required_object_fields = ("defaults", "processing", "reporting") if schema_version == "1.0.0" else ("defaults", "processing")
            for field in required_object_fields:
                if not isinstance(data.get(field), dict):
                    errors.append(f"{loc}.{field}: arvon on oltava objekti")
            validate_execution_policy(data.get("execution_policy"), f"{loc}.execution_policy", errors)
            check_protected_keys(data.get("defaults"), f"{loc}.defaults", errors)
            defaults_settings = data.get("defaults", {})
            if isinstance(defaults_settings, dict):
                discovery = defaults_settings.get("source_discovery")
                addition = defaults_settings.get("source_registry_addition")
                if isinstance(discovery, dict) and discovery.get("mode") not in {"disabled", "use_unregistered"}:
                    errors.append(f"{loc}.defaults.source_discovery.mode: tuntematon arvo")
                if isinstance(addition, dict) and addition.get("mode") not in {"disabled", "propose", "automatic"}:
                    errors.append(f"{loc}.defaults.source_registry_addition.mode: tuntematon arvo")
            paths = data.get("overridable_paths")
            if not isinstance(paths, list) or any(not isinstance(item, str) or not item.startswith("/") for item in paths):
                errors.append(f"{loc}.overridable_paths: käytä JSON Pointer -polkuja")
            elif any(
                any(segment in PROTECTED_KEYS for segment in item.split("/")[1:])
                for item in paths
            ):
                errors.append(f"{loc}.overridable_paths: suojattua asetusta ei saa ylikirjoittaa")
            for field in ("default_sources", "required_sources"):
                if not isinstance(data.get(field), list):
                    errors.append(f"{loc}.{field}: arvon on oltava taulukko")
            check_instruction(root, data.get("instruction"), f"{loc}.instruction", errors)

            defaults = data.get("default_sources", [])
            required_sources = data.get("required_sources", [])
            if isinstance(defaults, list):
                allowed_roles = {"primary", "discovery", "verification", "official_confirmation", "context"}
                for source_ref in defaults:
                    if isinstance(source_ref, dict):
                        if type(source_ref.get("priority")) is not int or not 1 <= source_ref["priority"] <= 5:
                            errors.append(f"{loc}.default_sources: priority-arvon on oltava kokonaisluku 1–5")
                        roles = source_ref.get("roles")
                        if not isinstance(roles, list) or not roles or any(role not in allowed_roles for role in roles):
                            errors.append(f"{loc}.default_sources: roles-listassa on oltava tunnettuja rooleja")
            default_pairs = validate_source_entries(defaults, registry, f"{loc}.default_sources", errors)
            if isinstance(required_sources, list):
                for required_ref in required_sources:
                    if not isinstance(required_ref, dict):
                        errors.append(f"{loc}.required_sources: pakollisen parin on oltava objekti")
                        continue
                    pair = (required_ref.get("source_id"), required_ref.get("channel_id"))
                    if pair not in default_pairs:
                        errors.append(f"{loc}.required_sources: pakollisen lähde–kanavaparin on esiinnyttävä default_sources-listassa")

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
            check_protected_keys(data.get("settings"), f"{loc}.settings", errors)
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
            topic_version = data.get("schema_version")
            required = {
                "schema_version", "topic_id", "tracking_id", "task_type", "enabled",
                "profiles", "interval", "initial_due_at", "settings", "source_registry",
                "source_selection", "instruction",
            }
            if topic_version == "2.0.0":
                required.add("publication_targets")
            elif topic_version != "1.0.0":
                errors.append(f"{loc}.schema_version: tuettu tracking-määrityksen versio on 1.0.0 tai 2.0.0")
            if set(data) != required:
                errors.append(f"{loc}: kenttäjoukko ei vastaa aihekohtaisen määrityksen sopimusta {topic_version}")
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
            task_type = data.get("task_type")
            if task_type not in task_types:
                errors.append(f"{loc}.task_type: tuntematon tehtävätyyppi")
            elif task_types[task_type].get("schema_version") != ("2.0.0" if topic_version == "2.0.0" else "1.0.0"):
                errors.append(f"{loc}.task_type: tehtävätyypin ja tracking-määrityksen sopimusversiot eivät vastaa toisiaan")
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
            due_at = data.get("initial_due_at")
            try:
                parsed_due = datetime.fromisoformat(due_at) if isinstance(due_at, str) else None
                if parsed_due is None or parsed_due.tzinfo is None or parsed_due.utcoffset() is None:
                    raise ValueError("UTC-offset puuttuu")
            except ValueError:
                parsed_due = None
                errors.append(f"{loc}.initial_due_at: vaaditaan offsetillinen ISO 8601 -aikaleima")
            if parsed_due is not None and timezone_name:
                try:
                    local_due = parsed_due.astimezone(ZoneInfo(timezone_name))
                    if parsed_due.utcoffset() != local_due.utcoffset():
                        errors.append(f"{loc}.initial_due_at: UTC-offset ei vastaa instanssin IANA-aikavyöhykettä")
                except (ZoneInfoNotFoundError, ValueError):
                    errors.append(f"{loc}.initial_due_at: instanssin aikavyöhyke ei ole kelvollinen")
            interval = data.get("interval")
            if not isinstance(interval, dict) or set(interval) != {"value", "unit"}:
                errors.append(f"{loc}.interval: odotetaan value- ja unit-kentät")
            elif not isinstance(interval.get("value"), int) or interval["value"] < 1 or interval.get("unit") not in {"minute", "hour", "day", "week", "month"}:
                errors.append(f"{loc}.interval: arvo tai yksikkö ei ole kelvollinen")
            if not isinstance(data.get("settings"), dict):
                errors.append(f"{loc}.settings: arvon on oltava objekti")
            check_protected_keys(data.get("settings"), f"{loc}.settings", errors)
            registry_ref = data.get("source_registry")
            if registry_ref != {"repository": "instance", "path": "data/sources/registry.json"}:
                errors.append(f"{loc}.source_registry: viittauksen on osoitettava instanssin yhteiseen lähderekisteriin")
            selection = data.get("source_selection")
            if not isinstance(selection, dict) or selection.get("mode") not in {"inherit", "extend", "replace"} or not isinstance(selection.get("entries"), list):
                errors.append(f"{loc}.source_selection: virheellinen mode/entries-rakenne")
            else:
                selected_pairs = validate_source_entries(
                    selection["entries"], registry, f"{loc}.source_selection.entries", errors
                )
                if selection["mode"] == "inherit" and selection["entries"]:
                    errors.append(f"{loc}.source_selection: inherit ei salli entries-merkintöjä")
                required_pairs = {
                    (item.get("source_id"), item.get("channel_id"))
                    for item in task_types.get(task_type, {}).get("required_sources", [])
                    if isinstance(item, dict)
                }
                if selection["mode"] == "replace" and not required_pairs.issubset(selected_pairs):
                    # Pakolliset oletusparit voidaan täydentää valmiiseen listaan.
                    missing = required_pairs - selected_pairs
                    if not missing.issubset(default_pairs):
                        errors.append(f"{loc}.source_selection: pakollinen lähde–kanavapari puuttuu")
            check_instruction(root, data.get("instruction"), f"{loc}.instruction", errors)
            if topic_version == "2.0.0":
                validate_publication_targets(data.get("publication_targets"), f"{loc}.publication_targets", errors)
            if data.get("enabled") is True and "example" in path.stem:
                errors.append(f"{loc}: esimerkkiaihetta ei saa aktivoida")


    production_ids: set[str] = set()
    production_definitions: dict[str, dict] = {}
    production_dir = root / "config/production-tasks"
    if production_dir.exists():
        for path in sorted(production_dir.glob("*.json")):
            data = read_json(path, errors)
            loc = str(path.relative_to(root))
            if not isinstance(data, dict):
                errors.append(f"{loc}: juuren on oltava JSON-objekti")
                continue
            required = {
                "schema_version", "production_task_id", "description", "enabled",
                "task_type", "settings", "inputs", "publication_targets",
                "instruction", "execution", "execution_policy",
            }
            optional = {"topic_id", "profiles", "source_registry", "source_selection", "period", "legacy_ids"}
            if not required.issubset(data) or set(data) - required - optional:
                errors.append(f"{loc}: kenttäjoukko ei vastaa production-tehtävän sopimusta")
            production_id = data.get("production_task_id")
            if not isinstance(production_id, str) or not SLUG.fullmatch(production_id) or production_id in production_ids:
                errors.append(f"{loc}.production_task_id: tunnisteen on oltava yksilöllinen slug")
            else:
                production_ids.add(production_id)
                production_definitions[production_id] = data
            legacy_ids = data.get("legacy_ids", [])
            if not isinstance(legacy_ids, list) or any(not is_uuid4(value) for value in legacy_ids):
                errors.append(f"{loc}.legacy_ids: vanhojen tunnisteiden on oltava UUIDv4-luettelo")
            else:
                for legacy_id in legacy_ids:
                    if legacy_id in production_ids:
                        errors.append(f"{loc}.legacy_ids: tunniste on jo käytössä ({legacy_id})")
                    else:
                        production_ids.add(legacy_id)
                        production_definitions[legacy_id] = data
            if data.get("schema_version") != "1.0.0":
                errors.append(f"{loc}.schema_version: odotetaan arvoa 1.0.0")
            if not isinstance(data.get("description"), str) or not data["description"].strip():
                errors.append(f"{loc}.description: ei saa olla tyhjä")
            if not isinstance(data.get("enabled"), bool):
                errors.append(f"{loc}.enabled: arvon on oltava totuusarvo")
            if data.get("enabled") is True and "example" in path.stem:
                errors.append(f"{loc}: esimerkinomaista production-tehtävää ei saa aktivoida")
            task_type_id = data.get("task_type")
            task_type = task_types.get(task_type_id) if isinstance(task_type_id, str) else None
            if task_type is None:
                errors.append(f"{loc}.task_type: tuntematon tehtävätyyppi")
            elif task_type.get("schema_version") != "2.0.0":
                errors.append(f"{loc}.task_type: production-tehtävä edellyttää tehtävätyypin sopimusversiota 2.0.0")
            period = data.get("period")
            period_requirement = task_type.get("processing", {}).get("period_requirement") if isinstance(task_type, dict) else None
            if period_requirement == "required" and period is None:
                errors.append(f"{loc}.period: tehtävätyyppi edellyttää aikaväliä")
            if period_requirement == "not_used" and period is not None:
                errors.append(f"{loc}.period: tehtävätyyppi ei käytä aikaväliä")
            if period is not None:
                if not isinstance(period, dict) or set(period) != {"from", "to"}:
                    errors.append(f"{loc}.period: kenttäjoukon on oltava from ja to")
                else:
                    try:
                        period_from = datetime.fromisoformat(period["from"])
                        if period_from.tzinfo is None or period_from.utcoffset() is None:
                            raise ValueError("UTC-offset puuttuu")
                        if timezone_name and period_from.utcoffset() != period_from.astimezone(ZoneInfo(timezone_name)).utcoffset():
                            errors.append(f"{loc}.period.from: UTC-offset ei vastaa instanssin aikavyöhykettä")
                        if period["to"] is not None:
                            period_to = datetime.fromisoformat(period["to"])
                            if period_to.tzinfo is None or period_to.utcoffset() is None:
                                raise ValueError("UTC-offset puuttuu")
                            if timezone_name and period_to.utcoffset() != period_to.astimezone(ZoneInfo(timezone_name)).utcoffset():
                                errors.append(f"{loc}.period.to: UTC-offset ei vastaa instanssin aikavyöhykettä")
                            if period_to <= period_from:
                                errors.append(f"{loc}.period.to: loppuajan on oltava alkuaikaa myöhempi")
                    except (TypeError, ValueError, ZoneInfoNotFoundError):
                        errors.append(f"{loc}.period: from/to-arvojen on oltava offsetillisia ISO 8601 -aikaleimoja tai to=null")
            topic_id = data.get("topic_id")
            if topic_id is not None and topic_id not in topic_ids:
                errors.append(f"{loc}.topic_id: viitattua aihetta ei löydy")
            profile_list = data.get("profiles", [])
            if not isinstance(profile_list, list):
                errors.append(f"{loc}.profiles: arvon on oltava järjestetty taulukko")
            else:
                seen_profiles: set[str] = set()
                for profile_id in profile_list:
                    profile = profiles.get(profile_id) if isinstance(profile_id, str) else None
                    if profile is None:
                        errors.append(f"{loc}.profiles: tuntematon profiili {profile_id}")
                    elif profile.get("task_type") != task_type_id:
                        errors.append(f"{loc}.profiles: profiilin {profile_id} tehtävätyyppi ei vastaa tuotantotehtävää")
                    if profile_id in seen_profiles:
                        errors.append(f"{loc}.profiles: profiili {profile_id} esiintyy kahdesti")
                    seen_profiles.add(profile_id)
            if not isinstance(data.get("settings"), dict):
                errors.append(f"{loc}.settings: arvon on oltava objekti")
            check_protected_keys(data.get("settings"), f"{loc}.settings", errors)
            inputs = data.get("inputs")
            if not isinstance(inputs, list):
                errors.append(f"{loc}.inputs: arvon on oltava taulukko")
            else:
                input_ids: set[str] = set()
                for index, item in enumerate(inputs):
                    item_loc = f"{loc}.inputs[{index}]"
                    if not isinstance(item, dict):
                        errors.append(f"{item_loc}: syöteviittauksen on oltava objekti")
                        continue
                    if set(item) != {"id", "kind", "repository", "path"}:
                        errors.append(f"{item_loc}: syöteviittauksen kentät eivät vastaa sopimusta")
                    item_id = item.get("id")
                    if not isinstance(item_id, str) or not SLUG.fullmatch(item_id) or item_id in input_ids:
                        errors.append(f"{item_loc}.id: virheellinen tai duplikaatti")
                    else:
                        input_ids.add(item_id)
                    if item.get("repository") not in {"instance", "software"}:
                        errors.append(f"{item_loc}.repository: arvon on oltava instance tai software")
                    elif item.get("repository") == "instance":
                        candidate = (root / str(item.get("path", ""))).resolve()
                        try:
                            candidate.relative_to(root.resolve())
                        except ValueError:
                            errors.append(f"{item_loc}.path: syötepolku poistuu instanssireposta")
                        else:
                            if not candidate.is_file():
                                errors.append(f"{item_loc}.path: instanssin syötetiedostoa ei löydy")
                    if not isinstance(item.get("kind"), str) or not SLUG.fullmatch(item["kind"]):
                        errors.append(f"{item_loc}.kind: virheellinen aineistotyyppi")
            source_registry = data.get("source_registry")
            if source_registry is not None and source_registry != {"repository": "instance", "path": "data/sources/registry.json"}:
                errors.append(f"{loc}.source_registry: viittauksen on osoitettava instanssin yhteiseen lähderekisteriin")
            selection = data.get("source_selection")
            if selection is not None:
                if not isinstance(selection, dict) or selection.get("mode") not in {"inherit", "extend", "replace"} or not isinstance(selection.get("entries"), list):
                    errors.append(f"{loc}.source_selection: virheellinen mode/entries-rakenne")
                else:
                    validate_source_entries(selection["entries"], registry, f"{loc}.source_selection.entries", errors)
                    if selection["mode"] == "inherit" and selection["entries"]:
                        errors.append(f"{loc}.source_selection: inherit ei salli entries-merkintöjä")
                    if source_registry is None:
                        errors.append(f"{loc}.source_registry: lähdevalinta edellyttää lähderekisteriviittausta")
            validate_publication_targets(data.get("publication_targets"), f"{loc}.publication_targets", errors)
            execution = data.get("execution")
            if not isinstance(execution, dict) or execution.get("mode") not in {"manual", "scheduled", "event"}:
                errors.append(f"{loc}.execution: käynnistystavan on oltava manual, scheduled tai event")
            elif execution.get("mode") == "manual" and set(execution) != {"mode"}:
                errors.append(f"{loc}.execution: manual ei salli schedule- tai event_type-kenttiä")
            elif execution.get("mode") == "scheduled" and (set(execution) != {"mode", "schedule"} or not isinstance(execution.get("schedule"), str) or not execution["schedule"].strip()):
                errors.append(f"{loc}.execution: scheduled edellyttää vain ei-tyhjää schedule-kenttää")
            elif execution.get("mode") == "event" and (set(execution) != {"mode", "event_type"} or not isinstance(execution.get("event_type"), str) or not IDENTIFIER.fullmatch(execution["event_type"])):
                errors.append(f"{loc}.execution: event edellyttää vain kelvollista event_type-kenttää")
            if task_type is not None:
                check_instruction(root, data.get("instruction"), f"{loc}.instruction", errors)
                allowed = set(task_type.get("overridable_paths", []))
                merged = dict(task_type.get("defaults", {}))
                for profile_id in profile_list if isinstance(profile_list, list) else []:
                    profile = profiles.get(profile_id)
                    if profile:
                        for setting_path in leaves(profile[1].get("settings", {})):
                            if setting_path not in allowed:
                                errors.append(f"{profile[0]}: production-profiilin ylikirjoitus ei ole sallittu ({setting_path})")
                        merged = merge(merged, profile[1].get("settings", {}))
                settings = data.get("settings", {})
                for setting_path in leaves(settings):
                    if setting_path not in allowed:
                        errors.append(f"{loc}.settings: production-tehtävän ylikirjoitus ei ole sallittu ({setting_path})")
                merged = merge(merged, settings)
            validate_execution_policy(data.get("execution_policy"), f"{loc}.execution_policy", errors, require_claim=True)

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
                "description", "enabled", "scope", "trigger", "settings", "instruction", "execution_policy",
            }
            optional = {"legacy_ids"}
            if not required.issubset(data) or set(data) - required - optional:
                errors.append(f"{loc}: kenttäjoukko ei vastaa ylläpitotehtävän sopimusta")
            task_id = data.get("maintenance_task_id")
            if not isinstance(task_id, str) or not SLUG.fullmatch(task_id) or task_id in maintenance_ids:
                errors.append(f"{loc}.maintenance_task_id: tunnisteen on oltava yksilöllinen slug")
            else:
                maintenance_ids.add(task_id)
            legacy_ids = data.get("legacy_ids", [])
            if not isinstance(legacy_ids, list) or any(not is_uuid4(value) for value in legacy_ids):
                errors.append(f"{loc}.legacy_ids: vanhojen tunnisteiden on oltava UUIDv4-luettelo")
            else:
                if data.get("enabled") is True and not legacy_ids:
                    errors.append(f"{loc}.legacy_ids: käytössä oleva V1-ylläpitotehtävä edellyttää UUIDv4-aliasta")
                for legacy_id in legacy_ids:
                    if legacy_id in maintenance_ids:
                        errors.append(f"{loc}.legacy_ids: tunniste on jo käytössä ({legacy_id})")
                    else:
                        maintenance_ids.add(legacy_id)
            if data.get("schema_version") != "1.0.0":
                errors.append(f"{loc}.schema_version: odotetaan arvoa 1.0.0")
            if not isinstance(data.get("maintenance_type_id"), str) or not SLUG.fullmatch(data["maintenance_type_id"]):
                errors.append(f"{loc}.maintenance_type_id: virheellinen slug-tunniste")
            if not isinstance(data.get("description"), str) or not data["description"].strip():
                errors.append(f"{loc}.description: ei saa olla tyhjä")
            if not isinstance(data.get("enabled"), bool):
                errors.append(f"{loc}.enabled: arvon on oltava totuusarvo")
            if data.get("enabled") is True and "example" in path.stem:
                errors.append(f"{loc}: esimerkinomaista ylläpitotehtävää ei saa aktivoida")
            scope = data.get("scope")
            if not isinstance(scope, dict) or scope.get("kind") not in {"instance", "tracking_ids", "paths"}:
                errors.append(f"{loc}.scope: laajuuden on oltava eksplisiittinen")
            elif scope.get("kind") == "tracking_ids":
                targets = scope.get("targets")
                if not isinstance(targets, list) or not targets:
                    errors.append(f"{loc}.scope.targets: tracking_ids-laajuus edellyttää tunnisteluetteloa")
                elif any(target not in tracking_ids for target in targets):
                    errors.append(f"{loc}.scope.targets: viittaus tuntemattomaan tracking_id-tunnisteeseen")
            elif scope.get("kind") == "paths":
                targets = scope.get("targets")
                if not isinstance(targets, list) or not targets or any(
                    not isinstance(target, str) or target.startswith("/") or ".." in Path(target).parts
                    for target in targets
                ):
                    errors.append(f"{loc}.scope.targets: paths-laajuus edellyttää turvallisia suhteellisia polkuja")
            validate_execution_policy(data.get("execution_policy"), f"{loc}.execution_policy", errors)
            trigger = data.get("trigger")
            if not isinstance(trigger, dict) or trigger.get("mode") not in {"scheduled", "event", "manual"}:
                errors.append(f"{loc}.trigger: tuntematon käynnistystapa")
            elif trigger["mode"] == "event" and not trigger.get("event_type"):
                errors.append(f"{loc}.trigger: event edellyttää event_type-arvoa")
            elif trigger["mode"] == "scheduled":
                expression = trigger.get("schedule")
                try:
                    parse_cron(expression)
                except (TypeError, ValueError):
                    errors.append(f"{loc}.trigger.schedule: ajastuksen on oltava kelvollinen viisikenttäinen numeerinen cron-lauseke")
            settings = data.get("settings")
            if not isinstance(settings, dict):
                errors.append(f"{loc}.settings: arvon on oltava objekti")
            else:
                check_protected_keys(settings, f"{loc}.settings", errors)
                if settings.get("activity_level") not in {"advisory", "preparatory", "bounded_autonomous"}:
                    errors.append(f"{loc}.settings.activity_level: tuntematon toimintataso")
                if not isinstance(settings.get("allowed_actions"), list):
                    errors.append(f"{loc}.settings.allowed_actions: arvon on oltava allowlist-taulukko")
                if settings.get("activity_level") != "bounded_autonomous" and settings.get("allowed_actions"):
                    errors.append(f"{loc}.settings.allowed_actions: allowlist on sallittu vain rajatussa itsenäisessä tilassa")
            check_instruction(root, data.get("instruction"), f"{loc}.instruction", errors)

    # Ihmiskäyttäjän V2-production-pyynnöt ovat muuttumattomia ja kulutetaan run.trigger-viitteellä.
    production_request_dir = root / "data/production-requests"
    if production_request_dir.exists():
        seen_production_requests: set[str] = set()
        for request_path in sorted(production_request_dir.glob("*.json")):
            request = read_json(request_path, errors)
            loc = str(request_path.relative_to(root))
            if not isinstance(request, dict):
                errors.append(f"{loc}: juuren on oltava JSON-objekti")
                continue
            required_fields = {
                "schema_version", "request_id", "production_task_id",
                "requester_id", "requested_at", "reason",
            }
            if set(request) != required_fields:
                errors.append(f"{loc}: kenttäjoukko ei vastaa production-request-sopimusta")
            request_id = request.get("request_id")
            if not is_uuid4(request_id) or request_path.stem != request_id or request_id in seen_production_requests:
                errors.append(f"{loc}.request_id: tiedostonimen ja yksilöllisen UUIDv4-tunnisteen on vastattava toisiaan")
            elif isinstance(request_id, str):
                seen_production_requests.add(request_id)
            if request.get("schema_version") != "1.0.0":
                errors.append(f"{loc}.schema_version: odotetaan arvoa 1.0.0")
            production_id = request.get("production_task_id")
            if production_id not in production_ids:
                errors.append(f"{loc}.production_task_id: viittaus tuntemattomaan production-tehtävään")
            else:
                definition = production_definitions.get(production_id)
                if definition is not None:
                    if definition.get("enabled") is not True:
                        errors.append(f"{loc}.production_task_id: production-tehtävä ei ole käytössä")
                    if definition.get("execution", {}).get("mode") != "manual":
                        errors.append(f"{loc}.production_task_id: manuaalipyyntö sallitaan vain manual-käynnistystavalle")
            requester_id = request.get("requester_id")
            if not isinstance(requester_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", requester_id):
                errors.append(f"{loc}.requester_id: virheellinen pyytäjätunniste")
            requested_at = request.get("requested_at")
            try:
                parsed_request = datetime.fromisoformat(requested_at)
                if parsed_request.tzinfo is None or parsed_request.utcoffset() is None:
                    raise ValueError("UTC-offset puuttuu")
                if timezone_name:
                    local_request = parsed_request.astimezone(ZoneInfo(timezone_name))
                    if parsed_request.utcoffset() != local_request.utcoffset():
                        errors.append(f"{loc}.requested_at: UTC-offset ei vastaa instanssin aikavyöhykettä")
            except (TypeError, ValueError, ZoneInfoNotFoundError):
                errors.append(f"{loc}.requested_at: vaaditaan offsetillinen ISO 8601 -aikaleima")
            reason = request.get("reason")
            if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
                errors.append(f"{loc}.reason: perustelun on oltava 1–2000 merkkiä")

    # Manuaaliset pyynnöt ovat pysyviä syötteitä; kulutus kirjataan run.json-tietueeseen.
    request_dir = root / "data/maintenance-requests"
    if request_dir.exists():
        for request_path in sorted(request_dir.glob("*.json")):
            request = read_json(request_path, errors)
            loc = str(request_path.relative_to(root))
            if not isinstance(request, dict):
                errors.append(f"{loc}: juuren on oltava JSON-objekti")
                continue
            required_request_fields = {
                "schema_version", "request_id", "maintenance_task_id",
                "requester_id", "requested_at", "reason",
            }
            if set(request) != required_request_fields:
                errors.append(f"{loc}: kenttäjoukko ei vastaa manuaalipyynnön sopimusta")
            request_id = request.get("request_id")
            if not is_uuid4(request_id) or request_path.stem != request_id:
                errors.append(f"{loc}.request_id: tiedostonimen ja UUIDv4-tunnisteen on vastattava toisiaan")
            if request.get("schema_version") != "1.0.0":
                errors.append(f"{loc}.schema_version: odotetaan arvoa 1.0.0")
            if request.get("maintenance_task_id") not in maintenance_ids:
                errors.append(f"{loc}.maintenance_task_id: viittaus tuntemattomaan ylläpitotehtävään")
            requester_id = request.get("requester_id")
            if not isinstance(requester_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", requester_id):
                errors.append(f"{loc}.requester_id: virheellinen pyytäjätunniste")
            requested_at = request.get("requested_at")
            try:
                parsed_request = datetime.fromisoformat(requested_at)
                if parsed_request.tzinfo is None or parsed_request.utcoffset() is None:
                    raise ValueError("UTC-offset puuttuu")
                if timezone_name:
                    local_request = parsed_request.astimezone(ZoneInfo(timezone_name))
                    if parsed_request.utcoffset() != local_request.utcoffset():
                        errors.append(f"{loc}.requested_at: UTC-offset ei vastaa instanssin aikavyöhykettä")
            except (TypeError, ValueError, ZoneInfoNotFoundError):
                errors.append(f"{loc}.requested_at: vaaditaan offsetillinen ISO 8601 -aikaleima")
            reason = request.get("reason")
            if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
                errors.append(f"{loc}.reason: perustelun on oltava 1–2000 merkkiä")

    # Varmista, että manuaali- ja tapahtumatriggerien kulutus on jäljitettävissä.
    run_directory = root / "runs"
    event_index: dict[str, dict] = {}
    if run_directory.exists():
        for event_path in sorted(run_directory.glob("*/events.jsonl")):
            for line_number, line in enumerate(event_path.read_text(encoding="utf-8").splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue  # Skeemavalidointi antaa rivikohtaisen virheen erikseen.
                event_id = event.get("event_id") if isinstance(event, dict) else None
                if isinstance(event_id, str):
                    if event_id in event_index:
                        errors.append(f"{event_path}:{line_number}.event_id: tapahtumatunniste esiintyy useammin kuin kerran")
                    else:
                        event_index[event_id] = event
    consumed_request_ids: set[str] = set()
    consumed_event_ids: set[str] = set()
    consumed_schedule_slots: set[tuple[str, str]] = set()
    if run_directory.exists():
        for run_path in sorted(run_directory.glob("*/run.json")):
            try:
                run = read_json(run_path, errors)
            except Exception:
                continue
            if run.get("run_id") != run_path.parent.name:
                errors.append(f"{run_path}.run_id: tunniste ei vastaa ajohakemiston nimeä")
            if run.get("task_class") != "maintenance":
                continue
            task = run.get("task", {})
            maintenance_id = task.get("maintenance_task_id") if isinstance(task, dict) else None
            consumed = run.get("trigger_consumption", {})
            if not isinstance(consumed, dict):
                continue
            mode = consumed.get("mode")
            if mode == "manual":
                request_id = consumed.get("request_id")
                if request_id in consumed_request_ids:
                    errors.append(f"{run_path}.trigger_consumption.request_id: manuaalipyyntö on kulutettu useammin kuin kerran")
                consumed_request_ids.add(request_id)
                request_path = request_dir / f"{request_id}.json"
                if not request_path.is_file():
                    errors.append(f"{run_path}.trigger_consumption.request_id: kulutettua manuaalipyyntöä ei löydy")
                else:
                    try:
                        request = read_json(request_path, errors)
                        if request.get("maintenance_task_id") != maintenance_id:
                            errors.append(f"{run_path}.trigger_consumption.request_id: pyyntö viittaa eri ylläpitotehtävään")
                    except Exception:
                        pass
            elif mode == "event":
                event_id = consumed.get("event_id")
                if event_id in consumed_event_ids:
                    errors.append(f"{run_path}.trigger_consumption.event_id: tapahtuma on kulutettu useammin kuin kerran")
                consumed_event_ids.add(event_id)
                source_event = event_index.get(event_id)
                if source_event is None:
                    errors.append(f"{run_path}.trigger_consumption.event_id: kanonista lähdetapahtumaa ei löydy")
                elif source_event.get("event_type") != consumed.get("event_type") or source_event.get("run_id") != consumed.get("source_run_id"):
                    errors.append(f"{run_path}.trigger_consumption: tapahtuman tyyppi tai lähdeajo ei vastaa kanonista lähdetapahtumaa")
            elif mode == "scheduled":
                slot = consumed.get("scheduled_at")
                key = (maintenance_id, slot)
                if key in consumed_schedule_slots:
                    errors.append(f"{run_path}.trigger_consumption.scheduled_at: sama ajastettu erääntyminen on kulutettu kahdesti")
                consumed_schedule_slots.add(key)

    return errors


def main() -> int:
    """Käsittele komentorivivalitsin ja palauta validoinnin tulos."""
    parser = argparse.ArgumentParser(description="Validoi Aiheseurannan vaiheen 3 määritykset.")
    parser.add_argument("--instance-root", type=Path, default=Path("../instance"))
    parser.add_argument(
        "--allow-candidate-errors", action="store_true",
        help="Käsittele aihe-, ylläpitotehtävä- ja manuaalipyynnön tiedostovirheet ohitettavina ehdokasvirheinä.",
    )
    args = parser.parse_args()
    errors = validate_instance_configs(args.instance_root)
    candidate_files = {
        path.relative_to(args.instance_root).as_posix()
        for folder in ("config/topics", "config/maintenance-tasks", "config/production-tasks", "data/maintenance-requests", "data/production-requests")
        for path in (args.instance_root / folder).glob("*.json")
    }
    candidate_errors = [
        error for error in errors
        if any(error.startswith(path) for path in candidate_files)
    ] if args.allow_candidate_errors else []
    blocking_errors = [error for error in errors if error not in candidate_errors]
    for error in candidate_errors:
        print(f"Varoitus: ehdokastiedosto ohitetaan jonotuksessa: {error}", file=sys.stderr)
    if blocking_errors:
        for error in blocking_errors:
            print(f"Virhe: {error}", file=sys.stderr)
        return 1
    print("Instanssin yleiset määritykset ovat kunnossa.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())