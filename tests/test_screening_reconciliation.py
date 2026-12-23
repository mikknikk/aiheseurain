import copy
import unittest
from scripts.update_screening_registry import merge


class ScreeningReconciliationTest(unittest.TestCase):
    def setUp(self):
        self.topic = "test"
        self.row = {
            "screening_id": None, "film": {"title": "Film"},
            "venue": {"name": "Cinema", "municipality": "Helsinki"},
            "starts_at": "2030-01-03T18:00:00+02:00",
            "observed_at": "2030-01-01T10:00:00+02:00",
            "status": "scheduled", "sources": [], "urls": {}
        }
        self.delivery = {"schema_version": "1.0", "topic_id": self.topic,
                         "task_type_id": "screening-monitor", "screenings": [self.row]}
        self.registry = merge(self.delivery, {"schema_version": "2.0", "topic_id": self.topic,
            "films": {}, "venues": {}, "halls": {}, "screenings": {}}, self.topic)
        self.record = next(iter(self.registry["screenings"].values()))
        self.ident = self.record["screening_id"]

    def missing(self):
        return {"screening_id": self.ident, "checked_at": "2030-01-02T10:00:00+02:00",
                "all_sources_checked": True, "checked_sources": ["https://example.com/programme"]}

    def test_missing_and_restore(self):
        delivery = dict(self.delivery, screenings=[], missing_screenings=[self.missing()])
        self.registry = merge(delivery, self.registry, self.topic)
        self.record = next(iter(self.registry["screenings"].values()))
        self.assertEqual(self.record["status"], "unconfirmed")
        self.assertEqual(self.record["screening_id"], self.ident)
        self.registry = merge(self.delivery, self.registry, self.topic)
        self.assertEqual(next(iter(self.registry["screenings"].values()))["status"], "unconfirmed")
        newer = dict(self.row, observed_at="2030-01-02T12:00:00+02:00")
        self.registry = merge(dict(self.delivery, screenings=[newer]), self.registry, self.topic)
        record = next(iter(self.registry["screenings"].values()))
        self.assertEqual(record["status"], "scheduled")
        self.assertEqual(record["screening_id"], self.ident)
        self.assertNotIn("missing_since", record)

    def test_incomplete_check_rejected(self):
        entry = dict(self.missing(), all_sources_checked=False)
        with self.assertRaises(ValueError):
            merge(dict(self.delivery, screenings=[], missing_screenings=[entry]), self.registry, self.topic)

    def test_omission_does_not_hide(self):
        self.registry = merge(dict(self.delivery, screenings=[]), self.registry, self.topic)
        self.assertEqual(next(iter(self.registry["screenings"].values()))["status"], "scheduled")


if __name__ == "__main__":
    unittest.main()
