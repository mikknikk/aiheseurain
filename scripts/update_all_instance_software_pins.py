"""Päivitä instanssin kaikki ohjelmistorevision viittaukset yhdellä muutoksella.

config/software.json on kanoninen lähde. GitHub Actions vaatii reusable
workflow -uses-viittauksille staattisen commit-SHA:n, joten viiden kutsuvan
työnkulun staattiset viittaukset synkronoidaan tästä arvosta yhdellä työkalulla.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from scripts.update_instance_software_pin import build_updated_contents

SHA = re.compile(r"^[0-9a-f]{40}$")
REPOSITORY = "mikknikk/aiheseurain"
EXTRA_WORKFLOWS = {
    ".github/workflows/publish-pages.yml": ".github/workflows/publish-pages-instance.yml",
    ".github/workflows/security-audit.yml": ".github/workflows/security-audit-instance.yml",
    ".github/workflows/receive-v2.yml": ".github/workflows/receive-v2-instance.yml",
    ".github/workflows/orchestrate-v2.yml": ".github/workflows/orchestrate-v2-instance.yml",
}


def replace_workflow_pin(text: str, workflow_path: str, old: str, new: str) -> str:
    """Vaihda yhden workflow-usesin SHA sekä yksi software_revision-syöte."""
    uses = re.compile(
        rf"(?m)^(?P<prefix>\s*uses:\s*{re.escape(REPOSITORY)}/"
        rf"{re.escape(workflow_path)}@)(?P<sha>[0-9a-f]{{40}})(?P<suffix>\s*)$"
    )
    inputs = re.compile(
        r"(?m)^(?P<prefix>\s*software_revision:\s*)(?P<sha>[0-9a-f]{40})(?P<suffix>\s*)$"
    )
    for pattern, label in ((uses, "uses"), (inputs, "software_revision")):
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(f"{workflow_path}: odotettiin täsmälleen yhtä {label}-viittausta.")
        if matches[0].group("sha") != old:
            raise ValueError(f"{workflow_path}: {label}-viittaus ei vastaa config/software.json-arvoa.")
        text = pattern.sub(
            lambda match: match.group("prefix") + new + match.group("suffix"),
            text,
            count=1,
        )
    return text


def build_all_updates(root: Path, new_revision: str) -> dict[str, str]:
    """Muodosta ja validoi kaikki päivitykset ennen tiedostojen kirjoittamista."""
    if not isinstance(new_revision, str) or not SHA.fullmatch(new_revision):
        raise ValueError("Uuden ohjelmistorevision on oltava 40-merkkinen lowercase commit-SHA.")

    config_path = root / "config/software.json"
    start_path = root / ".github/workflows/start-instance.yml"
    queue_path = root / ".github/workflows/queue-check.yml"
    try:
        config_text = config_path.read_text(encoding="utf-8")
        start_text = start_path.read_text(encoding="utf-8")
        queue_text = queue_path.read_text(encoding="utf-8")
        config = json.loads(config_text)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Pakollisten ohjelmistokiinnitystiedostojen luku epäonnistui: {error}") from error

    old_revision = config.get("software_revision") if isinstance(config, dict) else None
    if not isinstance(old_revision, str) or not SHA.fullmatch(old_revision):
        raise ValueError("config/software.json-tiedoston software_revision ei ole kelvollinen commit-SHA.")

    updated = build_updated_contents(config_text, start_text, queue_text, new_revision)
    for path, reusable_path in EXTRA_WORKFLOWS.items():
        file_path = root / path
        if not file_path.is_file():
            raise ValueError(f"Pakollinen työnkulku puuttuu: {path}")
        try:
            workflow_text = file_path.read_text(encoding="utf-8")
        except OSError as error:
            raise ValueError(f"Tiedoston {path} luku epäonnistui: {error}") from error
        updated[path] = replace_workflow_pin(workflow_text, reusable_path, old_revision, new_revision)

    return updated


def update_all_pins(root: Path, new_revision: str) -> list[str]:
    """Kirjoita kaikki validoidut tiedostot; palauttaa muuttuneet polut."""
    updated = build_all_updates(root, new_revision)
    paths = {name: root / name for name in updated}
    current = {name: path.read_text(encoding="utf-8") for name, path in paths.items()}
    changed = [name for name in updated if current[name] != updated[name]]
    for name in changed:
        paths[name].write_text(updated[name], encoding="utf-8")
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description="Synkronoi kaikki instanssin ohjelmistorevision kiinnitykset.")
    parser.add_argument("--instance-root", type=Path, required=True)
    parser.add_argument("--new-revision", required=True)
    args = parser.parse_args()
    try:
        changed = update_all_pins(args.instance_root, args.new_revision)
    except (OSError, ValueError) as error:
        print(f"Virhe: {error}", file=sys.stderr)
        return 1
    print("Päivitetyt tiedostot: " + ", ".join(changed) if changed else "Kiinnitykset ovat jo ajan tasalla.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
