"""Validoi Aiheseuraimen JSON-aineistot yhteisiä Draft 2020-12 -skeemoja vasten.

Skripti ei muuta aineistoja. Se kerää riippumattomat virheet samaan raporttiin
ja näyttää jokaisesta tiedoston, kenttäpolun, virhetyypin sekä suomenkielisen
selityksen. Skeemat ja niiden paikalliset viittaukset luetaan samasta
ohjelmistorevision tiedostopuusta; verkkohakuja ei tehdä.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import RefResolutionError
from jsonschema.validators import RefResolver

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_ROOT = ROOT / "schemas"
EVENT_SCHEMA = SCHEMA_ROOT / "receiver" / "event-v2.schema.json"
QUEUE_CHECK_SCHEMA = SCHEMA_ROOT / "receiver" / "queue-check.schema.json"


def read_json(path: Path) -> Any:
    """Lue JSON ja anna virheellisestä rivistä ja sarakkeesta selkeä ilmoitus."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(
            f"virheellinen JSON rivillä {error.lineno}, sarakkeessa "
            f"{error.colno}: {error.msg}"
        ) from error


def load_schema_catalog() -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Lataa kaikki skeemat ja tarkistaa niiden oman rakenteen."""
    catalog: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for path in sorted(SCHEMA_ROOT.rglob("*.schema.json")):
        if path == SCHEMA_ROOT / "definitions" / "instance.schema.json":
            # Vaiheen 2 instanssin perustietoskeema säilyy omassa tarkistuksessaan.
            continue
        try:
            schema = read_json(path)
            Draft202012Validator.check_schema(schema)
            schema_id = schema.get("$id")
            if not isinstance(schema_id, str) or not schema_id:
                errors.append(f"{path}: skeemasta puuttuu pysyvä $id-tunniste")
                continue
            if schema_id in catalog:
                errors.append(f"{path}: $id-tunniste on jo käytössä: {schema_id}")
                continue
            catalog[schema_id] = schema
        except (OSError, ValueError, Exception) as error:
            errors.append(f"{path}: skeeman lataus tai rakennetarkistus epäonnistui: {error}")
    return catalog, errors


def make_resolver(schema: dict[str, Any], catalog: dict[str, dict[str, Any]]) -> RefResolver:
    """Yhdistä paikalliset skeematunnisteet resolveriin ilman verkkoyhteyttä."""
    return RefResolver.from_schema(schema, store=catalog)


def check_references(catalog: dict[str, dict[str, Any]]) -> list[str]:
    """Varmista, että jokainen paikallinen $ref löytyy samasta skeemakatalogista."""
    errors: list[str] = []

    def walk(value: Any, path: str, resolver: RefResolver) -> None:
        if isinstance(value, dict):
            reference = value.get("$ref")
            if isinstance(reference, str):
                try:
                    resolver.resolve(reference)
                except (RefResolutionError, Exception) as error:
                    errors.append(f"{path}: rikkinäinen $ref '{reference}': {error}")
            for key, child in value.items():
                walk(child, f"{path}/{key}", resolver)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{path}/{index}", resolver)

    for schema_id, schema in catalog.items():
        walk(schema, schema_id, make_resolver(schema, catalog))
    return errors


def describe_error(error: Any) -> tuple[str, str]:
    """Muuta jsonschema-virhetyyppi ja tekninen viesti ylläpitäjälle sopivaksi."""
    kind = error.validator or "schema"
    translations = {
        "required": "pakollinen kenttä puuttuu",
        "additionalProperties": "aineistossa on tuntematon tai kielletty kenttä",
        "type": "kentän tietotyyppi on väärä",
        "enum": "arvo ei kuulu sallittuihin arvoihin",
        "const": "arvo ei vastaa tietosopimuksen kiinteää arvoa",
        "format": "arvon muoto ei ole kelvollinen",
        "pattern": "arvo ei vastaa vaadittua muotoa",
        "minimum": "arvo alittaa sallitun vähimmäisrajan",
        "maximum": "arvo ylittää sallitun enimmäisrajan",
        "minItems": "taulukossa on liian vähän alkioita",
        "uniqueItems": "taulukossa on päällekkäisiä alkioita",
        "oneOf": "aineisto ei vastaa täsmälleen yhtä sallittua vaihtoehtoa",
        "anyOf": "aineisto ei vastaa yhtäkään sallittua vaihtoehtoa",
    }
    return kind, f"{translations.get(kind, 'tietosopimuksen vastainen arvo')}: {error.message}"


def validate_data(data: Any, schema_path: Path, catalog: dict[str, dict[str, Any]], source: str) -> list[str]:
    """Validoi yksi JSON-aineisto ja palauta kaikki löydetyt virheet."""
    try:
        schema = read_json(schema_path)
    except (OSError, ValueError) as error:
        return [f"{source} | <juuri> | schema | skeeman lukeminen epäonnistui: {error}"]
    resolver = make_resolver(schema, catalog)
    validator = Draft202012Validator(schema, resolver=resolver, format_checker=FormatChecker())
    errors = []
    for error in sorted(validator.iter_errors(data), key=lambda item: (list(item.absolute_path), item.validator or "")):
        field = ".".join(str(part) for part in error.absolute_path) or "<juuri>"
        kind, message = describe_error(error)
        errors.append(f"{source} | {field} | {kind} | {message}")
    return errors


def validate_json_file(path: Path, schema_path: Path, catalog: dict[str, dict[str, Any]]) -> list[str]:
    """Lue ja validoi yksi JSON-tiedosto."""
    try:
        data = read_json(path)
    except (OSError, ValueError) as error:
        return [f"{path} | <juuri> | json | {error}"]
    return validate_data(data, schema_path, catalog, str(path))


def validate_jsonl(path: Path, catalog: dict[str, dict[str, Any]], schema_path: Path | None = None) -> list[str]:
    """Validoi tapahtumahistorian jokainen JSON-rivi valitulla sopimuksella."""
    errors: list[str] = []
    event_schema_path = schema_path or EVENT_SCHEMA
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        return [f"{path} | <juuri> | io | tiedoston lukeminen epäonnistui: {error}"]
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            errors.append(f"{path}:{number} | <juuri> | jsonl | tyhjä rivi ei ole tapahtuma")
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as error:
            errors.append(f"{path}:{number} | <juuri> | json | virheellinen JSON: {error.msg}")
            continue
        errors.extend(validate_data(data, event_schema_path, catalog, f"{path}:{number}"))
    return errors


def validate_queue_checks_jsonl(path: Path, catalog: dict[str, dict[str, Any]]) -> list[str]:
    """Validoi erillisen jonotarkistushistorian ja estää check_id-tunnisteiden duplikaatit."""
    errors: list[str] = []
    seen: set[str] = set()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        return [f"{path} | <juuri> | io | tiedoston lukeminen epäonnistui: {error}"]
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            errors.append(f"{path}:{number} | <juuri> | jsonl | tyhjä rivi ei ole tarkistustietue")
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as error:
            errors.append(f"{path}:{number} | <juuri> | json | virheellinen JSON: {error.msg}")
            continue
        errors.extend(validate_data(data, QUEUE_CHECK_SCHEMA, catalog, f"{path}:{number}"))
        if isinstance(data, dict):
            check_id = data.get("check_id")
            if isinstance(check_id, str):
                if check_id in seen:
                    errors.append(f"{path}:{number}.check_id | duplicate | tarkistustunniste esiintyy useammin kuin kerran")
                seen.add(check_id)
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validoi Aiheseuraimen JSON-aineistot ja skeemojen viittaukset."
    )
    parser.add_argument("--check-schemas", action="store_true", help="Tarkista kaikki skeemat ja niiden $ref-viittaukset.")
    parser.add_argument("--schema", type=Path, help="Validoitavan JSON-tiedoston pääskeema.")
    parser.add_argument("--events-jsonl", type=Path, help="Validoi tapahtumatiedosto rivi kerrallaan.")
    parser.add_argument("--events-schema", type=Path, help="Tapahtumien pääskeema; oletuksena V2-tapahtumaskeema.")
    parser.add_argument("--queue-checks-jsonl", type=Path, help="Validoi tehtäväjonon tarkistushistorian rivi kerrallaan.")
    parser.add_argument("files", nargs="*", type=Path, help="Validoitavat JSON-tiedostot --schema-valitsimen kanssa.")
    args = parser.parse_args()

    catalog, errors = load_schema_catalog()
    if args.check_schemas:
        errors.extend(check_references(catalog))
    if args.events_jsonl:
        errors.extend(validate_jsonl(args.events_jsonl, catalog, args.events_schema))
    if args.queue_checks_jsonl:
        errors.extend(validate_queue_checks_jsonl(args.queue_checks_jsonl, catalog))
    if args.files and not args.schema:
        parser.error("--schema on annettava, kun validoidaan JSON-tiedostoja.")
    if args.schema:
        for path in args.files:
            errors.extend(validate_json_file(path, args.schema, catalog))
    if not (args.check_schemas or args.events_jsonl or args.queue_checks_jsonl or args.files):
        parser.error("Anna --check-schemas, --events-jsonl tai validoitava tiedosto.")
    if errors:
        for error in errors:
            print(f"Virhe: {error}", file=sys.stderr)
        print(f"Validointi epäonnistui: {len(errors)} virhettä.", file=sys.stderr)
        return 1
    print("JSON Schema -tarkistukset onnistuivat.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
