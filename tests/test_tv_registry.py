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

    def test_streaming_availability_merges_and_preserves_identity(self):
        delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor",
                    "streaming": [{
                        "program": {"title": "Muumit"}, "service": {"name": "Yle Areena"},
                        "available_from": "2027-01-02T18:00:00+02:00",
                        "available_until": "2027-02-02T18:00:00+02:00",
                        "observed_at": "2026-12-26T20:00:00+02:00",
                        "urls": {"program": "https://areena.yle.fi/example"},
                        "sources": [{"url": "https://areena.yle.fi/example"}]
                    }]}
        registry = merge(delivery, empty("muumit"), "muumit")
        self.assertEqual(len(registry["streaming"]), 1)
        item = next(iter(registry["streaming"].values()))
        streaming_id = item["streaming_id"]
        self.assertEqual(item["available_from"], "2027-01-02T16:00:00+00:00")
        self.assertEqual(item["available_until"], "2027-02-02T16:00:00+00:00")
        merge(delivery, registry, "muumit")
        self.assertEqual(len(registry["streaming"]), 1)
        self.assertEqual(next(iter(registry["streaming"].values()))["streaming_id"], streaming_id)

    def test_streaming_only_delivery_is_valid(self):
        delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor",
                    "streaming": [{"program": {"title": "Muumit"}, "service": {"name": "Ruutu"},
                                   "observed_at": "2026-12-26T20:00:00+02:00"}]}
        registry = merge(delivery, empty("muumit"), "muumit")
        self.assertEqual(registry["broadcasts"], {})
        self.assertEqual(len(registry["streaming"]), 1)

    def test_program_reference_ids_are_saved_and_later_enriched(self):
        delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor",
                    "broadcasts": [{"program": {"title": "Muumit", "year": 1990},
                                    "channel": {"name": "Yle TV1"},
                                    "observed_at": "2026-12-26T20:00:00+02:00",
                                    "status": "scheduled"}]}
        registry = merge(delivery, empty("muumit"), "muumit")
        self.assertEqual(len(registry["programs"]), 1)
        delivery["broadcasts"][0]["program"].update(tmdb_id=123, imdb_id="tt456")
        delivery["broadcasts"][0]["observed_at"] = "2026-12-26T21:00:00+02:00"
        merge(delivery, registry, "muumit")
        self.assertEqual(len(registry["programs"]), 1)
        program = next(iter(registry["programs"].values()))
        self.assertEqual(program["tmdb_id"], 123)
        self.assertEqual(program["imdb_id"], "tt456")

    def test_streaming_and_broadcast_resolve_to_same_program_identity(self):
        delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor",
                    "broadcasts": [{"program": {"title": "Muumit", "year": 1990},
                                    "channel": {"name": "Yle TV1"},
                                    "observed_at": "2026-12-26T20:00:00+02:00",
                                    "status": "scheduled"}]}
        registry = merge(delivery, empty("muumit"), "muumit")
        broadcast_pid = next(iter(registry["broadcasts"].values()))["program_id"]
        streaming_delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor",
                              "streaming": [{"program": {"title": "Muumit", "year": 1990, "tmdb_id": 123},
                                             "service": {"name": "Yle Areena"},
                                             "observed_at": "2026-12-26T21:00:00+02:00",
                                             "episode": "Jakso 1"}]}
        merge(streaming_delivery, registry, "muumit")
        self.assertEqual(len(registry["programs"]), 1)
        self.assertEqual(next(iter(registry["streaming"].values()))["program_id"], broadcast_pid)
        self.assertEqual(registry["programs"][broadcast_pid]["tmdb_id"], 123)
    def test_same_title_movie_and_series_remain_distinct(self):
        delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor",
                    "broadcasts": [
                        {"program": {"title": "Muumit", "year": 1990, "media_type": "movie"},
                         "channel": {"name": "Yle TV1"}, "observed_at": "2026-12-26T20:00:00+02:00", "status": "scheduled"},
                        {"program": {"title": "Muumit", "year": 1990, "media_type": "tv"},
                         "channel": {"name": "Yle TV2"}, "observed_at": "2026-12-26T20:00:00+02:00", "status": "scheduled"},
                    ]}
        registry = merge(delivery, empty("muumit"), "muumit")
        self.assertEqual(len(registry["programs"]), 2)
    def test_broadcasts_without_start_time_keep_distinct_source_ids(self):
        delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor",
                    "broadcasts": [
                        {"program": {"title": "Muumit"}, "channel": {"name": "Yle TV1"},
                         "source_id": "slot-a", "observed_at": "2026-12-26T20:00:00+02:00",
                         "status": "scheduled"},
                        {"program": {"title": "Muumit"}, "channel": {"name": "Yle TV1"},
                         "source_id": "slot-b", "observed_at": "2026-12-26T20:00:00+02:00",
                         "status": "scheduled"},
                    ]}
        registry = merge(delivery, empty("muumit"), "muumit")
        self.assertEqual(len(registry["broadcasts"]), 2)
        ids = {row["broadcast_id"] for row in registry["broadcasts"].values()}
        self.assertEqual(len(ids), 2)

    def test_streaming_entries_without_url_keep_distinct_availability_windows(self):
        delivery = {"schema_version": "1.0", "topic_id": "muumit", "task_type_id": "tv-monitor",
                    "streaming": [
                        {"program": {"title": "Muumit"}, "service": {"name": "Yle Areena"},
                         "available_from": "2027-01-01T00:00:00+02:00",
                         "available_until": "2027-01-31T00:00:00+02:00",
                         "observed_at": "2026-12-26T20:00:00+02:00"},
                        {"program": {"title": "Muumit"}, "service": {"name": "Yle Areena"},
                         "available_from": "2027-02-01T00:00:00+02:00",
                         "available_until": "2027-02-28T00:00:00+02:00",
                         "observed_at": "2026-12-26T20:00:00+02:00"},
                    ]}
        registry = merge(delivery, empty("muumit"), "muumit")
        self.assertEqual(len(registry["streaming"]), 2)
        ids = {row["streaming_id"] for row in registry["streaming"].values()}
        self.assertEqual(len(ids), 2)

    def test_wrong_topic_rejected(self):
        with self.assertRaises(ValueError):
            merge({"schema_version": "1.0", "topic_id": "other", "task_type_id": "tv-monitor", "broadcasts": []}, empty("muumit"), "muumit")


if __name__ == "__main__":
    unittest.main()
