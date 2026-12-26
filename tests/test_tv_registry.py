import unittest
from scripts.update_tv_registry import empty, merge


class TVRegistryTest(unittest.TestCase):
    def test_repeat_and_distinct_slots(self):
        row = {"program": {"title": "Muumit"}, "channel": {"name": "Yle TV1"},
               "starts_at": "2027-01-02T18:00:00+02:00", "observed_at": "2026-12-26T20:00:00+02:00",
               "status": "scheduled"}
        delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor", "broadcasts": [row]}
        registry = merge(delivery, empty("muumit"), "muumit")
        first = next(iter(registry["broadcasts"].values()))["broadcast_id"]
        merge(delivery, registry, "muumit")
        self.assertEqual(len(registry["broadcasts"]), 1)
        self.assertEqual(next(iter(registry["broadcasts"].values()))["broadcast_id"], first)
        delivery["broadcasts"] = [dict(row, starts_at="2027-01-03T18:00:00+02:00")]
        merge(delivery, registry, "muumit")
        self.assertEqual(len(registry["broadcasts"]), 2)

    def test_wrong_topic_rejected(self):
        with self.assertRaises(ValueError):
            merge({"schema_version": "1.0", "topic_id": "other", "task_type_id": "tv-monitor", "broadcasts": []}, empty("muumit"), "muumit")


if __name__ == "__main__":
    unittest.main()
