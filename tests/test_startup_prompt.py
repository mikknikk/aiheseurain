from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT = ROOT / "prompts/startup/aiheseurain-chatgpt-producer-startup/v1.1.1.txt"
REGISTRY = ROOT / "prompts/registry.json"


class StartupPromptTests(unittest.TestCase):
    def test_startup_prompt_is_registered_and_revision_pinned(self):
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        entries = [
            item for item in registry["prompts"]
            if item.get("prompt_id") == "aiheseurain-chatgpt-producer-startup"
        ]
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["prompt_type"], "startup")
        self.assertEqual(entry["canonical_version"], "1.1.1")
        self.assertEqual(entry["status"], "planned")
        self.assertTrue(PROMPT.is_file())
        header = PROMPT.read_text(encoding="utf-8").splitlines()[:5]
        self.assertIn("version: 1.1.1", header)

    def test_canonical_general_producer_prompt_header_matches_registry(self):
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        entry = next(
            item for item in registry["prompts"]
            if item.get("prompt_id") == "aiheseurain-general-producer"
        )
        version = entry["canonical_version"]
        prompt = ROOT / f"prompts/producer/aiheseurain-general-producer/v{version}.txt"
        self.assertTrue(prompt.is_file())
        self.assertIn(f"versio {version}", prompt.read_text(encoding="utf-8").splitlines()[0])

    def test_startup_prompt_uses_direct_manifest_and_finishes_after_inbox_commit(self):
        text = PROMPT.read_text(encoding="utf-8")
        for required in (
            "data/producer/active-task.json",
            "raportit-inbox",
            "run_id",
            "main-haaran",
            "no-op-suorituksena",
            "atomisena commitina",
            "repository-, branch-, path- ja revision-viitteistä",
            "Älä odota",
            "varsinaiseen tutkimukseen ja raportointiin",
        ):
            self.assertIn(required, text)
        for removed in (
            "claim-requests",
            "claim-responses",
            "producer-claim.yml",
            "heartbeat_interval_seconds",
            "already_handed_off",
        ):
            self.assertNotIn(removed, text)

    def test_startup_prompt_has_no_topic_specific_research_content(self):
        text = PROMPT.read_text(encoding="utf-8").lower()
        for topic in ("taylor swift", "tolkien", "jäkälä", "euroviisut"):
            self.assertNotIn(topic, text)


if __name__ == "__main__":
    unittest.main()
