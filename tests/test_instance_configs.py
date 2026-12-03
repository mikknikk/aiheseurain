"""Testaa instanssikohtaisten määritysten tunniste- ja viittauseheys."""

from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from pathlib import Path

from scripts.validate_instance_configs import validate_instance_configs


class InstanceConfigIntegrityTests(unittest.TestCase):
    """Varmista kelvollinen esimerkkikokonaisuus ja keskeisten virheiden havaitseminen."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for directory in (
            "config/task-types", "config/profiles", "config/topics",
            "config/maintenance-tasks", "config/production-tasks", "data/sources", "docs/task-types",
            "docs/profiles", "docs/topics", "docs/maintenance", "docs/production-tasks",
        ):
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        self.write("data/sources/registry.json", {"schema_version": "1.0.0", "sources": []})
        self.write("config/task-types/news-report.json", {
            "schema_version": "1.0.0", "id": "news-report",
            "description": "Esimerkkitehtävätyyppi.",
            "config_schema": {"repository": "software", "path": "schemas/definitions/task-type-config/news-report.schema.json"},
            "defaults": {}, "overridable_paths": ["/search_terms"],
            "processing": {}, "reporting": {}, "default_sources": [],
            "required_sources": [], "instruction": "docs/task-types/news-report.md", "execution_policy": {"task": {"deadline_seconds": 3600, "retry": {"max_attempts": 1, "initial_delay_seconds": 60, "multiplier": 2, "max_delay_seconds": 600, "jitter_percent": 10}}, "receiver": {"deadline_seconds": 1800, "retry": {"max_attempts": 1, "initial_delay_seconds": 30, "multiplier": 2, "max_delay_seconds": 300, "jitter_percent": 10}}},
        })
        self.write("docs/task-types/news-report.md", "# Esimerkkitehtävätyyppi\n")
        self.write("config/profiles/general-news.json", {
            "schema_version": "1.0.0", "id": "general-news",
            "task_type": "news-report", "description": "Esimerkkiprofiili.",
            "settings": {}, "instruction": "docs/profiles/general-news.md",
        })
        self.write("docs/profiles/general-news.md", "# Esimerkkiprofiili\n")
        self.write("config/profiles/regional-context.json", {
            "schema_version": "1.0.0", "id": "regional-context",
            "task_type": "news-report", "description": "Toinen esimerkkiprofiili.",
            "settings": {"content_scope": "example-region"},
            "instruction": "docs/profiles/regional-context.md",
        })
        self.write("docs/profiles/regional-context.md", "# Toinen profiili\n")
        self.write("config/topics/example-topic.json", {
            "schema_version": "1.0.0", "topic_id": "example-topic",
            "tracking_id": str(uuid.uuid4()), "task_type": "news-report",
            "enabled": False, "profiles": ["general-news", "regional-context"],
            "interval": {"value": 7, "unit": "day"}, "initial_due_at": "2026-12-02T09:00:00+02:00", "settings": {},
            "source_registry": {"repository": "instance", "path": "data/sources/registry.json"},
            "source_selection": {"mode": "inherit", "entries": []},
            "instruction": "docs/topics/example-topic.md",
        })
        self.write("docs/topics/example-topic.md", "# Esimerkkiaihe\n")
        self.write("config/maintenance-tasks/example-integrity-review.json", {
            "schema_version": "1.0.0",
            "maintenance_task_id": "example-integrity-review",
            "maintenance_type_id": "integrity-review",
            "description": "Esimerkinomainen ylläpitotehtävä.",
            "enabled": False,
            "scope": {"kind": "instance", "targets": []},
            "trigger": {"mode": "manual"},
            "settings": {"activity_level": "advisory", "allowed_actions": []},
            "instruction": "docs/maintenance/integrity-review.md", "execution_policy": {"task": {"deadline_seconds": 3600, "retry": {"max_attempts": 1, "initial_delay_seconds": 60, "multiplier": 2, "max_delay_seconds": 600, "jitter_percent": 10}}, "receiver": {"deadline_seconds": 1800, "retry": {"max_attempts": 1, "initial_delay_seconds": 30, "multiplier": 2, "max_delay_seconds": 300, "jitter_percent": 10}}},
        })
        self.write("docs/maintenance/integrity-review.md", "# Ylläpidon esimerkki\n")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, relative_path: str, data: object) -> None:
        """Kirjoita testin JSON-aineisto tai Markdown-ohje väliaikaiseen instanssiin."""
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            path.write_text(data, encoding="utf-8")
        else:
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def errors(self) -> list[str]:
        """Suorita sama tarkistus kuin instanssin käynnistysvaiheessa."""
        return validate_instance_configs(self.root)


    def add_research_production_example(self) -> None:
        """Lisää v2-tehtävätyypin ja passiivisen, aiheettoman production-määrityksen."""
        task_type_policy = {
            "task": {"deadline_seconds": 86400, "retry": {"max_attempts": 1, "initial_delay_seconds": 60, "multiplier": 2, "max_delay_seconds": 3600, "jitter_percent": 10}},
            "receiver": {"deadline_seconds": 3600, "retry": {"max_attempts": 1, "initial_delay_seconds": 30, "multiplier": 2, "max_delay_seconds": 1800, "jitter_percent": 10}},
        }
        production_policy = {
            "task": {
                **task_type_policy["task"],
                "claim_lease_seconds": 300,
                "heartbeat_interval_seconds": 60,
                "max_claim_attempts": 2,
            },
            "receiver": task_type_policy["receiver"],
        }
        self.write("config/task-types/research.json", {
            "schema_version": "2.0.0", "id": "research", "description": "Yleinen tutkimustehtävä.",
            "config_schema": {"repository": "software", "path": "schemas/configuration/task-type-config/research.schema.json"},
            "defaults": {}, "overridable_paths": ["/question", "/scope"],
            "processing": {"purpose": "research", "period_requirement": "optional"},
            "default_sources": [], "required_sources": [],
            "instruction": "docs/task-types/research.md", "execution_policy": task_type_policy,
        })
        self.write("docs/task-types/research.md", "# Tutkimustehtävä\n")
        self.write("config/production-tasks/example-research.json", {
            "schema_version": "1.0.0", "production_task_id": "example-research",
            "description": "Passiivinen tutkimusesimerkki.", "enabled": False, "task_type": "research",
            "profiles": [], "settings": {"question": "Tutkimuskysymys"}, "inputs": [],
            "publication_targets": [
                {"id": "research-html", "format": "html", "enabled": False, "settings": {}},
                {"id": "research-rss", "format": "rss", "enabled": False, "settings": {}},
            ],
            "instruction": "docs/production-tasks/example-research.md", "execution": {"mode": "manual"},
            "execution_policy": production_policy,
        })
        self.write("docs/production-tasks/example-research.md", "# Production-esimerkki\n")

    def test_production_task_can_be_one_off_without_topic_profile_or_period(self) -> None:
        self.add_research_production_example()
        self.assertEqual(self.errors(), [])

    def test_production_task_requires_complete_claim_policy(self) -> None:
        self.add_research_production_example()
        path = self.root / "config/production-tasks/example-research.json"
        task = json.loads(path.read_text(encoding="utf-8"))
        task["execution_policy"]["task"].pop("claim_lease_seconds")
        self.write("config/production-tasks/example-research.json", task)
        self.assertTrue(any("claim-lease-asetukset" in error for error in self.errors()))

    def test_production_task_requires_v2_task_type(self) -> None:
        self.add_research_production_example()
        task_type = json.loads((self.root / "config/task-types/research.json").read_text(encoding="utf-8"))
        task_type["schema_version"] = "1.0.0"
        self.write("config/task-types/research.json", task_type)
        self.assertTrue(any("production-tehtävä edellyttää" in error for error in self.errors()))

    def test_example_production_task_must_remain_disabled(self) -> None:
        self.add_research_production_example()
        task = json.loads((self.root / "config/production-tasks/example-research.json").read_text(encoding="utf-8"))
        task["enabled"] = True
        self.write("config/production-tasks/example-research.json", task)
        self.assertTrue(any("esimerkinomaista production-tehtävää" in error for error in self.errors()))

    def test_duplicate_publication_target_ids_are_rejected(self) -> None:
        self.add_research_production_example()
        path = self.root / "config/production-tasks/example-research.json"
        task = json.loads(path.read_text(encoding="utf-8"))
        task["publication_targets"].append(dict(task["publication_targets"][0]))
        self.write("config/production-tasks/example-research.json", task)
        self.assertTrue(any("julkaisukohteen tunniste esiintyy kahdesti" in error for error in self.errors()))

    def test_v2_topic_requires_matching_v2_task_type(self) -> None:
        self.add_research_production_example()
        self.write("config/topics/example-topic-v2.json", {
            "schema_version": "2.0.0", "topic_id": "example-topic-v2", "tracking_id": str(uuid.uuid4()),
            "task_type": "research", "enabled": False, "profiles": [],
            "interval": {"value": 7, "unit": "day"}, "initial_due_at": "2026-12-02T09:00:00+02:00",
            "settings": {"question": "Tutkimuskysymys"},
            "source_registry": {"repository": "instance", "path": "data/sources/registry.json"},
            "source_selection": {"mode": "inherit", "entries": []},
            "instruction": "docs/topics/example-topic-v2.md", "publication_targets": [],
        })
        self.write("docs/topics/example-topic-v2.md", "# Aihe v2\n")
        self.assertEqual(self.errors(), [])

    def test_complete_example_configuration_is_valid(self) -> None:
        self.assertEqual(self.errors(), [])

    def test_external_cron_workflow_dispatch_does_not_require_actions_schedule(self) -> None:
        self.write("config/instance.json", {
            "timezone": "Europe/Helsinki",
            "queue_policy": {"check_interval_minutes": 15},
        })
        self.write(".github/workflows/queue-check.yml", 'on:\n  workflow_dispatch:\n')
        self.assertEqual(self.errors(), [])

    def test_queue_workflow_rejects_github_actions_schedule(self) -> None:
        self.write("config/instance.json", {
            "timezone": "Europe/Helsinki",
            "queue_policy": {"check_interval_minutes": 15},
        })
        self.write(
            ".github/workflows/queue-check.yml",
            'on:\n  workflow_dispatch:\n  schedule:\n    - cron: "*/15 * * * *"\n',
        )
        self.assertTrue(any("GitHub Actions schedule" in error for error in self.errors()))

    def test_topic_tracking_id_must_be_uuid4(self) -> None:
        path = self.root / "config/topics/example-topic.json"
        topic = json.loads(path.read_text(encoding="utf-8"))
        topic["tracking_id"] = "not-a-uuid"
        self.write("config/topics/example-topic.json", topic)
        self.assertTrue(any("tracking_id" in error for error in self.errors()))

    def test_profile_must_match_topic_task_type(self) -> None:
        path = self.root / "config/profiles/general-news.json"
        profile = json.loads(path.read_text(encoding="utf-8"))
        profile["task_type"] = "event-monitor"
        self.write("config/profiles/general-news.json", profile)
        self.assertTrue(any("tehtävätyyppi ei vastaa" in error for error in self.errors()))

    def test_example_topic_must_remain_disabled(self) -> None:
        path = self.root / "config/topics/example-topic.json"
        topic = json.loads(path.read_text(encoding="utf-8"))
        topic["enabled"] = True
        self.write("config/topics/example-topic.json", topic)
        self.assertTrue(any("ei saa aktivoida" in error for error in self.errors()))

    def test_protected_overrides_are_rejected(self) -> None:
        path = self.root / "config/task-types/news-report.json"
        task_type = json.loads(path.read_text(encoding="utf-8"))
        task_type["overridable_paths"].append("/timezone")
        self.write("config/task-types/news-report.json", task_type)
        self.assertTrue(any("suojattua asetusta" in error for error in self.errors()))

    def test_maintenance_task_requires_a_stable_slug(self) -> None:
        path = self.root / "config/maintenance-tasks/example-integrity-review.json"
        task = json.loads(path.read_text(encoding="utf-8"))
        task["maintenance_task_id"] = "Not_A_Slug"
        self.write("config/maintenance-tasks/example-integrity-review.json", task)
        self.assertTrue(any("maintenance_task_id" in error for error in self.errors()))

    def test_manual_trigger_is_configured_without_requester_identity(self) -> None:
        path = self.root / "config/maintenance-tasks/example-integrity-review.json"
        task = json.loads(path.read_text(encoding="utf-8"))
        task["trigger"] = {"mode": "manual"}
        self.write("config/maintenance-tasks/example-integrity-review.json", task)
        self.assertEqual(self.errors(), [])

    def test_missing_instruction_is_rejected(self) -> None:
        (self.root / "docs/topics/example-topic.md").unlink()
        self.assertTrue(any("ohjetiedostoa ei löydy" in error for error in self.errors()))

    def test_required_source_must_be_in_default_sources(self) -> None:
        path = self.root / "config/task-types/news-report.json"
        task_type = json.loads(path.read_text(encoding="utf-8"))
        task_type["required_sources"] = [{"source_id": "official-source", "channel_id": "official-site"}]
        self.write("config/task-types/news-report.json", task_type)
        self.assertTrue(any("pakollisen lähde" in error for error in self.errors()))


    def valid_source(self) -> dict:
        """Palauta pieni, rakenteellisesti kelvollinen lähde- ja kanavaesimerkki."""
        return {
            "id": "official-source",
            "name": "Esimerkkilähde",
            "publisher": "Esimerkkijulkaisija",
            "source_type": "official_source",
            "description": "Testikäyttöön tarkoitettu lähde.",
            "homepage_url": "https://example.org/",
            "languages": ["fi"],
            "regions": ["FI"],
            "reliability": "unassessed",
            "reliability_notes": "Testiesimerkki; ei toimituksellista arviota.",
            "technical_access": {"access_model": "public"},
            "channels": [{
                "channel_id": "official-site",
                "name": "Virallinen sivusto",
                "url": "https://example.org/news",
                "channel_type": "website",
                "content_scope": "Testisisältö",
                "technical_access": {"access_model": "public", "content_format": "html"},
            }],
        }

    def test_source_channel_reference_is_resolved(self) -> None:
        registry = {"schema_version": "1.0.0", "sources": [self.valid_source()]}
        self.write("data/sources/registry.json", registry)
        task_path = self.root / "config/task-types/news-report.json"
        task_type = json.loads(task_path.read_text(encoding="utf-8"))
        task_type["default_sources"] = [{
            "source_id": "official-source", "priority": 2,
            "roles": ["official_confirmation"], "channels": ["official-site"],
        }]
        task_type["required_sources"] = [{
            "source_id": "official-source", "channel_id": "official-site",
        }]
        self.write("config/task-types/news-report.json", task_type)
        self.assertEqual(self.errors(), [])

    def test_unknown_channel_reference_is_rejected(self) -> None:
        registry = {"schema_version": "1.0.0", "sources": [self.valid_source()]}
        self.write("data/sources/registry.json", registry)
        topic_path = self.root / "config/topics/example-topic.json"
        topic = json.loads(topic_path.read_text(encoding="utf-8"))
        topic["source_selection"] = {
            "mode": "extend",
            "entries": [{
                "source_id": "official-source", "priority": 2,
                "roles": ["verification"], "channels": ["missing-channel"],
            }],
        }
        self.write("config/topics/example-topic.json", topic)
        self.assertTrue(any("ei kuulu lähteeseen" in error for error in self.errors()))

    def test_topic_cannot_override_protected_timezone(self) -> None:
        topic_path = self.root / "config/topics/example-topic.json"
        topic = json.loads(topic_path.read_text(encoding="utf-8"))
        topic["settings"] = {"timezone": "Europe/London"}
        self.write("config/topics/example-topic.json", topic)
        self.assertTrue(any("suojattua avainta" in error for error in self.errors()))

    def test_scheduled_trigger_requires_due_time(self) -> None:
        task_path = self.root / "config/maintenance-tasks/example-integrity-review.json"
        task = json.loads(task_path.read_text(encoding="utf-8"))
        task["trigger"] = {"mode": "scheduled"}
        self.write("config/maintenance-tasks/example-integrity-review.json", task)
        self.assertTrue(any("schedule" in error for error in self.errors()))


    def test_broken_internal_markdown_link_is_rejected(self) -> None:
        self.write("README.md", "[Puuttuva ohje](docs/missing.md)\n")
        self.assertTrue(any("rikkinäinen sisäinen linkki" in error for error in self.errors()))

    def test_source_default_requires_priority_and_roles(self) -> None:
        self.write("data/sources/registry.json", {
            "schema_version": "1.0.0", "sources": [self.valid_source()]
        })
        task_path = self.root / "config/task-types/news-report.json"
        task_type = json.loads(task_path.read_text(encoding="utf-8"))
        task_type["default_sources"] = [{
            "source_id": "official-source", "channels": ["official-site"]
        }]
        self.write("config/task-types/news-report.json", task_type)
        errors = self.errors()
        self.assertTrue(any("priority-arvon" in error for error in errors))
        self.assertTrue(any("roles-listassa" in error for error in errors))


    def test_duplicate_profile_in_topic_is_rejected(self) -> None:
        topic_path = self.root / "config/topics/example-topic.json"
        topic = json.loads(topic_path.read_text(encoding="utf-8"))
        topic["profiles"] = ["general-news", "general-news"]
        self.write("config/topics/example-topic.json", topic)
        self.assertTrue(any("esiintyy kahdesti" in error for error in self.errors()))

    def test_event_trigger_requires_an_event_reference(self) -> None:
        task_path = self.root / "config/maintenance-tasks/example-integrity-review.json"
        task = json.loads(task_path.read_text(encoding="utf-8"))
        task["trigger"] = {"mode": "event"}
        self.write("config/maintenance-tasks/example-integrity-review.json", task)
        self.assertTrue(any("event_type" in error for error in self.errors()))


    def test_example_maintenance_task_must_remain_disabled(self) -> None:
        task_path = self.root / "config/maintenance-tasks/example-integrity-review.json"
        task = json.loads(task_path.read_text(encoding="utf-8"))
        task["enabled"] = True
        self.write("config/maintenance-tasks/example-integrity-review.json", task)
        self.assertTrue(any("ei saa aktivoida" in error for error in self.errors()))


if __name__ == "__main__":
    unittest.main()
