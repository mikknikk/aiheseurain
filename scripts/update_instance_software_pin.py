"""Päivitä instanssirepon kaikki yhteisen ohjelmiston SHA-kiinnitykset yhtenä muutoksena.

Skripti muuttaa config/software.json-tiedoston sekä käynnistys- ja
jonotustyönkulkujen SHA-viittaukset. Se ei tee Git-committeja eikä työnnä
muutoksia etärepositorioon; uudelleenkäytettävä GitHub Actions -työnkulku
validoi muutoksen ja tallentaa kaikki kolme tiedostoa yhdessä commitissa.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    # Moduuli toimii sekä testipaketista että suoraan komentoriviltä ajettuna.
    from scripts.validate_software_pin import validate_software_pin
except ModuleNotFoundError:
    from validate_software_pin import validate_software_pin

SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
SOFTWARE_REPOSITORY = "mikknikk/aiheseurain"


def _replace_one_revision(
    text: str, pattern: re.Pattern[str], old_revision: str, new_revision: str, label: str
) -> str:
    """Vaihda täsmälleen yksi odotettu SHA-viittaus; hylkää poikkeava rakenne."""
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"{label}: odotettiin täsmälleen yhtä SHA-viittausta, löytyi {len(matches)}.")
    match = matches[0]
    if match.group("revision") != old_revision:
        raise ValueError(f"{label}: viittauksen SHA ei vastaa config/software.json-tiedoston nykyistä arvoa.")
    return pattern.sub(
        lambda found: found.group("prefix") + new_revision + found.group("suffix"),
        text,
        count=1,
    )


def build_updated_contents(
    software_config_text: str,
    start_workflow_text: str,
    queue_workflow_text: str,
    new_revision: str,
) -> dict[str, str]:
    """Muodosta kaikki kolme päivitettyä tiedostoa kirjoittamatta niitä vielä levylle."""
    if not isinstance(new_revision, str) or not SHA_PATTERN.fullmatch(new_revision):
        raise ValueError("Uuden ohjelmistorevision on oltava 40-merkkinen lowercase commit-SHA.")

    try:
        config = json.loads(software_config_text)
    except json.JSONDecodeError as error:
        raise ValueError(f"config/software.json ei ole kelvollista JSON-muotoa: {error}") from error

    if not isinstance(config, dict):
        raise ValueError("config/software.json-tiedoston juuren on oltava JSON-objekti.")

    old_revision = config.get("software_revision")
    if not isinstance(old_revision, str) or not SHA_PATTERN.fullmatch(old_revision):
        raise ValueError("config/software.json-tiedoston nykyinen software_revision ei ole kelvollinen SHA.")

    start_uses = re.compile(
        rf"(?m)^(?P<prefix>\s*uses:\s*{re.escape(SOFTWARE_REPOSITORY)}/"
        rf"\.github/workflows/instance-start\.yml@)(?P<revision>[0-9a-f]{{40}})(?P<suffix>\s*)$"
    )
    queue_uses = re.compile(
        rf"(?m)^(?P<prefix>\s*uses:\s*{re.escape(SOFTWARE_REPOSITORY)}/"
        rf"\.github/workflows/queue-instance\.yml@)(?P<revision>[0-9a-f]{{40}})(?P<suffix>\s*)$"
    )
    revision_input = re.compile(
        r"(?m)^(?P<prefix>\s*software_revision:\s*)(?P<revision>[0-9a-f]{40})(?P<suffix>\s*)$"
    )

    updated_start = _replace_one_revision(
        start_workflow_text, start_uses, old_revision, new_revision, "start-instance.yml uses"
    )
    updated_start = _replace_one_revision(
        updated_start, revision_input, old_revision, new_revision, "start-instance.yml software_revision"
    )

    updated_queue = _replace_one_revision(
        queue_workflow_text, queue_uses, old_revision, new_revision, "queue-check.yml uses"
    )
    updated_queue = _replace_one_revision(
        updated_queue, revision_input, old_revision, new_revision, "queue-check.yml software_revision"
    )

    config["software_revision"] = new_revision
    updated_config = json.dumps(config, ensure_ascii=False, indent=2) + "\n"

    errors = validate_software_pin(config, updated_start, new_revision, updated_queue)
    if errors:
        raise ValueError("Päivitetty ohjelmistokiinnitys ei läpäise validointia: " + " ".join(errors))

    return {
        "config/software.json": updated_config,
        ".github/workflows/start-instance.yml": updated_start,
        ".github/workflows/queue-check.yml": updated_queue,
    }


def update_instance_pins(instance_root: Path, new_revision: str) -> list[str]:
    """Lue, validoi ja kirjoita kolme tiedostoa; palauta muuttuneiden polkujen nimet."""
    paths = {
        "config/software.json": instance_root / "config/software.json",
        ".github/workflows/start-instance.yml": instance_root / ".github/workflows/start-instance.yml",
        ".github/workflows/queue-check.yml": instance_root / ".github/workflows/queue-check.yml",
    }
    try:
        current = {name: path.read_text(encoding="utf-8") for name, path in paths.items()}
        updated = build_updated_contents(
            current["config/software.json"],
            current[".github/workflows/start-instance.yml"],
            current[".github/workflows/queue-check.yml"],
            new_revision,
        )
    except OSError as error:
        raise ValueError(f"Instanssirepon kiinnitystiedostoa ei voitu lukea: {error}") from error

    changed = [name for name in paths if current[name] != updated[name]]
    # Kaikki sisällöt muodostetaan ja validoidaan ennen ensimmäistä kirjoitusta.
    # Jos kirjoitus epäonnistuu, GitHub Actions ei tee commitia eikä työnnä osittaista muutosta.
    try:
        for name in changed:
            paths[name].write_text(updated[name], encoding="utf-8")
    except OSError as error:
        raise ValueError(f"Päivitettyjen tiedostojen kirjoitus epäonnistui: {error}") from error
    return changed


def main() -> int:
    """Suorita instanssin SHA-kiinnitysten päivitys komentoriviltä."""
    parser = argparse.ArgumentParser(
        description="Päivitä instanssirepon ohjelmistorevision kolme SHA-kiinnitystä."
    )
    parser.add_argument("--instance-root", type=Path, required=True, help="Instanssirepon työhakemisto.")
    parser.add_argument("--new-revision", required=True, help="Valittu 40-merkkinen ohjelmistorevision SHA.")
    args = parser.parse_args()

    try:
        changed = update_instance_pins(args.instance_root, args.new_revision)
    except (OSError, ValueError) as error:
        print(f"Virhe: {error}", file=sys.stderr)
        return 1

    if changed:
        print("Päivitetyt tiedostot: " + ", ".join(changed))
    else:
        print("Instanssi käyttää jo valittua ohjelmistorevisiota; muutoksia ei tarvittu.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
