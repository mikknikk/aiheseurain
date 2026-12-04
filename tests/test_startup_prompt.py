from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "prompts/registry.json"


def registered_prompt(prompt_id: str) -> tuple[dict, Path]:
    """Palauttaa rekisteröidyn promptin tiedot ja sen kanonisen tiedostopolun."""
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    entries = [item for item in registry["prompts"] if item.get("prompt_id") == prompt_id]
    if len(entries) != 1:
        raise AssertionError(f"Promptille {prompt_id} pitää olla täsmälleen yksi rekisteritietue.")
    entry = entries[0]
    if entry["prompt_type"] == "startup":
        path = ROOT / "prompts/startup/aiheseurain-chatgpt-producer-startup.txt"
    else:
        path = ROOT / "prompts/producer" / prompt_id / f"v{entry['canonical_version']}.txt"
    return entry, path


class StartupPromptTests(unittest.TestCase):
    def test_registered_prompts_exist_and_their_headers_match_registry(self):
        for prompt_id in (
            "aiheseurain-chatgpt-producer-startup",
            "aiheseurain-general-producer",
        ):
            with self.subTest(prompt_id=prompt_id):
                entry, path = registered_prompt(prompt_id)
                self.assertTrue(path.is_file(), f"Rekisteröidyn promptin tiedosto puuttuu: {path}")
                text = path.read_text(encoding="utf-8")
                if entry["prompt_type"] == "startup":
                    self.assertEqual(entry["canonical_version"], "stable-bootstrap")
                    self.assertIn("current.txt", text)
                    self.assertFalse(any("version:" in line for line in text.splitlines()[:5]))
                else:
                    self.assertIn(f"versio {entry['canonical_version']}", text.splitlines()[0])

    def test_startup_bootstrap_is_stable_and_loads_current_instructions(self):
        entry, path = registered_prompt("aiheseurain-chatgpt-producer-startup")
        self.assertEqual(entry["status"], "available")
        text = path.read_text(encoding="utf-8")
        for required in (
            "mikknikk/aiheseurain",
            "main",
            "prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt",
            "Älä muuta ChatGPT:n ajoitetun tehtävän aikataulua",
        ):
            self.assertIn(required, text)
        self.assertNotIn("data/producer/active-task.json", text)
        self.assertNotIn("version:", text)

    def test_current_startup_instructions_use_direct_manifest_and_finish_after_inbox_commit(self):
        path = ROOT / "prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt"
        text = path.read_text(encoding="utf-8")
        for required in (
            "data/producer/active-task.json",
            "inbox-haarasta",
            "run_id",
            "no-op-suorituksena",
            "atomisena commitina",
            "muuttumattoman tehtäväsnapshotin",
            "SHA-256-tiivisteellä",
            "älä odota",
            "varsinaiseen tutkimukseen ja raportointiin",
        ):
            self.assertIn(required, text)
        self.assertNotIn("push käynnistää vastaanottotyönkulun", text)
        self.assertNotIn("raportit-inbox", text)
        for removed in (
            "claim-requests",
            "claim-responses",
            "producer-claim.yml",
            "heartbeat_interval_seconds",
            "already_handed_off",
        ):
            self.assertNotIn(removed, text)

    def test_producer_prompt_version_and_branch_contract_match_registry(self):
        entry, path = registered_prompt("aiheseurain-general-producer")
        text = path.read_text(encoding="utf-8")
        self.assertIn(f"versio {entry['canonical_version']}", text.splitlines()[0])
        self.assertIn(f"versio {entry['canonical_version']}", text)
        self.assertIn("inbox-haarasta", text)
        self.assertIn("inbox-haaraan", text)
        self.assertNotIn("raportit-inbox", text)
        self.assertNotIn("raportit-arkisto", text)
        compatibility = entry["compatibility"]
        self.assertIn(compatibility["task_request_schema_version"], text)
        self.assertIn(compatibility["delivery_schema_version"], text)

    def test_startup_instructions_have_no_topic_specific_research_content(self):
        for path in (
            ROOT / "prompts/startup/aiheseurain-chatgpt-producer-startup.txt",
            ROOT / "prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt",
        ):
            text = path.read_text(encoding="utf-8").lower()
            for topic in ("taylor swift", "tolkien", "jäkälä", "euroviisut"):
                self.assertNotIn(topic, text)


if __name__ == "__main__":
    unittest.main()
