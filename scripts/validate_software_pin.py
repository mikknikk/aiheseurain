"""Tarkista instanssirepon ohjelmistorevision kiinnityksen eheys.

Tämä yhteinen tarkistus suoritetaan ohjelmistorepon kiinnitetystä revisiosta.
Se lukee instanssirepon config/software.json- ja käynnistystyönkulkutiedostot,
mutta ei muuta niitä eikä hae GitHub-asetuksia.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

import yaml
from pathlib import Path

EXPECTED_REPOSITORY = "mikknikk/aiheseurain"
EXPECTED_WORKFLOW = ".github/workflows/instance-start.yml"
EXPECTED_QUEUE_WORKFLOW = ".github/workflows/queue-instance.yml"
SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")


def validate_software_pin(
    config: object, workflow_text: str, expected_revision: str | None = None,
    queue_workflow_text: str | None = None,
    additional_workflows: dict[str, tuple[str, str]] | None = None,
) -> list[str]:
    """Palauta kaikki ohjelmistokiinnityksen rakenteelliset ristiriidat."""
    errors: list[str] = []

    if not isinstance(config, dict):
        return ["config/software.json: juuren on oltava JSON-objekti."]

    required = {
        "schema_version",
        "software_repository",
        "software_revision",
        "update_policy",
    }
    missing = required - set(config)
    unknown = set(config) - required
    if missing:
        errors.append(
            "config/software.json: puuttuvat kentät: "
            + ", ".join(sorted(missing))
        )
    if unknown:
        errors.append(
            "config/software.json: tuntemattomat kentät: "
            + ", ".join(sorted(unknown))
        )

    if config.get("schema_version") != "1.0.0":
        errors.append("schema_version: odotetaan arvoa 1.0.0.")

    if config.get("software_repository") != EXPECTED_REPOSITORY:
        errors.append(
            f"software_repository: arvon on oltava {EXPECTED_REPOSITORY}."
        )

    revision = config.get("software_revision")
    valid_revision = isinstance(revision, str) and bool(
        SHA_PATTERN.fullmatch(revision)
    )
    if not valid_revision:
        errors.append(
            "software_revision: arvon on oltava täsmälleen 40 pientä "
            "heksadesimaalimerkkiä sisältävä commit-SHA."
        )
    elif expected_revision is not None and revision != expected_revision:
        errors.append(
            "Käynnissä olevan uudelleenkäytettävän työnkulun revisio "
            "ei vastaa config/software.json-tiedoston SHA:ta."
        )

    if config.get("update_policy") != "manual":
        errors.append("update_policy: ensimmäisessä versiossa sallitaan vain manual.")

    # Etsi vain GitHub Actionsin uses-rivit. Muiden actionien viitteet eivät
    # kuulu ohjelmistorevision vertailuun.
    uses_values = re.findall(r"(?m)^\s*uses:\s*([^\s]+)\s*$", workflow_text)
    expected_prefix = f"{EXPECTED_REPOSITORY}/"
    software_uses = [
        value for value in uses_values if value.startswith(expected_prefix)
    ]

    if len(software_uses) != 1:
        errors.append(
            "Käynnistystyönkulussa on oltava täsmälleen yksi viittaus "
            "odotettuun Aiheseurain-ohjelmistorepoon."
        )
    elif valid_revision:
        expected_uses = f"{EXPECTED_REPOSITORY}/{EXPECTED_WORKFLOW}@{revision}"
        if software_uses[0] != expected_uses:
            errors.append(
                "Käynnistystyönkulun uses-viittauksen repositorio, polku "
                "tai SHA ei vastaa config/software.json-tiedostoa."
            )

    input_values = re.findall(
        r"(?m)^\s*software_revision:\s*([^\s#]+)\s*$", workflow_text
    )
    if len(input_values) != 1:
        errors.append(
            "Käynnistystyönkulussa on oltava täsmälleen yksi "
            "software_revision-syöte."
        )
    elif valid_revision and input_values[0] != revision:
        errors.append(
            "workflow_callin software_revision-syöte ei vastaa "
            "config/software.json-tiedoston SHA:ta."
        )

    if queue_workflow_text is not None:
        try:
            queue_document = yaml.load(queue_workflow_text, Loader=yaml.BaseLoader)
        except yaml.YAMLError as error:
            errors.append(f"Jonotustyönkulun YAML-rakenne on virheellinen: {error}")
            queue_document = None
        if not isinstance(queue_document, dict):
            errors.append("Jonotustyönkulun juuren on oltava YAML-objekti.")
        else:
            triggers = queue_document.get("on")
            if not isinstance(triggers, dict) or "workflow_dispatch" not in triggers:
                errors.append("Jonotustyönkulussa on oltava workflow_dispatch-trigger; automaattinen käynnistys hoidetaan ulkoisella cron-ajastuksella.")
            elif "schedule" in triggers:
                errors.append("Jonotustyönkulussa ei saa olla GitHub Actions schedule-triggeriä; ulkoinen cron on ainoa Aiheseuraimen ajastin.")
            concurrency = queue_document.get("concurrency")
            if not isinstance(concurrency, dict):
                errors.append("Jonotustyönkulusta puuttuu instanssikohtainen concurrency-ryhmä.")
            elif not concurrency.get("group") or concurrency.get("cancel-in-progress") != "false":
                errors.append("Jonotustyönkulun concurrency-ryhmän on oltava yksilöivä ja cancel-in-progress=false.")
            jobs = queue_document.get("jobs", {})
            queue_job = jobs.get("queue", {}) if isinstance(jobs, dict) else {}
            queue_permissions = queue_job.get("permissions") if isinstance(queue_job, dict) else None
            if not isinstance(queue_permissions, dict) or queue_permissions.get("contents") != "write":
                errors.append("Jonotustyönkulun queue-jobilta puuttuu contents: write -oikeus.")
        if not re.search(r"(?m)^concurrency:\s*$", queue_workflow_text):
            errors.append("Jonotustyönkulusta puuttuu instanssikohtainen concurrency-ryhmä.")
        if not re.search(r"(?m)^\s+group:\s*\S+", queue_workflow_text):
            errors.append("Jonotustyönkulun concurrency-ryhmältä puuttuu yksilöivä group.")
        if not re.search(r"(?m)^\s+cancel-in-progress:\s*false\s*$", queue_workflow_text):
            errors.append("Jonotustyönkulun cancel-in-progress-asetuksen on oltava false.")

    if queue_workflow_text is not None and valid_revision:
        queue_uses = [
            line.strip().split("uses:", 1)[1].strip()
            for line in queue_workflow_text.splitlines()
            if line.strip().startswith("uses:")
        ]
        queue_software_uses = [
            value for value in queue_uses if value.startswith(expected_prefix)
        ]
        expected_queue_uses = f"{EXPECTED_REPOSITORY}/{EXPECTED_QUEUE_WORKFLOW}@{revision}"
        if queue_software_uses != [expected_queue_uses]:
            errors.append(
                "Jonotustyönkulun uses-viittauksen repositorio, polku tai SHA "
                "ei vastaa config/software.json-tiedostoa."
            )
        queue_inputs = [
            line.strip().split("software_revision:", 1)[1].strip()
            for line in queue_workflow_text.splitlines()
            if line.strip().startswith("software_revision:")
        ]
        if queue_inputs != [revision]:
            errors.append(
                "Jonotustyönkulun software_revision-syöte ei vastaa "
                "config/software.json-tiedoston SHA:ta."
            )

    # Tarkista samalla yhteisellä logiikalla myös Pages-, tietoturva- ja
    # vastaanottotyönkulkujen staattiset reusable-workflow-kiinnitykset.
    for workflow_label, (workflow_text_extra, reusable_path) in (additional_workflows or {}).items():
        extra_uses = re.findall(r"(?m)^\s*uses:\s*([^\s]+)\s*$", workflow_text_extra)
        expected_uses = f"{EXPECTED_REPOSITORY}/{reusable_path}@{revision}"
        matching_repo = [value for value in extra_uses if value.startswith(expected_prefix)]
        if len(matching_repo) != 1 or (valid_revision and matching_repo != [expected_uses]):
            errors.append(
                f"{workflow_label}: reusable-workflow-uses-viittauksen on vastattava "
                "config/software.json-tiedoston SHA:ta ja odotettua polkua."
            )
        extra_inputs = re.findall(
            r"(?m)^\s*software_revision:\s*([^\s#]+)\s*$",
            workflow_text_extra,
        )
        if len(extra_inputs) != 1 or (valid_revision and extra_inputs != [revision]):
            errors.append(
                f"{workflow_label}: software_revision-syötteen on vastattava "
                "config/software.json-tiedoston SHA:ta."
            )

    return errors


def main() -> int:
    """Lue instanssin määritykset ja palauta CI:lle sopiva poistumiskoodi."""
    parser = argparse.ArgumentParser(
        description="Tarkista instanssin ohjelmistorevision SHA-kiinnitys."
    )
    parser.add_argument(
        "--software-config",
        type=Path,
        required=True,
        help="Instanssirepon ohjelmistorevision kanoninen JSON-määritys.",
    )
    parser.add_argument(
        "--workflow",
        type=Path,
        required=True,
        help="Instanssirepon käynnistystyönkulku.",
    )
    parser.add_argument(
        "--queue-workflow",
        type=Path,
        help="Instanssirepon ajastettu jonotustyönkulku.",
    )
    parser.add_argument(
        "--expected-revision",
        required=True,
        help="Käynnissä olevan uudelleenkäytettävän työnkulun SHA.",
    )
    parser.add_argument("--publish-workflow", type=Path, required=True)
    parser.add_argument("--security-workflow", type=Path, required=True)
    parser.add_argument("--receive-workflow", type=Path, required=True)
    parser.add_argument("--orchestrator-workflow", type=Path, required=True)
    args = parser.parse_args()

    try:
        config = json.loads(args.software_config.read_text(encoding="utf-8"))
        workflow_text = args.workflow.read_text(encoding="utf-8")
        queue_workflow_text = (
            args.queue_workflow.read_text(encoding="utf-8")
            if args.queue_workflow else None
        )
        additional_workflows = {}
        for label, path, reusable in (
            ("Pages-julkaisutyönkulku", args.publish_workflow, ".github/workflows/publish-pages-instance.yml"),
            ("Tietoturva-auditoinnin työnkulku", args.security_workflow, ".github/workflows/security-audit-instance.yml"),
            ("Vastaanottotyönkulku", args.receive_workflow, ".github/workflows/receive-v2-instance.yml"),
            ("V2-orkestrointityönkulku", args.orchestrator_workflow, ".github/workflows/orchestrate-v2-instance.yml"),
        ):
            if path:
                additional_workflows[label] = (path.read_text(encoding="utf-8"), reusable)
    except OSError as error:
        print(f"Virhe tiedoston lukemisessa: {error}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as error:
        print(
            f"Virheellinen JSON tiedostossa {args.software_config}, "
            f"rivi {error.lineno}, sarake {error.colno}: {error.msg}",
            file=sys.stderr,
        )
        return 1

    errors = validate_software_pin(
        config, workflow_text, args.expected_revision, queue_workflow_text,
        additional_workflows,
    )
    if errors:
        for error in errors:
            print(f"Virhe: {error}", file=sys.stderr)
        return 1

    print("Ohjelmistorevision määritys ja käynnistysviittaukset täsmäävät.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
