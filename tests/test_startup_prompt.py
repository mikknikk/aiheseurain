from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "prompts/registry.json"


def registered_prompt(prompt_id: str) -> tuple[dict, Path]:
    """Palauttaa rekisteröidyn promptin tiedot ja version mukaisen tiedostopolun."""
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    entries = [item for item in registry["prompts"] if item.get("prompt_id") == prompt_id]
    if len(entries) != 1:
        raise AssertionError(f"Promptille {prompt_id} pitää olla täsmälleen yksi rekisteritietue.")
    entry = entries[0]
    folder = "startup" if entry["prompt_type"] == "startup" else "producer"
    version = entry["canonical_version"]
    filename = f"v{version}.txt"
    path = ROOT / "prompts" / folder / prompt_id / filename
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
                expected_header = (
                    f"version: {entry['canonical_version']}"
                    if entry["prompt_type"] == "startup"
                    else f"versio {entry['canonical_version']}"
                )
                self.assertTrue(any(expected_header in line for line in text.splitlines()[:5]))

    def test_startup_prompt_uses_direct_manifest_and_finishes_after_inbox_commit(self):
        entry, path = registered_prompt("aiheseurain-chatgpt-producer-startup")
        self.assertEqual(entry["status"], "planned")
        text = path.read_text(encoding="utf-8")
        for required in (
            "data/producer/active-task.json",
            "inbox-haarasta",
            "run_id",
            "main-haaran",
            "no-op-suorituksena",
            "atomisena commitina",
            "repository-, branch-, path- ja revision-viitteistä",
            "Älä odota",
            "varsinaiseen tutkimukseen ja raportointiin",
        ):
            self.assertIn(required, text)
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

    def test_startup_prompt_has_no_topic_specific_research_content(self):
        _, path = registered_prompt("aiheseurain-chatgpt-producer-startup")
        text = path.read_text(encoding="utf-8").lower()
        for topic in ("taylor swift", "tolkien", "jäkälä", "euroviisut"):
            self.assertNotIn(topic, text)


if __name__ == "__main__":
    unittest.main()
