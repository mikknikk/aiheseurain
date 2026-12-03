from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT = ROOT / "prompts/startup/aiheseurain-chatgpt-producer-startup/v1.0.2.txt"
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
        self.assertEqual(entry["canonical_version"], "1.0.2")
        self.assertEqual(entry["status"], "planned")
        self.assertTrue(PROMPT.is_file())
        header = PROMPT.read_text(encoding="utf-8").splitlines()[:4]
        self.assertIn("version: 1.0.2", header)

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

    def test_startup_prompt_requires_manifest_pinned_task_and_claim(self):
        text = PROMPT.read_text(encoding="utf-8")
        for required in (
            "data/producer/active-task.json",
            "raportit-inbox",
            "producer_prompt",
            "SHA-256",
            "CAS-suojattu",
            "claim-requests",
            "claim-responses",
            "producer-claim.yml",
            "heartbeat",
            "heartbeat_interval_seconds",
            "handoff",
            "delivery_sha256",
            "already_handed_off",
            "pysähdy",
            "no_work",
            "blocked",
        ):
            self.assertIn(required, text)
        self.assertNotIn("Aja automaattisesti", text)

    def test_startup_prompt_has_no_topic_specific_research_content(self):
        text = PROMPT.read_text(encoding="utf-8").lower()
        for topic in ("taylor swift", "tolkien", "jäkälä", "euroviisut"):
            self.assertNotIn(topic, text)


if __name__ == "__main__":
    unittest.main()
