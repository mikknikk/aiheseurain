"""Tarkista instanssin määritysten ja tehtäväaineistojen väliset suhteet.

JSON Schema tarkistaa yksittäisen tiedoston rakenteen. Tämä erillinen,
vain lukeva tarkistin tarkistaa viittausten olemassaolon, soveltuvuuden,
revisiot ja määritysten yhdistämisjärjestyksen. Se ei korjaa aineistoa.
"""
from __future__ import annotations
import argparse, copy, json, sys
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pathlib import Path
from typing import Any

def read(path: Path) -> Any:
    try: return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e: raise ValueError(f"virheellinen JSON rivillä {e.lineno}, sarakkeessa {e.colno}: {e.msg}") from e

def safe(root: Path, relative: Any) -> Path | None:
    if not isinstance(relative, str): return None
    candidate=(root/relative).resolve()
    try: candidate.relative_to(root.resolve())
    except ValueError: return None
    return candidate if candidate.is_file() else None

def files(root: Path, folder: str, errors: list[str], key: str) -> dict[str, tuple[Path,dict]]:
    found={}
    directory=root/folder
    if not directory.exists(): return found
    for p in sorted(directory.glob("*.json")):
        try: d=read(p)
        except (OSError,ValueError) as e: errors.append(f"{p} | <juuri> | json | {e}"); continue
        if not isinstance(d,dict) or not isinstance(d.get(key),str):
            errors.append(f"{p} | {key} | required | määrityksen tunniste puuttuu"); continue
        if d[key] in found: errors.append(f"{p} | {key} | duplicate | tunniste esiintyy useammin kuin kerran")
        else: found[d[key]]=(p,d)
        for alias in d.get("legacy_ids", []):
            if not isinstance(alias, str) or alias in found:
                errors.append(f"{p} | legacy_ids | duplicate | vanha tunniste on virheellinen tai jo käytössä")
            else:
                found[alias]=(p,d)
    return found

def leaves(value: Any, prefix="") -> list[str]:
    if isinstance(value,dict):
        return [p for k,v in value.items() for p in leaves(v,prefix+"/"+str(k).replace("~","~0").replace("/","~1"))] or ([prefix] if prefix else [])
    return [prefix]

def merge(a: dict,b: dict) -> dict:
    out=copy.deepcopy(a)
    for k,v in b.items(): out[k]=merge(out[k],v) if isinstance(v,dict) and isinstance(out.get(k),dict) else copy.deepcopy(v)
    return out

def stamp(value: Any):
    """Jäsennä aikaleima vain, jos siinä on yksiselitteinen UTC-offset."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo is not None else None
    except ValueError:
        return None


def local_stamp(value: Any, timezone_name: str):
    """Varmista, että aikaleiman offset vastaa instanssin IANA-aikavyöhykettä."""
    parsed = stamp(value)
    if parsed is None:
        return None
    try:
        local = parsed.astimezone(ZoneInfo(timezone_name))
    except (ZoneInfoNotFoundError, ValueError):
        return None
    return local if parsed.utcoffset() == local.utcoffset() else None


def expected_run_id(task: dict, issued_at: datetime, timezone_name: str) -> str:
    """Muodosta run_id hyväksytyssä muodossa ilman merkkijonon pilkkomista."""
    local = issued_at.astimezone(ZoneInfo(timezone_name))
    offset_minutes = int(local.utcoffset().total_seconds() // 60)
    sign = "p" if offset_minutes >= 0 else "m"
    absolute = abs(offset_minutes)
    offset = f"{sign}{absolute // 60:02d}{absolute % 60:02d}"
    prefix = local.strftime("%Y%m%d-%H%M%S") + f"-{offset}"
    if task.get("task_class") == "tracking":
        return f"{prefix}-{task.get('topic_id')}-{task.get('task_type')}"
    if task.get("task_class") == "production":
        return f"{prefix}-production-{task.get('production_task_id')}"
    return f"{prefix}-maintenance-{task.get('maintenance_task_id')}"


def has_task_request_shape(path: Path) -> bool:
    """Tunnista mahdollinen rinnakkainen aktiivinen tehtäväpyyntötiedosto."""
    try:
        value = read(path)
    except (OSError, ValueError):
        return False
    return isinstance(value, dict) and "task_class" in value and "run_id" in value


def validate_v2_task_request(task, task_path, instance_root, software_root, revisions,
                              timezone_name, zone, types, profiles, topics, production,
                              maint, errors):
    """Validoi v2-tehtäväpyynnön instanssiviittaukset ja ratkaistun asetussnapshotin."""
    from jsonschema import Draft202012Validator, FormatChecker
    def revision_for(repository):
        if revisions and revisions.get(repository):
            return revisions[repository]
        return task.get("software_revision" if repository == "software" else "instance_revision")

    for key, field in (("software", "software_revision"), ("instance", "instance_revision")):
        expected = revision_for(key)
        if expected and task.get(field) != expected:
            errors.append(f"{task_path} | {field} | revision_mismatch | tehtäväpyynnön revisio ei vastaa tarkistettavaa checkoutia")

    issued = local_stamp(task.get("issued_at"), timezone_name) if zone else None
    deadline = local_stamp(task.get("deadline_at"), timezone_name) if zone else None
    if issued is None:
        errors.append(f"{task_path} | issued_at | timezone_mismatch | muodostamisaika ei ole kelvollinen instanssin aikavyöhykkeessä")
    if deadline is None:
        errors.append(f"{task_path} | deadline_at | timezone_mismatch | määräaika ei ole kelvollinen instanssin aikavyöhykkeessä")
    if issued and deadline and deadline <= issued:
        errors.append(f"{task_path} | deadline_at | time_order | määräajan on oltava muodostamishetkeä myöhempi")
    if issued and task.get("run_id") != expected_run_id(task, issued, timezone_name):
        errors.append(f"{task_path} | run_id | identifier_mismatch | run_id ei vastaa aikaleimaa, offsetia ja tehtäväluokan tunnisteita")

    for field in ("inputs", "instructions"):
        references = task.get(field, [])
        if not isinstance(references, list):
            errors.append(f"{task_path} | {field} | type | viittausten on oltava taulukko")
            continue
        identifiers = [item.get("id") for item in references if isinstance(item, dict)]
        if len(identifiers) != len(set(identifiers)):
            errors.append(f"{task_path} | {field} | duplicate_reference | viittaustaulukossa on sama tunniste useammin kuin kerran")
        for index, reference in enumerate(references):
            if not isinstance(reference, dict):
                continue
            repository = reference.get("repository")
            root = software_root if repository == "software" else instance_root if repository == "instance" else None
            if root is None:
                errors.append(f"{task_path} | {field}[{index}].repository | repository | viittauksen repositorio ei ole software tai instance")
                continue
            if safe(root, reference.get("path")) is None:
                errors.append(f"{task_path} | {field}[{index}].path | missing_file | tiedostoa ei löydy ilmoitetusta repositoriosta ja revisiosta")
            if reference.get("revision") != revision_for(repository):
                errors.append(f"{task_path} | {field}[{index}].revision | revision_mismatch | tiedostoviittauksen revisio ei vastaa repositorion tehtävärevisiota")
            if field == "inputs" and reference.get("kind") == "source_registry" and (repository != "instance" or reference.get("path") != "data/sources/registry.json"):
                errors.append(f"{task_path} | inputs[{index}] | revision_mismatch | lähderekisterin on oltava tehtävän instanssirevisiossa")

    snapshot = task.get("resolved_config", {})
    if not isinstance(snapshot, dict) or snapshot.get("timezone") != timezone_name:
        errors.append(f"{task_path} | resolved_config.timezone | protected_setting | snapshotin aikavyöhykkeen on vastattava instanssin suojattua IANA-aikavyöhykettä")
        snapshot = snapshot if isinstance(snapshot, dict) else {}
    snapshot_settings = {
        key: value for key, value in snapshot.items()
        if key not in {"timezone", "execution_policy", "publication_targets"}
    }

    task_class = task.get("task_class")
    trigger = task.get("trigger", {})
    trigger_mode = trigger.get("mode") if isinstance(trigger, dict) else None
    observed = local_stamp(trigger.get("observed_at"), timezone_name) if zone and isinstance(trigger, dict) else None
    if observed is None:
        errors.append(f"{task_path} | trigger.observed_at | timezone_mismatch | triggerin havaintoaika ei vastaa instanssin aikavyöhykettä")
    elif issued and observed > issued:
        errors.append(f"{task_path} | trigger.observed_at | time_order | trigger on havaittu tehtävän muodostamisen jälkeen")
    if trigger_mode == "scheduled":
        scheduled = local_stamp(trigger.get("scheduled_at"), timezone_name) if zone else None
        if scheduled is None:
            errors.append(f"{task_path} | trigger.scheduled_at | timezone_mismatch | ajastushetki ei vastaa instanssin aikavyöhykettä")
        elif observed and scheduled > observed:
            errors.append(f"{task_path} | trigger.scheduled_at | time_order | ajastuksen erääntymishetki ei voi olla havaitsemishetkeä myöhempi")

    def validate_period(required: bool, forbidden: bool = False):
        period = task.get("period")
        if period is None:
            if required:
                errors.append(f"{task_path} | period | required | tehtävätyyppi edellyttää aikaväliä")
            return
        if forbidden:
            errors.append(f"{task_path} | period | not_applicable | tehtävätyyppi ei käytä aikaväliä")
            return
        if not isinstance(period, dict):
            errors.append(f"{task_path} | period | type | aikavälin on oltava objekti")
            return
        start = local_stamp(period.get("from"), timezone_name) if zone else None
        end = local_stamp(period.get("to"), timezone_name) if zone and period.get("to") is not None else None
        if start is None:
            errors.append(f"{task_path} | period.from | timezone_mismatch | alkuaika ei ole kelvollinen instanssin aikavyöhykkeessä")
        if period.get("to") is not None and end is None:
            errors.append(f"{task_path} | period.to | timezone_mismatch | loppuaika ei ole kelvollinen instanssin aikavyöhykkeessä")
        if start and end and end <= start:
            errors.append(f"{task_path} | period.to | time_order | aikavälin lopun on oltava alkuaikaa myöhempi")

    def validate_profiles(task_type_id, profile_refs, expected_ids=None):
        profile_ids = []
        if not isinstance(profile_refs, list):
            errors.append(f"{task_path} | profiles | type | profiiliviittausten on oltava taulukko")
            return [], []
        for index, reference in enumerate(profile_refs):
            if not isinstance(reference, dict):
                continue
            profile_id = reference.get("id")
            profile_ids.append(profile_id)
            entry = profiles.get(profile_id)
            if not entry:
                errors.append(f"{task_path} | profiles[{index}] | missing_reference | profiilia '{profile_id}' ei löydy")
                continue
            expected_path = entry[0].relative_to(instance_root).as_posix()
            if reference.get("repository") != "instance" or reference.get("path") != expected_path:
                errors.append(f"{task_path} | profiles[{index}] | repository_mismatch | profiiliviittaus ei osoita instanssin oikeaan tiedostoon")
            if reference.get("revision") != revision_for("instance"):
                errors.append(f"{task_path} | profiles[{index}].revision | revision_mismatch | profiilin revisio ei vastaa tehtävän instanssirevisiota")
            if entry[1].get("task_type") != task_type_id:
                errors.append(f"{task_path} | profiles[{index}] | incompatible_reference | profiili kuuluu eri tehtävätyyppiin")
        if len(profile_ids) != len(set(profile_ids)):
            errors.append(f"{task_path} | profiles | duplicate_reference | sama profiili esiintyy useammin kuin kerran")
        if expected_ids is not None and profile_ids != expected_ids:
            errors.append(f"{task_path} | profiles | merge_order | tehtävän profiilit tai niiden järjestys eivät vastaa määritystä")
        return profile_ids, [profiles[pid][1] for pid in profile_ids if pid in profiles]

    def validate_instruction_order(expected_paths):
        actual = [
            reference.get("path") for reference in task.get("instructions", [])
            if isinstance(reference, dict) and reference.get("repository") == "instance"
        ]
        cursor = 0
        for expected_path in expected_paths:
            if not expected_path:
                continue
            try:
                cursor = actual.index(expected_path, cursor) + 1
            except ValueError:
                errors.append(f"{task_path} | instructions | instruction_order | tehtävätyypin, profiilien, aiheen tai tehtävän omat ohjeet puuttuvat tai ovat väärässä järjestyksessä")
                break

    if task_class in {"tracking", "production"}:
        task_type_id = task.get("task_type")
        type_entry = types.get(task_type_id)
        if not type_entry:
            errors.append(f"{task_path} | task_type | missing_reference | tehtävätyyppiä '{task_type_id}' ei löydy")
            return
        task_type = type_entry[1]
        if task_type.get("schema_version") != "2.0.0":
            errors.append(f"{task_path} | task_type | incompatible_reference | v2-tehtäväpyyntö edellyttää tehtävätyypin versiota 2.0.0")

        profile_refs = task.get("profiles", [])
        profile_ids, profile_data = validate_profiles(task_type_id, profile_refs)
        allowed = set(task_type.get("overridable_paths", []))
        for index, profile in enumerate(profile_data):
            for setting_path in leaves(profile.get("settings", {})):
                if setting_path not in allowed:
                    errors.append(f"{task_path} | profiles[{index}].settings{setting_path} | protected_override | profiilin ylikirjoitus ei ole sallittu")

        topic = None
        topic_id = task.get("topic_id")
        if topic_id is not None:
            topic_entry = topics.get(topic_id)
            if not topic_entry:
                errors.append(f"{task_path} | topic_id | missing_reference | aihetta '{topic_id}' ei löydy instanssirevisiosta")
            else:
                topic = topic_entry[1]
                if topic.get("schema_version") != "2.0.0" or topic.get("task_type") != task_type_id:
                    errors.append(f"{task_path} | topic_id | incompatible_reference | aihe ei käytä samaa v2-tehtävätyyppiä")

        if task_class == "tracking":
            if topic is None:
                errors.append(f"{task_path} | topic_id | required | tracking-tehtävä edellyttää aiheviittausta")
            else:
                if topic.get("enabled") is not True:
                    errors.append(f"{task_path} | topic_id | disabled | tracking-tehtävän aihemääritys ei ole käytössä")
                if task.get("tracking_id") != topic.get("tracking_id") or task_type_id != topic.get("task_type"):
                    errors.append(f"{task_path} | tracking_id/task_type | incompatible_reference | tehtävä ei vastaa aihemääritystä")
            expected_profile_ids = topic.get("profiles", []) if topic else []
            if profile_ids != expected_profile_ids:
                errors.append(f"{task_path} | profiles | merge_order | tehtävän profiilit tai niiden järjestys eivät vastaa aihemääritystä")
            validate_period(required=True)
            if trigger_mode != "scheduled":
                errors.append(f"{task_path} | trigger.mode | trigger_mismatch | tracking-tehtävä edellyttää scheduled-triggeriä")
            if topic and task.get("history") is not None:
                errors.append(f"{task_path} | history | not_applicable | v2-tehtäväpyynnössä ei käytetä yleistä RSS-history-kenttää")
            if topic:
                for index, item in enumerate(task.get("inputs", [])):
                    if isinstance(item, dict) and item.get("kind") == "rss_adapter_state":
                        expected_path = f"feeds/{topic_id}/{task_type_id}.xml"
                        if item.get("repository") != "instance" or item.get("path") != expected_path:
                            errors.append(f"{task_path} | inputs[{index}] | history_reference | RSS-adapterin tilaviittaus ei vastaa aiheen syötepolkua")
        else:
            task_id = task.get("production_task_id")
            definition_entry = production.get(task_id)
            definition = definition_entry[1] if definition_entry else None
            if definition is None and trigger_mode != "manual":
                errors.append(f"{task_path} | production_task_id | missing_reference | ajastettu tai tapahtumaperusteinen production edellyttää pysyvää tehtävämääritystä")
            if definition is not None:
                if definition.get("enabled") is not True:
                    errors.append(f"{task_path} | production_task_id | disabled | production-tehtävän määritys ei ole käytössä")
                if definition.get("task_type") != task_type_id:
                    errors.append(f"{task_path} | task_type | incompatible_reference | production-määrityksen tehtävätyyppi ei vastaa pyyntöä")
                configured_topic = definition.get("topic_id")
                if configured_topic is not None and task.get("topic_id") != configured_topic:
                    errors.append(f"{task_path} | topic_id | incompatible_reference | production-määrityksen aihe ei vastaa pyyntöä")
                if profile_ids != definition.get("profiles", []):
                    errors.append(f"{task_path} | profiles | merge_order | profiililuettelo ei vastaa production-määritystä")
                execution = definition.get("execution", {})
                if execution.get("mode") != trigger_mode:
                    errors.append(f"{task_path} | trigger.mode | trigger_mismatch | trigger ei vastaa production-määrityksen suoritustapaa")
                if trigger_mode == "scheduled" and trigger.get("schedule") != execution.get("schedule"):
                    errors.append(f"{task_path} | trigger.schedule | trigger_mismatch | ajastus ei vastaa production-määritystä")
                if trigger_mode == "event" and trigger.get("event_type") != execution.get("event_type"):
                    errors.append(f"{task_path} | trigger.event_type | trigger_mismatch | tapahtumatyyppi ei vastaa production-määritystä")
                if trigger_mode == "manual":
                    request_id = trigger.get("request_id")
                    requester_id = trigger.get("requester_id")
                    request_path = instance_root / "data/production-requests" / f"{request_id}.json"
                    try:
                        manual_request = read(request_path)
                        request_time = local_stamp(manual_request.get("requested_at"), timezone_name) if zone else None
                        if (
                            manual_request.get("request_id") != request_id
                            or manual_request.get("production_task_id") != task_id
                            or manual_request.get("requester_id") != requester_id
                            or ("request_reason" in trigger and manual_request.get("reason") != trigger.get("request_reason"))
                            or request_time is None
                            or observed is None
                            or request_time > observed
                        ):
                            errors.append(f"{task_path} | trigger.request_id | request_mismatch | manuaalipyyntö ei vastaa tehtäväpyynnön tunnisteita tai havaintoaikaa")
                    except (OSError, ValueError, AttributeError):
                        if trigger.get("request_reason") is not None:
                            errors.append(f"{task_path} | trigger.request_id | missing_request | manuaalista production-pyyntöä ei löydy instanssirevisiosta")
                configured_inputs = [
                    (item.get("id"), item.get("kind"), item.get("repository"), item.get("path"))
                    for item in definition.get("inputs", []) if isinstance(item, dict)
                ]
                request_inputs = [
                    (item.get("id"), item.get("kind"), item.get("repository"), item.get("path"))
                    for item in task.get("inputs", []) if isinstance(item, dict)
                ]
                if configured_inputs and configured_inputs != request_inputs:
                    errors.append(f"{task_path} | inputs | incompatible_reference | syötteet eivät vastaa production-määritystä")
                execution_policy = definition.get("execution_policy")
                base_settings = definition.get("settings", {})
                instruction_paths = [task_type.get("instruction")]
                instruction_paths.extend(profile.get("instruction") for profile in profile_data)
                if topic:
                    instruction_paths.append(topic.get("instruction"))
                instruction_paths.append(definition.get("instruction"))
            else:
                execution_policy = task_type.get("execution_policy")
                base_settings = snapshot_settings
                instruction_paths = [task_type.get("instruction")]
                instruction_paths.extend(profile.get("instruction") for profile in profile_data)
                if topic:
                    instruction_paths.append(topic.get("instruction"))
                for setting_path in leaves(base_settings):
                    if setting_path not in allowed:
                        errors.append(f"{task_path} | resolved_config.{setting_path} | protected_override | kertapyynnön asetus ei ole tehtävätyypin sallittu ylikirjoitus")
            period_requirement = task_type.get("processing", {}).get("period_requirement")
            if period_requirement not in {"required", "optional", "not_used"}:
                errors.append(f"{task_path} | task_type.processing.period_requirement | missing_reference | tehtävätyypin period_requirement puuttuu tai on virheellinen")
            validate_period(required=period_requirement == "required", forbidden=period_requirement == "not_used")
            if trigger_mode not in {"manual", "scheduled", "event"}:
                errors.append(f"{task_path} | trigger.mode | enum | tuntematon production-trigger")
            if definition is not None and not isinstance(execution_policy, dict):
                errors.append(f"{task_path} | resolved_config.execution_policy | missing_reference | production-määrityksen suorituspolitiikka puuttuu")
            if definition is not None:
                expected_settings = copy.deepcopy(task_type.get("defaults", {}))
                for profile in profile_data:
                    expected_settings = merge(expected_settings, profile.get("settings", {}))
                expected_settings = merge(expected_settings, base_settings)
                for setting_path in leaves(base_settings):
                    if setting_path not in allowed:
                        errors.append(f"{task_path} | resolved_config.{setting_path} | protected_override | production-määrityksen asetus ei ole sallittu ylikirjoitus")
            else:
                expected_settings = copy.deepcopy(task_type.get("defaults", {}))
                for profile in profile_data:
                    expected_settings = merge(expected_settings, profile.get("settings", {}))
                for setting_path in leaves(snapshot_settings):
                    if setting_path not in allowed:
                        errors.append(f"{task_path} | resolved_config.{setting_path} | protected_override | kertapyynnön asetus ei ole tehtävätyypin sallittu ylikirjoitus")
                expected_settings = merge(expected_settings, snapshot_settings)
            expected_snapshot = merge(expected_settings, {"timezone": timezone_name, "execution_policy": execution_policy})
            if definition is not None:
                # Julkaisukohteet ovat tuotantomäärityksen lukittua operatiivista
                # asetusta, eivät tehtävätyypin vapaasti ylikirjoitettavaa asetusta.
                expected_snapshot["publication_targets"] = copy.deepcopy(
                    definition.get("publication_targets", [])
                )
            if snapshot != expected_snapshot:
                errors.append(f"{task_path} | resolved_config | merge_mismatch | production-snapshot ei vastaa tehtävätyypin, profiilien, tuotantotehtävän asetuksia ja julkaisukohteita")
            validate_instruction_order(instruction_paths)

        if task_class == "tracking" and topic is not None:
            expected_settings = copy.deepcopy(task_type.get("defaults", {}))
            for profile in profile_data:
                expected_settings = merge(expected_settings, profile.get("settings", {}))
            expected_settings = merge(expected_settings, topic.get("settings", {}))
            expected_snapshot = merge(expected_settings, {"timezone": timezone_name, "execution_policy": task_type.get("execution_policy")})
            expected_snapshot["publication_targets"] = copy.deepcopy(
                topic.get("publication_targets", [])
            )
            if snapshot != expected_snapshot:
                errors.append(f"{task_path} | resolved_config | merge_mismatch | tracking-snapshot ei vastaa tehtävätyypin, profiilien, aiheen asetuksia ja julkaisukohteita")
            validate_instruction_order([task_type.get("instruction")] + [p.get("instruction") for p in profile_data] + [topic.get("instruction")])
        config_ref = task_type.get("config_schema", {})
        schema_path = safe(software_root, config_ref.get("path"))
        if schema_path:
            try:
                schema = read(schema_path)
                Draft202012Validator.check_schema(schema)
                for error in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(snapshot_settings):
                    field = ".".join(str(part) for part in error.absolute_path) or "<juuri>"
                    errors.append(f"{task_path} | resolved_config.{field} | {error.validator} | tehtävän asetussnapshot ei kelpaa: {error.message}")
            except Exception as error:
                errors.append(f"{task_path} | resolved_config | schema | tehtävätyypin asetusskeeman tarkistus epäonnistui: {error}")

    elif task_class == "maintenance":
        entry = maint.get(task.get("maintenance_task_id"))
        if not entry:
            errors.append(f"{task_path} | maintenance_task_id | missing_reference | ylläpitotehtävää ei löydy")
        else:
            definition = entry[1]
            expected_trigger = definition.get("trigger", {})
            actual_trigger = trigger
            trigger_matches = actual_trigger.get("mode") == expected_trigger.get("mode")
            if expected_trigger.get("mode") in {"scheduled", "event"}:
                trigger_field = "schedule" if expected_trigger.get("mode") == "scheduled" else "event_type"
                trigger_matches = trigger_matches and actual_trigger.get(trigger_field) == expected_trigger.get(trigger_field)
            if definition.get("maintenance_type_id") != task.get("maintenance_type_id") or definition.get("scope") != task.get("scope") or not trigger_matches:
                errors.append(f"{task_path} | scope/trigger | incompatible_reference | tehtävä ei vastaa ylläpitomäärityksen käynnistystapaa ja kohdetta")
            if actual_trigger.get("mode") == "manual":
                request_id = actual_trigger.get("request_id")
                request_path = instance_root / "data/maintenance-requests" / f"{request_id}.json"
                try:
                    request = read(request_path)
                    if request.get("request_id") != request_id or request.get("maintenance_task_id") != task.get("maintenance_task_id") or request.get("requester_id") != actual_trigger.get("requester_id"):
                        errors.append(f"{task_path} | trigger.request_id | request_mismatch | manuaalipyyntö ei vastaa tehtäväpyynnön käynnistystietoja")
                except (OSError, ValueError, AttributeError):
                    errors.append(f"{task_path} | trigger.request_id | missing_request | manuaalipyyntötiedostoa ei löydy")
            if actual_trigger.get("mode") == "event":
                if not actual_trigger.get("event_id") or not stamp(actual_trigger.get("observed_at")):
                    errors.append(f"{task_path} | trigger.event_id | event_reference | tapahtumatriggerin tapahtumatunniste tai havaintoaika puuttuu")
            if actual_trigger.get("mode") == "scheduled":
                if not stamp(actual_trigger.get("scheduled_at")) or not stamp(actual_trigger.get("observed_at")):
                    errors.append(f"{task_path} | trigger.scheduled_at | schedule_reference | ajastetun triggerin toteutunut erääntymishetki tai havaintoaika puuttuu")
            expected_instruction = definition.get("instruction")
            actual_instance_paths = [
                reference.get("path") for reference in task.get("instructions", [])
                if isinstance(reference, dict) and reference.get("repository") == "instance"
            ]
            if expected_instruction not in actual_instance_paths:
                errors.append(f"{task_path} | instructions | instruction_reference | ylläpitotehtävän oma ohje puuttuu tehtäväpyynnön ohjeviittauksista")
            settings = definition.get("settings", {})
            if "timezone" in settings:
                errors.append(f"{task_path} | resolved_config.timezone | protected_setting | ylläpitomääritys yrittää ylikirjoittaa järjestelmän aikavyöhykkeen")
            expected_snapshot = merge(settings, {"timezone": timezone_name, "execution_policy": definition.get("execution_policy")})
            if snapshot != expected_snapshot:
                errors.append(f"{task_path} | resolved_config | merge_mismatch | ylläpitotehtävän asetussnapshot ei vastaa ylläpitomäärityksen asetuksia ja järjestelmän aikavyöhykettä")

def validate(instance_root: Path, software_root: Path, revisions=None, task_path=None, delivery_path=None, run_path=None) -> list[str]:
    errors=[]
    types=files(instance_root,"config/task-types",errors,"id")
    profiles=files(instance_root,"config/profiles",errors,"id")
    topics=files(instance_root,"config/topics",errors,"topic_id")
    production=files(instance_root,"config/production-tasks",errors,"production_task_id")
    maint=files(instance_root,"config/maintenance-tasks",errors,"maintenance_task_id")
    regpath=instance_root/"data/sources/registry.json"
    try:
        if not regpath.exists():
            errors.append(f"{regpath} | <juuri> | missing_file | instanssin lähderekisteri puuttuu")
        registry=read(regpath) if regpath.exists() else {"sources":[]}
    except (OSError,ValueError) as e:
        registry={"sources":[]}
        errors.append(f"{regpath} | <juuri> | json | {e}")
    sources={s.get("id"):s for s in registry.get("sources",[]) if isinstance(s,dict) and isinstance(s.get("id"),str)}
    channels={(sid,c.get("channel_id")) for sid,s in sources.items() for c in s.get("channels",[]) if isinstance(c,dict)}
    def instruction(p,d):
        v=d.get("instruction")
        if not isinstance(v,str) or safe(instance_root,v) is None: errors.append(f"{p} | instruction | missing_file | ohjetiedosto puuttuu instanssirevisiosta: {v}")
    def refs(p,field,items):
        for i,r in enumerate(items if isinstance(items,list) else []):
            if not isinstance(r,dict): continue
            sid=r.get("source_id"); cid=r.get("channel_id")
            if sid not in sources: errors.append(f"{p} | {field}[{i}].source_id | missing_reference | lähdettä '{sid}' ei löydy samasta lähderekisteristä")
            elif cid is not None and (sid,cid) not in channels: errors.append(f"{p} | {field}[{i}].channel_id | missing_reference | sisältökanavaa '{cid}' ei löydy lähteeltä '{sid}'")
    for tid,(p,d) in types.items():
        instruction(p,d); cr=d.get("config_schema",{})
        if cr.get("repository")!="software" or safe(software_root,cr.get("path")) is None:
            errors.append(f"{p} | config_schema.path | missing_file | tehtävätyypin asetusskeemaa ei löydy ohjelmistorevisiosta")
        refs(p,"default_sources",d.get("default_sources",[])); refs(p,"required_sources",d.get("required_sources",[]))
    for pid,(p,d) in profiles.items():
        instruction(p,d)
        if d.get("task_type") not in types: errors.append(f"{p} | task_type | missing_reference | tehtävätyyppiä '{d.get('task_type')}' ei löydy")
    for topic_id,(p,d) in topics.items():
        instruction(p,d); tid=d.get("task_type"); type_entry=types.get(tid)
        if not type_entry: errors.append(f"{p} | task_type | missing_reference | tehtävätyyppiä '{tid}' ei löydy"); continue
        task_type=type_entry[1]; profiles_in_order=d.get("profiles",[])
        for i,pid in enumerate(profiles_in_order):
            entry=profiles.get(pid)
            if not entry: errors.append(f"{p} | profiles[{i}] | missing_reference | profiilia '{pid}' ei löydy")
            elif entry[1].get("task_type")!=tid: errors.append(f"{p} | profiles[{i}] | incompatible_reference | profiili '{pid}' kuuluu eri tehtävätyyppiin")
        sr=d.get("source_registry",{})
        if sr.get("repository")!="instance" or sr.get("path")!="data/sources/registry.json":
            errors.append(f"{p} | source_registry | revision_mismatch | lähderekisterin on oltava saman instanssirevision rekisteri")
        refs(p,"source_selection.entries",d.get("source_selection",{}).get("entries",[]))
        allowed=set(task_type.get("overridable_paths",[])); merged=copy.deepcopy(task_type.get("defaults",{}))
        for pid in profiles_in_order:
            entry=profiles.get(pid)
            if not entry: continue
            settings=entry[1].get("settings",{})
            for path in leaves(settings):
                if path not in allowed: errors.append(f"{entry[0]} | settings{path} | protected_override | profiilin ylikirjoitus ei ole sallittu")
            merged=merge(merged,settings)
        settings=d.get("settings",{})
        for path in leaves(settings):
            if path not in allowed: errors.append(f"{p} | settings{path} | protected_override | aiheen ylikirjoitus ei ole sallittu")
        merged=merge(merged,settings)
        config_ref=task_type.get("config_schema",{}); schema_path=safe(software_root,config_ref.get("path"))
        if schema_path:
            try:
                from jsonschema import Draft202012Validator, FormatChecker
                sc=read(schema_path); Draft202012Validator.check_schema(sc)
                for e in Draft202012Validator(sc,format_checker=FormatChecker()).iter_errors(merged):
                    fld=".".join(str(x) for x in e.absolute_path) or "<juuri>"
                    errors.append(f"{p} | resolved_config.{fld} | {e.validator} | yhdistetty määritys ei vastaa asetusskeemaa: {e.message}")
            except Exception as e: errors.append(f"{p} | config_schema | schema | asetusskeeman tarkistus epäonnistui: {e}")

    for production_id,(p,d) in production.items():
        instruction(p,d)
        tid=d.get("task_type")
        type_entry=types.get(tid)
        if not type_entry:
            errors.append(f"{p} | task_type | missing_reference | tehtävätyyppiä '{tid}' ei löydy")
            continue
        task_type=type_entry[1]
        if task_type.get("schema_version")!="2.0.0":
            errors.append(f"{p} | task_type | incompatible_reference | production-tehtävä edellyttää tehtävätyypin versiota 2.0.0")
        profiles_in_order=d.get("profiles",[])
        for i,pid in enumerate(profiles_in_order if isinstance(profiles_in_order,list) else []):
            entry=profiles.get(pid)
            if not entry:
                errors.append(f"{p} | profiles[{i}] | missing_reference | profiilia '{pid}' ei löydy")
            elif entry[1].get("task_type")!=tid:
                errors.append(f"{p} | profiles[{i}] | incompatible_reference | profiili '{pid}' kuuluu eri tehtävätyyppiin")
        topic_id=d.get("topic_id")
        if topic_id is not None:
            topic_entry=topics.get(topic_id)
            if not topic_entry:
                errors.append(f"{p} | topic_id | missing_reference | aihetta '{topic_id}' ei löydy")
            elif topic_entry[1].get("task_type")!=tid:
                errors.append(f"{p} | topic_id | incompatible_reference | aihe viittaa eri tehtävätyyppiin")
        if "source_registry" in d:
            sr=d.get("source_registry",{})
            if sr.get("repository")!="instance" or sr.get("path")!="data/sources/registry.json":
                errors.append(f"{p} | source_registry | revision_mismatch | lähderekisterin on oltava saman instanssirevision rekisteri")
        if "source_selection" in d:
            refs(p,"source_selection.entries",d.get("source_selection",{}).get("entries",[]))
            selection=d.get("source_selection",{})
            if selection.get("mode")=="inherit" and selection.get("entries"):
                errors.append(f"{p} | source_selection | invalid_selection | inherit ei salli entries-merkintöjä")
            if "source_registry" not in d:
                errors.append(f"{p} | source_registry | required | lähdevalinta edellyttää lähderekisteriviittausta")
        input_ids=set()
        for i,item in enumerate(d.get("inputs",[]) if isinstance(d.get("inputs"),list) else []):
            if not isinstance(item,dict): continue
            item_id=item.get("id")
            if item_id in input_ids:
                errors.append(f"{p} | inputs[{i}].id | duplicate_reference | syöteviittauksen tunniste esiintyy kahdesti")
            input_ids.add(item_id)
            repository=item.get("repository")
            root=software_root if repository=="software" else instance_root if repository=="instance" else None
            if root is None:
                errors.append(f"{p} | inputs[{i}].repository | repository | syöteviittauksen repositorio ei ole software tai instance")
            elif safe(root,item.get("path")) is None:
                errors.append(f"{p} | inputs[{i}].path | missing_file | syötetiedostoa ei löydy ilmoitetusta repositoriosta")
        targets=d.get("publication_targets",[])
        seen_targets=set()
        if not isinstance(targets,list):
            errors.append(f"{p} | publication_targets | type | julkaisukohteiden on oltava taulukko")
        else:
            for i,target in enumerate(targets):
                if not isinstance(target,dict): continue
                target_id=target.get("id")
                if target_id in seen_targets:
                    errors.append(f"{p} | publication_targets[{i}].id | duplicate_reference | julkaisukohteen tunniste esiintyy kahdesti")
                seen_targets.add(target_id)
                if target.get("format") not in {"rss","html"}:
                    errors.append(f"{p} | publication_targets[{i}].format | enum | tuntematon julkaisumuoto")
        execution=d.get("execution",{})
        if not isinstance(execution,dict) or execution.get("mode") not in {"manual","scheduled","event"}:
            errors.append(f"{p} | execution.mode | enum | tuntematon käynnistystapa")
        elif execution.get("mode")=="manual" and set(execution)!={"mode"}:
            errors.append(f"{p} | execution | trigger_fields | manual ei salli schedule- tai event_type-kenttiä")
        elif execution.get("mode")=="scheduled" and (set(execution)!={"mode","schedule"} or not execution.get("schedule")):
            errors.append(f"{p} | execution.schedule | required | scheduled edellyttää schedule-kenttää")
        elif execution.get("mode")=="event" and (set(execution)!={"mode","event_type"} or not execution.get("event_type")):
            errors.append(f"{p} | execution.event_type | required | event edellyttää event_type-kenttää")
        allowed=set(task_type.get("overridable_paths",[]))
        merged=copy.deepcopy(task_type.get("defaults",{}))
        for pid in profiles_in_order if isinstance(profiles_in_order,list) else []:
            entry=profiles.get(pid)
            if not entry: continue
            settings=entry[1].get("settings",{})
            for path in leaves(settings):
                if path not in allowed:
                    errors.append(f"{entry[0]} | settings{path} | protected_override | production-profiilin ylikirjoitus ei ole sallittu")
            merged=merge(merged,settings)
        settings=d.get("settings",{})
        for path in leaves(settings):
            if path not in allowed:
                errors.append(f"{p} | settings{path} | protected_override | production-tehtävän ylikirjoitus ei ole sallittu")
        merged=merge(merged,settings)
        config_ref=task_type.get("config_schema",{})
        schema_path=safe(software_root,config_ref.get("path"))
        if schema_path:
            try:
                from jsonschema import Draft202012Validator, FormatChecker
                sc=read(schema_path); Draft202012Validator.check_schema(sc)
                for e in Draft202012Validator(sc,format_checker=FormatChecker()).iter_errors(merged):
                    fld=".".join(str(x) for x in e.absolute_path) or "<juuri>"
                    errors.append(f"{p} | settings.{fld} | {e.validator} | tuotantotehtävän asetukset eivät vastaa asetusskeemaa: {e.message}")
            except Exception as e:
                errors.append(f"{p} | config_schema | schema | tuotantotehtävän asetusskeeman tarkistus epäonnistui: {e}")

    for mid,(p,d) in maint.items():
        instruction(p,d); trig=d.get("trigger",{})
        if trig.get("mode")=="scheduled" and not trig.get("schedule"): errors.append(f"{p} | trigger.schedule | required | ajastetulta tehtävältä puuttuu schedule")
        if trig.get("mode")=="event" and not trig.get("event_type"): errors.append(f"{p} | trigger.event_type | required | tapahtumatehtävältä puuttuu event_type")
        settings=d.get("settings",{})
        if settings.get("activity_level")=="advisory" and settings.get("allowed_actions"): errors.append(f"{p} | settings.allowed_actions | protected_setting | advisory-tasolla muutostoimia ei sallita")
    if revisions is not None:
        for key in ("software","instance"):
            v=revisions.get(key)
            if not isinstance(v,str) or len(v)!=40 or any(c not in "0123456789abcdef" for c in v):
                errors.append(f"<revisions> | {key} | revision | muuttumaton 40-merkkinen commit-SHA puuttuu tai on virheellinen")
    # Ensimmäisessä versiossa aktiivinen tehtävä voi sijaita vain yhdessä kanonisessa tiedostossa.
    canonical_task = instance_root / "data" / "tehtava.json"
    if task_path is None and canonical_task.is_file():
        task_path = canonical_task
    if task_path is not None and task_path.resolve() != canonical_task.resolve():
        errors.append(f"{task_path} | <juuri> | non_canonical_task | aktiivisen tehtäväpyynnön ainoa sallittu polku on data/tehtava.json")
    data_root = instance_root / "data"
    if data_root.exists():
        candidates = list(data_root.glob("*.json"))
        for folder in ("tasks", "tehtavat", "active-tasks"):
            directory = data_root / folder
            if directory.exists():
                candidates.extend(directory.rglob("*.json"))
        for candidate in candidates:
            if candidate.resolve() != canonical_task.resolve() and has_task_request_shape(candidate):
                errors.append(f"{candidate} | <juuri> | multiple_task_sources | aktiivinen tehtäväpyyntö löytyi kanonisen data/tehtava.json-tiedoston ulkopuolelta")

    if task_path:
        try:
            task = read(task_path)
            if run_path is None and isinstance(task, dict) and task.get("schema_version") != "2.0.0":
                run_path = instance_root / "runs" / str(task.get("run_id")) / "run.json"
            instance_config = read(instance_root / "config/instance.json")
            timezone_name = instance_config.get("timezone")
            try:
                zone = ZoneInfo(timezone_name)
            except (TypeError, ValueError, ZoneInfoNotFoundError):
                zone = None
                errors.append(f"{instance_root / 'config/instance.json'} | timezone | timezone | instanssin IANA-aikavyöhykettä ei tunnisteta")
            if not isinstance(task, dict):
                raise ValueError("tehtäväpyynnön juuren on oltava JSON-objekti")

            if task.get("schema_version") == "2.0.0":
                validate_v2_task_request(task, task_path, instance_root, software_root, revisions,
                                         timezone_name, zone, types, profiles, topics, production,
                                         maint, errors)
            elif task.get("schema_version") == "1.0.0":
                # Ohjelmisto- ja instanssirevisio rajaavat omat repositoriosisältönsä.
                for key, field in (("software", "software_revision"), ("instance", "instance_revision")):
                    revision = revisions.get(key) if revisions else None
                    if revisions and revision and task.get(field) != revision:
                        errors.append(f"{task_path} | {field} | revision_mismatch | tehtäväpyynnön revisio ei vastaa tarkistettavaa checkoutia")
    
                issued = local_stamp(task.get("issued_at"), timezone_name) if zone else None
                deadline = local_stamp(task.get("deadline_at"), timezone_name) if zone else None
                if issued is None:
                    errors.append(f"{task_path} | issued_at | timezone_mismatch | muodostamisaika ei ole kelvollinen instanssin aikavyöhykkeessä")
                if deadline is None:
                    errors.append(f"{task_path} | deadline_at | timezone_mismatch | määräaika ei ole kelvollinen instanssin aikavyöhykkeessä")
                if task.get("task_class") == "tracking":
                    scheduled_due = local_stamp(task.get("scheduled_due_at"), timezone_name) if zone else None
                    if scheduled_due is None:
                        errors.append(f"{task_path} | scheduled_due_at | timezone_mismatch | suunniteltu erääntymishetki ei ole kelvollinen instanssin aikavyöhykkeessä")
                    elif issued and scheduled_due > issued:
                        errors.append(f"{task_path} | scheduled_due_at | time_order | suunniteltu erääntymishetki ei voi olla tehtävänantoa myöhempi")
                if issued and deadline and deadline <= issued:
                    errors.append(f"{task_path} | deadline_at | time_order | määräajan on oltava muodostamishetkeä myöhempi")
                if issued and zone:
                    expected_id = expected_run_id(task, issued, timezone_name)
                    if task.get("run_id") != expected_id:
                        errors.append(f"{task_path} | run_id | identifier_mismatch | run_id ei vastaa aikaleimaa, offsetia ja tehtäväluokan tunnisteita")
    
                # Tunnisteet ovat yksilöllisiä kunkin viittaustaulukon sisällä.
                for field in ("inputs", "instructions", "profiles"):
                    references = task.get(field, [])
                    identifiers = [item.get("id") for item in references if isinstance(item, dict)]
                    if len(identifiers) != len(set(identifiers)):
                        errors.append(f"{task_path} | {field} | duplicate_reference | viittaustaulukossa on sama tunniste useammin kuin kerran")
    
                # Kaikki tiedosto- ja ohjeviittaukset ovat sidottuja repositorion commit-SHA:han.
                for field in ("inputs", "instructions"):
                    for index, reference in enumerate(task.get(field, [])):
                        if not isinstance(reference, dict):
                            continue
                        repository = reference.get("repository")
                        root = software_root if repository == "software" else instance_root if repository == "instance" else None
                        if root is None:
                            errors.append(f"{task_path} | {field}[{index}].repository | repository | viittauksen repositorio ei ole software tai instance")
                            continue
                        if safe(root, reference.get("path")) is None:
                            errors.append(f"{task_path} | {field}[{index}].path | missing_file | tiedostoa ei löydy ilmoitetusta repositoriosta ja revisiosta")
                        expected_revision = revisions.get(repository) if revisions else task.get("software_revision" if repository == "software" else "instance_revision")
                        if reference.get("revision") != expected_revision:
                            errors.append(f"{task_path} | {field}[{index}].revision | revision_mismatch | tiedostoviittauksen revisio ei vastaa repositorion tehtävärevisiota")
                        if field == "inputs" and reference.get("kind") == "source_registry" and (repository != "instance" or reference.get("path") != "data/sources/registry.json"):
                            errors.append(f"{task_path} | inputs[{index}] | revision_mismatch | lähderekisterin on oltava tehtävän instanssirevisiossa")
    
                snapshot = task.get("resolved_config", {})
                if not isinstance(snapshot, dict) or snapshot.get("timezone") != timezone_name:
                    errors.append(f"{task_path} | resolved_config.timezone | protected_setting | snapshotin aikavyöhykkeen on vastattava instanssin suojattua IANA-aikavyöhykettä")
    
                if task.get("task_class") == "tracking":
                    entry = topics.get(task.get("topic_id"))
                    if not entry:
                        errors.append(f"{task_path} | topic_id | missing_reference | aihetta ei löydy instanssirevisiosta")
                    else:
                        topic = entry[1]
                        if task.get("tracking_id") != topic.get("tracking_id") or task.get("task_type") != topic.get("task_type"):
                            errors.append(f"{task_path} | tracking_id/task_type | incompatible_reference | tehtävä ei vastaa aihemääritystä")
                        task_profiles = task.get("profiles", [])
                        if [x.get("id") for x in task_profiles] != topic.get("profiles", []):
                            errors.append(f"{task_path} | profiles | merge_order | tehtävän profiilit tai niiden järjestys eivät vastaa aihemääritystä")
                        for index, profile_ref in enumerate(task_profiles):
                            profile_entry = profiles.get(profile_ref.get("id"))
                            if not profile_entry:
                                continue
                            expected_path = profile_entry[0].relative_to(instance_root).as_posix()
                            if profile_ref.get("repository") != "instance" or profile_ref.get("path") != expected_path:
                                errors.append(f"{task_path} | profiles[{index}] | repository_mismatch | profiiliviittaus ei osoita instanssin oikeaan tiedostoon")
                            if profile_ref.get("revision") != (revisions.get("instance") if revisions else task.get("instance_revision")):
                                errors.append(f"{task_path} | profiles[{index}].revision | revision_mismatch | profiilin revisio ei vastaa tehtävän instanssirevisiota")
    
                        task_type = types.get(task.get("task_type"))
                        if task_type:
                            # Tehtävän ohjeiden järjestyksen on vastattava määritysmallia.
                            expected_instruction_paths = [task_type[1].get("instruction")]
                            for profile_ref in task_profiles:
                                profile_entry = profiles.get(profile_ref.get("id"))
                                if profile_entry:
                                    expected_instruction_paths.append(profile_entry[1].get("instruction"))
                            expected_instruction_paths.append(topic.get("instruction"))
                            actual_instance_paths = [
                                reference.get("path") for reference in task.get("instructions", [])
                                if isinstance(reference, dict) and reference.get("repository") == "instance"
                            ]
                            cursor = 0
                            for expected_path in expected_instruction_paths:
                                try:
                                    cursor = actual_instance_paths.index(expected_path, cursor) + 1
                                except ValueError:
                                    errors.append(f"{task_path} | instructions | instruction_order | tehtävätyypin, profiilien ja aiheen ohjeet puuttuvat tai ovat väärässä järjestyksessä")
                                    break
    
                            merged = copy.deepcopy(task_type[1].get("defaults", {}))
                            for profile_ref in task_profiles:
                                profile_entry = profiles.get(profile_ref.get("id"))
                                if profile_entry:
                                    merged = merge(merged, profile_entry[1].get("settings", {}))
                            merged = merge(merged, topic.get("settings", {}))
                            if "timezone" in merged:
                                errors.append(f"{task_path} | resolved_config.timezone | protected_setting | lähdemääritys yrittää ylikirjoittaa järjestelmän aikavyöhykkeen")
                            expected_snapshot = merge(merged, {"timezone": timezone_name, "execution_policy": task_type[1].get("execution_policy")})
                            if snapshot != expected_snapshot:
                                errors.append(f"{task_path} | resolved_config | merge_mismatch | snapshot ei vastaa tehtävätyypin oletusten, järjestyksessä yhdistettyjen profiilien, aiheen asetusten ja järjestelmän aikavyöhykkeen yhdistämistulosta")
                            config_ref = task_type[1].get("config_schema", {})
                            schema_path = safe(software_root, config_ref.get("path"))
                            if schema_path:
                                try:
                                    from jsonschema import Draft202012Validator, FormatChecker
                                    schema = read(schema_path)
                                    Draft202012Validator.check_schema(schema)
                                    # timezone validoidaan erikseen IANA-tietokannasta; tehtävätyypin skeema rajaa muut asetukset.
                                    task_settings = {key: value for key, value in snapshot.items() if key not in {"timezone", "execution_policy"}}
                                    for error in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(task_settings):
                                        field = ".".join(str(part) for part in error.absolute_path) or "<juuri>"
                                        errors.append(f"{task_path} | resolved_config.{field} | {error.validator} | tehtävän asetussnapshot ei kelpaa: {error.message}")
                                except Exception as error:
                                    errors.append(f"{task_path} | resolved_config | schema | tehtävätyypin asetusskeeman tarkistus epäonnistui: {error}")
    
                        period = task.get("period", {})
                        start = local_stamp(period.get("from"), timezone_name) if zone else None
                        end = local_stamp(period.get("to"), timezone_name) if zone and period.get("to") is not None else None
                        if start is None:
                            errors.append(f"{task_path} | period.from | timezone_mismatch | alkuaika ei ole kelvollinen instanssin aikavyöhykkeessä")
                        if period.get("to") is not None and end is None:
                            errors.append(f"{task_path} | period.to | timezone_mismatch | loppuaika ei ole kelvollinen instanssin aikavyöhykkeessä")
                        if start and end and end <= start:
                            errors.append(f"{task_path} | period.to | time_order | seurantajakson lopun on oltava alkuaikaa myöhempi")
    
                        history = task.get("history", {})
                        expected_history_path = f"feeds/{task.get('topic_id')}/{task.get('task_type')}.xml"
                        if history.get("repository") != "instance" or history.get("path") != expected_history_path:
                            errors.append(f"{task_path} | history | history_reference | RSS-historian on viitattava instanssirepositorion aiheen ja tehtävätyypin mukaiseen syötepolkuun")
                        history_revision = history.get("revision")
                        if not isinstance(history_revision, str) or len(history_revision) != 40 or any(char not in "0123456789abcdef" for char in history_revision):
                            errors.append(f"{task_path} | history.revision | revision | RSS-historian lähtörevision on oltava muuttumaton 40-merkkinen commit-SHA")
    
                elif task.get("task_class") == "maintenance":
                    entry = maint.get(task.get("maintenance_task_id"))
                    if not entry:
                        errors.append(f"{task_path} | maintenance_task_id | missing_reference | ylläpitotehtävää ei löydy")
                    else:
                        definition = entry[1]
                        expected_trigger = definition.get("trigger", {})
                        actual_trigger = task.get("trigger", {})
                        trigger_matches = actual_trigger.get("mode") == expected_trigger.get("mode")
                        if expected_trigger.get("mode") in {"scheduled", "event"}:
                            trigger_field = "schedule" if expected_trigger.get("mode") == "scheduled" else "event_type"
                            trigger_matches = trigger_matches and actual_trigger.get(trigger_field) == expected_trigger.get(trigger_field)
                        if definition.get("maintenance_type_id") != task.get("maintenance_type_id") or definition.get("scope") != task.get("scope") or not trigger_matches:
                            errors.append(f"{task_path} | scope/trigger | incompatible_reference | tehtävä ei vastaa ylläpitomäärityksen käynnistystapaa ja kohdetta")
                        if actual_trigger.get("mode") == "manual":
                            request_id = actual_trigger.get("request_id")
                            request_path = instance_root / "data/maintenance-requests" / f"{request_id}.json"
                            try:
                                request = read(request_path)
                                if request.get("request_id") != request_id or request.get("maintenance_task_id") != task.get("maintenance_task_id") or request.get("requester_id") != actual_trigger.get("requester_id"):
                                    errors.append(f"{task_path} | trigger.request_id | request_mismatch | manuaalipyyntö ei vastaa tehtäväpyynnön käynnistystietoja")
                            except (OSError, ValueError, AttributeError):
                                errors.append(f"{task_path} | trigger.request_id | missing_request | manuaalipyyntötiedostoa ei löydy")
                        if actual_trigger.get("mode") == "event":
                            if not actual_trigger.get("event_id") or not stamp(actual_trigger.get("observed_at")):
                                errors.append(f"{task_path} | trigger.event_id | event_reference | tapahtumatriggerin tapahtumatunniste tai havaintoaika puuttuu")
                        if actual_trigger.get("mode") == "scheduled":
                            if not stamp(actual_trigger.get("scheduled_at")) or not stamp(actual_trigger.get("observed_at")):
                                errors.append(f"{task_path} | trigger.scheduled_at | schedule_reference | ajastetun triggerin toteutunut erääntymishetki tai havaintoaika puuttuu")
                        expected_instruction = definition.get("instruction")
                        actual_instance_paths = [
                            reference.get("path") for reference in task.get("instructions", [])
                            if isinstance(reference, dict) and reference.get("repository") == "instance"
                        ]
                        if expected_instruction not in actual_instance_paths:
                            errors.append(f"{task_path} | instructions | instruction_reference | ylläpitotehtävän oma ohje puuttuu tehtäväpyynnön ohjeviittauksista")
                        settings = definition.get("settings", {})
                        if "timezone" in settings:
                            errors.append(f"{task_path} | resolved_config.timezone | protected_setting | ylläpitomääritys yrittää ylikirjoittaa järjestelmän aikavyöhykkeen")
                        expected_snapshot = merge(settings, {"timezone": timezone_name, "execution_policy": definition.get("execution_policy")})
                        if snapshot != expected_snapshot:
                            errors.append(f"{task_path} | resolved_config | merge_mismatch | ylläpitotehtävän asetussnapshot ei vastaa ylläpitomäärityksen asetuksia ja järjestelmän aikavyöhykettä")
    
            else:
                errors.append(f"{task_path} | schema_version | unsupported_version | tuettu tehtäväpyynnön versio on 1.0.0 tai 2.0.0")

        except Exception as error:
            errors.append(f"{task_path} | <juuri> | task | tehtäväpyynnön tarkistus epäonnistui: {error}")

    if delivery_path and task_path:
        try:
            task,delivery=read(task_path),read(delivery_path)
            fields=["task_class","run_id","software_revision","instance_revision"]
            fields += ["tracking_id","topic_id","task_type","period"] if task.get("task_class")=="tracking" else ["maintenance_task_id","maintenance_type_id","scope","trigger"]
            for field in fields:
                if task.get(field)!=delivery.get(field):
                    errors.append(f"{delivery_path} | {field} | task_mismatch | toimitus ei vastaa alkuperäistä tehtäväpyyntöä")
        except Exception as e:
            errors.append(f"{delivery_path} | <juuri> | delivery | toimituksen tarkistus epäonnistui: {e}")
    if run_path and task_path:
        try:
            task,run=read(task_path),read(run_path)
            for field in ("task_class","run_id","software_revision","instance_revision","issued_at","deadline_at"):
                if task.get(field)!=run.get(field):
                    errors.append(f"{run_path} | {field} | task_mismatch | ajotietue ei vastaa tehtäväpyyntöä")
            expected_task=({key:task.get(key) for key in ("tracking_id","topic_id","task_type")} if task.get("task_class")=="tracking"
                           else {key:task.get(key) for key in ("maintenance_task_id","maintenance_type_id","scope")})
            if run.get("task")!=expected_task:
                errors.append(f"{run_path} | task | task_mismatch | kanonisen ajotietueen tehtäväobjekti ei vastaa tehtäväpyyntöä")
            if task.get("task_class") == "tracking":
                if run.get("scheduled_due_at") != task.get("scheduled_due_at"):
                    errors.append(f"{run_path} | scheduled_due_at | task_mismatch | ajon erääntymishetki ei vastaa tehtäväpyyntöä")
            else:
                trigger = task.get("trigger", {})
                expected_consumption = {"mode": trigger.get("mode"), "observed_at": trigger.get("observed_at")}
                if trigger.get("mode") == "manual":
                    expected_consumption["request_id"] = trigger.get("request_id")
                elif trigger.get("mode") == "event":
                    for field in ("event_id", "event_type", "source_run_id"):
                        expected_consumption[field] = trigger.get(field)
                elif trigger.get("mode") == "scheduled":
                    expected_consumption["schedule"] = trigger.get("schedule")
                    expected_consumption["scheduled_at"] = trigger.get("scheduled_at")
                if run.get("trigger_consumption") != expected_consumption:
                    errors.append(f"{run_path} | trigger_consumption | task_mismatch | ajon kulutustietue ei vastaa tehtäväpyynnön triggeriä")
        except Exception as e:
            errors.append(f"{run_path} | <juuri> | run | ajotietueen tarkistus epäonnistui: {e}")
    return errors

def main():
    parser=argparse.ArgumentParser(description="Tarkista määritysten ja aineistojen väliset viittaukset.")
    parser.add_argument("--instance-root",type=Path,required=True)
    parser.add_argument("--software-root",type=Path,default=Path("."))
    parser.add_argument("--revisions",type=Path)
    parser.add_argument("--task",type=Path)
    parser.add_argument("--delivery",type=Path)
    parser.add_argument("--run",type=Path)
    parser.add_argument("--allow-candidate-errors",action="store_true")
    args=parser.parse_args(); revisions=None
    if args.revisions:
        try: revisions=read(args.revisions)
        except Exception as e: print(f"Virhe: revisiotiedoston lukeminen epäonnistui: {e}",file=sys.stderr); return 1
    errors=validate(args.instance_root,args.software_root,revisions,args.task,args.delivery,args.run)
    candidate_prefixes = (
        "config/topics/", "config/maintenance-tasks/", "config/production-tasks/",
        "data/maintenance-requests/", "data/production-requests/"
    )
    def is_candidate_error(error):
        source_path = error.split(" | ", 1)[0].replace("\\\\", "/")
        return any(
            source_path.startswith(prefix) or f"/{prefix}" in f"/{source_path}"
            for prefix in candidate_prefixes
        )
    candidate_errors = [
        error for error in errors if is_candidate_error(error)
    ] if args.allow_candidate_errors else []
    blocking_errors = [error for error in errors if error not in candidate_errors]
    for error in candidate_errors:
        print(f"Varoitus: ehdokastiedosto ohitetaan jonotuksessa: {error}",file=sys.stderr)
    if blocking_errors:
        for e in blocking_errors: print(f"Virhe: {e}",file=sys.stderr)
        print(f"Toiminnallinen validointi epäonnistui: {len(blocking_errors)} estävää virhettä.",file=sys.stderr); return 1
    print("Instanssin yleinen toiminnallinen validointi onnistui."); return 0

if __name__=="__main__": raise SystemExit(main())
