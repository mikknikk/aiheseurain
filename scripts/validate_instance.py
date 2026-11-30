"""Validoi Aiheseuraimen instanssin perustiedot.

Skripti tarkistaa config/instance.json-tiedoston yhteistä JSON Schema -skeemaa
vasten, varmistaa IANA-aikavyöhykkeen olemassaolon ja voi verrata
repositorio- sekä näkyvyystietoja GitHubin todellisiin tietoihin.

Skripti ei muuta GitHub-repositorion asetuksia eikä kirjoita tiedostoja.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from jsonschema import Draft202012Validator, FormatChecker


def load_json(path: Path) -> object:
    """Lue JSON-tiedosto ja anna ymmärrettävä virhe virheellisestä sisällöstä."""
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"{path}: virheellinen JSON rivillä {error.lineno}, "
            f"sarakkeessa {error.colno}: {error.msg}"
        ) from error


def validate_instance(data: object, schema: dict) -> list[str]:
    """Palauta kaikki skeema- ja aikavyöhyketarkistuksessa havaitut virheet."""
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [
        f"{'.'.join(str(part) for part in error.absolute_path) or '<juuri>'}: "
        f"{error.message}"
        for error in validator.iter_errors(data)
    ]

    # JSON Schema ei tunne IANA-aikavyöhyketietokantaa. Siksi tunnisteen
    # todellinen olemassaolo tarkistetaan erikseen Pythonin zoneinfo-moduulilla.
    if isinstance(data, dict):
        timezone = data.get("timezone")
        if isinstance(timezone, str) and timezone:
            try:
                ZoneInfo(timezone)
            except ZoneInfoNotFoundError:
                errors.append(
                    f"timezone: '{timezone}' ei ole käytettävissä oleva "
                    "IANA-aikavyöhyketunniste"
                )

    return errors


def fetch_repository_metadata(repository: str, token: str | None) -> dict:
    """Hae repositorion kanoninen nimi ja näkyvyys GitHubin REST API:sta."""
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repository}",
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as error:
        # Älä tulosta pyyntöotsakkeita tai tunnistetta sisältävää aineistoa.
        raise ValueError(
            f"GitHub-repositorion '{repository}' tietojen haku epäonnistui: {error}"
        ) from error


def main() -> int:
    """Käsittele komentorivivalitsimet ja suorita pyydetyt tarkistukset."""
    parser = argparse.ArgumentParser(
        description="Validoi Aiheseuraimen instanssin perustietotiedosto."
    )
    parser.add_argument(
        "--instance",
        type=Path,
        default=Path("config/instance.json"),
        help="Validoitava instanssin perustietotiedosto.",
    )
    parser.add_argument(
        "--schema",
        type=Path,
        default=Path("schemas/definitions/instance.schema.json"),
        help="Käytettävä JSON Schema -tiedosto.",
    )
    parser.add_argument(
        "--expected-repository",
        help="Odotettu owner/name, esimerkiksi GitHub Actionsin kutsujarepo.",
    )
    parser.add_argument(
        "--check-github",
        action="store_true",
        help="Vertaa repository- ja visibility-kenttiä GitHub API:n tietoihin.",
    )
    args = parser.parse_args()

    try:
        schema = load_json(args.schema)
        Draft202012Validator.check_schema(schema)
        data = load_json(args.instance)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Virhe: {error}", file=sys.stderr)
        return 1

    errors = validate_instance(data, schema)
    if errors:
        for error in errors:
            print(f"Virhe: {error}", file=sys.stderr)
        return 1

    if not isinstance(data, dict):
        print("Virhe: perustietojen juuren on oltava JSON-objekti.", file=sys.stderr)
        return 1

    if args.expected_repository and data["repository"] != args.expected_repository:
        print(
            "Virhe: config/instance.json repository ei vastaa "
            "käynnissä olevan GitHub-repositorion nimeä.",
            file=sys.stderr,
        )
        return 1

    if args.check_github:
        try:
            metadata = fetch_repository_metadata(
                data["repository"], os.environ.get("GITHUB_TOKEN")
            )
        except ValueError as error:
            print(f"Virhe: {error}", file=sys.stderr)
            return 1

        actual_name = metadata.get("full_name")
        actual_visibility = metadata.get("visibility")
        if data["repository"] != actual_name:
            print(
                "Virhe: repository-kenttä ei vastaa GitHub API:n kanonista nimeä.",
                file=sys.stderr,
            )
            return 1
        if data["visibility"] != actual_visibility:
            print(
                "Virhe: visibility-kenttä ei vastaa GitHub-repositorion "
                "todellista näkyvyyttä.",
                file=sys.stderr,
            )
            return 1

    print("Instanssin perustiedot ovat kelvolliset.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
