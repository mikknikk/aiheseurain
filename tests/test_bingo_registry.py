import unittest

from scripts.update_bingo_registry import empty, update


class BingoRegistryTests(unittest.TestCase):
    def setUp(self):
        self.task = {
            "topic_id": "tulevaisuus",
            "task_type_id": "bingo-monitor",
            "profiles": ["tulevaisuusbingo-2027"],
        }
        self.delivery = {
            "schema_version": "1.0",
            "topic_id": "tulevaisuus",
            "task_type_id": "bingo-monitor",
            "profile_id": "tulevaisuusbingo-2027",
            "generated_at": "2027-01-01T12:00:00+02:00",
            "period_start": None,
            "period_end": "2027-01-01T12:00:00+02:00",
            "events": [{
                "event_id": "example",
                "statement": "Esimerkkiennuste",
                "status": "open",
                "assessment": "Ei vielä toteutunut.",
                "occurred_at": None,
                "confirmed_at": None,
                "observed_at": "2027-01-01T12:00:00+02:00",
                "sources": [],
                "notes": None,
            }],
        }

    def test_creates_monitor_section(self):
        result = update(self.delivery, self.task, empty("tulevaisuus"))
        monitor = result["monitors"]["tulevaisuus_bingo-monitor_tulevaisuusbingo-2027"]
        self.assertEqual(monitor["profile_id"], "tulevaisuusbingo-2027")
        self.assertEqual(monitor["events"][0]["event_id"], "example")

    def test_preserves_other_monitors(self):
        registry = empty("tulevaisuus")
        registry["monitors"]["tulevaisuus_bingo-monitor_tulevaisuusbingo-2028"] = {
            "profile_id": "tulevaisuusbingo-2028", "events": []
        }
        result = update(self.delivery, self.task, registry)
        self.assertIn("tulevaisuus_bingo-monitor_tulevaisuusbingo-2028", result["monitors"])

    def test_rejects_duplicate_event_ids(self):
        self.delivery["events"].append(dict(self.delivery["events"][0]))
        with self.assertRaises(ValueError):
            update(self.delivery, self.task, empty("tulevaisuus"))


if __name__ == "__main__":
    unittest.main()
