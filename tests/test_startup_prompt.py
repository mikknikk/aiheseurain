from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = ROOT / "prompts/startup/aiheseurain-chatgpt-producer-startup.txt"
STARTUP = ROOT / "prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt"
PRODUCER = ROOT / "prompts/producer/current.txt"


class StartupPromptTests(unittest.TestCase):
    def test_single_current_producer_prompt_exists(self):
        text = PRODUCER.read_text(encoding="utf-8")
        self.assertIn("Toimi Aiheseuraimen yleiskäyttöisenä tuottajana", text)
        self.assertIn("prompts/producer/current.txt", text)
        self.assertNotIn("versio 2.1.3", text)
        self.assertNotIn("producer_prompt", text)

    def test_startup_bootstrap_loads_current_instructions(self):
        text = BOOTSTRAP.read_text(encoding="utf-8")
        for required in (
            "mikknikk/aiheseurain",
            "main",
            "prompts/startup/aiheseurain-chatgpt-producer-startup/current.txt",
            "Älä muuta ChatGPT:n ajoitetun tehtävän aikataulua",
        ):
            self.assertIn(required, text)
        self.assertNotIn("data/producer/tehtava.json", text)
        self.assertIn("INSTANCE_REPOSITORY=OWNER/REPOSITORY", text)
        self.assertNotIn("mikknikk/aiheseuranta", text)
        self.assertNotIn("version:", text)

    def test_current_startup_uses_one_prompt_file_and_fixed_task_file(self):
        text = STARTUP.read_text(encoding="utf-8")
        for required in (
            "data/producer/tehtava.json",
            "inbox-haarasta",
            "run_id",
            "no-op-suorituksena",
            "atomisena commitina",
            "task_request.revision",
            "prompts/producer/current.txt",
            "INSTANCE_REPOSITORY",
            "varsinaiseen tutkimukseen ja raportointiin",
        ):
            self.assertIn(required, text)
        self.assertNotIn("producer_prompt", text)
        self.assertNotIn("version:", text)
        self.assertNotIn("mikknikk/aiheseuranta", text)
        self.assertNotIn("raportit-inbox", text)

    def test_producer_schedule_authority_and_end_report_contract(self):
        producer = PRODUCER.read_text(encoding="utf-8")
        startup = STARTUP.read_text(encoding="utf-8")
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")

        for prompt in (startup, bootstrap):
            self.assertIn("Älä muuta", prompt)
            self.assertTrue(any(term in prompt.lower() for term in ("aikataul", "ajast")))
            self.assertIn("kohdekeskustelua", prompt)

        # These are prompt-contract checks, not a simulation of ChatGPT's runtime.
        for required in (
            "No-op ei kerro ChatGPT-ajastuksen tai ulkoisen cronin tilasta",
            "Toimitusvirhe kertoo vain tämän ajon toimituksen epäonnistumisesta",
            "Epäselvä ajon jälkeinen automaatioilmoitus",
            "ilmoita tila tuntemattomaksi",
            "Älä väitä ChatGPT-ajastuksen tai ulkoisen cronin olevan aktiivinen",
            "Älä ehdota tai pyydä ajastuksen uudelleenaktivointia",
        ):
            self.assertIn(required, producer)

    def test_noop_delivery_failure_and_ambiguous_automation_are_distinct(self):
        producer = PRODUCER.read_text(encoding="utf-8")
        cases = {
            "no-op": ("no-op-suorituksena", "No-op ei kerro"),
            "delivery failure": ("toimitusvirhe", "Toimitusvirhe kertoo vain"),
            "ambiguous post-run automation": (
                "Epäselvä ajon jälkeinen automaatioilmoitus",
                "ilmoita tila tuntemattomaksi",
            ),
        }
        for case, phrases in cases.items():
            with self.subTest(case=case):
                for phrase in phrases:
                    self.assertIn(phrase, producer)

    def test_prompts_are_topic_independent(self):
        for path in (BOOTSTRAP, STARTUP, PRODUCER):
            text = path.read_text(encoding="utf-8").lower()
            for topic in ("taylor swift", "tolkien", "jäkälä", "euroviisut"):
                self.assertNotIn(topic, text)


if __name__ == "__main__":
    unittest.main()
