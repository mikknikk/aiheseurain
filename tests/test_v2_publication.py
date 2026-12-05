"""V2-julkaisukerroksen ja tyypitettyjen artefaktien testit."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.v2_receiver import receive_delivery
from scripts.publication_adapters.html import HtmlPublicationAdapter
from scripts.v2_publication import ArtifactInput
from scripts.v2_publication import ArtifactInput
from scripts.publication_adapters.rss import RssPublicationAdapter
from scripts.v2_publication import (
    AdapterRegistry,
    PublicationError,
    PublicationPayload,
    prepare_publications,
)


class FakeAdapter:
    def prepare(self, *, publication_id, request, target, artifacts, existing_content=None):
        artifact = next(iter(artifacts.values()))
        assert not {"path", "repository", "sha256", "size_bytes"}.intersection(artifact.manifest)
        return PublicationPayload(
            path=f"publications/{publication_id}/index.html",
            content=b"<html><body>Approved publication</body></html>",
            media_type="text/html",
        )


class V2PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas = Path(__file__).resolve().parents[1] / "schemas"

    def load(self, name):
        return json.loads((self.schemas / "examples" / name).read_text(encoding="utf-8"))

    def fixture(self, root: Path):
        delivery = self.load("delivery-tracking-v2-example.json")
        delivery["publication_requests"][0]["target_id"] = "html-public"
        task = self.load("task-tracking-v2-example.json")
        run = self.load("run-tracking-v2-example.json")
        task["run_id"] = delivery["run_id"]
        task["instance_revision"] = run["instance_revision"]
        task["resolved_config"]["publication_targets"] = [
            {"id": "html-public", "format": "html", "enabled": True, "settings": {"language": "fi"}},
            {
                "id": "rss-public",
                "format": "rss",
                "enabled": True,
                "settings": {
                    "topic_id": "example-topic-v2",
                    "task_type_id": "research",
                    "title": "Example topic",
                    "description": "Example feed for the V2 contract.",
                    "language": "fi",
                },
            },
        ]
        task["resolved_config"]["artifact_schemas"] = {
            "structured_dataset": {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "type": "object",
                "required": ["records"],
                "properties": {
                    "records": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["title"],
                            "properties": {"title": {"type": "string"}},
                            "additionalProperties": False,
                        },
                    }
                },
                "additionalProperties": False,
            }
        }
        run["task_request"]["revision"] = run["instance_revision"]
        run["task_lifecycle"] = "running"
        run["receiver_status"] = "pending"
        run["producer_status"] = "running"
        run["validation"] = {"status": "not_run", "checks": [], "errors": []}
        run["deliveries"] = []
        run["artifacts"] = []
        run["publications"] = []
        run["last_event_sequence"] = 0
        run.pop("accepted_delivery_id", None)
        run.pop("completed_at", None)
        run.pop("outcome", None)
        run.pop("retry_state", None)
        for artifact in delivery["artifacts"]:
            target = root / artifact["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            data = (b'{"records":[{"title":"Example"}]}'
                    if artifact["media_type"] == "application/json"
                    else b"<p>Example report</p>")
            target.write_bytes(data)
            artifact["size_bytes"] = len(data)
            artifact["sha256"] = hashlib.sha256(data).hexdigest()
        metadata = root / "deliveries" / delivery["delivery_id"] / "delivery.json"
        metadata.parent.mkdir(parents=True, exist_ok=True)
        metadata.write_text(json.dumps(delivery), encoding="utf-8")
        received = receive_delivery(
            delivery, task, run,
            delivery_path=f"deliveries/{delivery['delivery_id']}/delivery.json",
            delivery_revision="b" * 40,
            instance_root=root,
            received_at="2026-12-02T10:00:00+02:00",
        )
        self.assertEqual(received["status"], "accepted")
        return delivery, task, received["run"], received["events"]

    def registry(self):
        registry = AdapterRegistry()
        registry.register("html", FakeAdapter())
        registry.register("rss", FakeAdapter())
        return registry

    def test_multiple_html_publications_to_one_target_keep_separate_paths(self):
        class PathScopedAdapter:
            def __init__(self):
                self.seen_existing = []

            def prepare(self, *, publication_id, request, target, artifacts, existing_content=None):
                self.seen_existing.append(existing_content)
                return PublicationPayload(
                    path=f"publications/{publication_id}/index.html",
                    content=request["publication_request_id"].encode("utf-8"),
                    media_type="text/html",
                )

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"].append({
                "publication_request_id": "publish-findings-dataset",
                "target_id": "html-public",
                "artifact_ids": ["findings-data"],
            })
            adapter = PathScopedAdapter()
            registry = AdapterRegistry()
            registry.register("html", adapter)
            result = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            self.assertEqual(adapter.seen_existing, [None, None])
            self.assertNotEqual(result["plans"][0].payload.path, result["plans"][1].payload.path)

    def test_html_retry_receives_existing_content_by_publication_id(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            registry = AdapterRegistry()
            registry.register("html", HtmlPublicationAdapter())
            first = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            publication_id = first["plans"][0].publication_id
            retry = prepare_publications(
                delivery,
                task,
                first["run"],
                root,
                registry,
                prior_events=events + first["events"],
                existing_content_by_publication={
                    publication_id: first["plans"][0].payload.content
                },
            )
            self.assertTrue(retry["plans"][0].is_retry)
            self.assertEqual(
                retry["plans"][0].payload.content,
                first["plans"][0].payload.content,
            )

    def test_html_retry_keeps_topic_task_publication_hierarchy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            registry = AdapterRegistry()
            registry.register("html", HtmlPublicationAdapter())
            first = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            publication_id = first["plans"][0].publication_id
            expected_path = f"publications/example-topic-v2/research/{publication_id}/index.html"
            self.assertEqual(first["plans"][0].payload.path, expected_path)
            retry = prepare_publications(
                delivery,
                task,
                first["run"],
                root,
                registry,
                prior_events=events + first["events"],
                existing_content_by_publication={
                    publication_id: first["plans"][0].payload.content
                },
            )
            self.assertTrue(retry["plans"][0].is_retry)
            self.assertEqual(retry["plans"][0].payload.path, expected_path)

    def test_multiple_publication_requests_to_same_target_are_accumulated(self):
        class AccumulatingAdapter:
            accumulates_existing_content = True

            def __init__(self):
                self.seen_existing = []

            def prepare(self, *, publication_id, request, target, artifacts, existing_content=None):
                self.seen_existing.append(existing_content)
                content = (existing_content or b"") + request["publication_request_id"].encode("utf-8")
                return PublicationPayload(
                    path="feeds/example-topic-v2/research.xml",
                    content=content,
                    media_type="application/rss+xml",
                )

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"][0]["target_id"] = "rss-public"
            delivery["publication_requests"].append({
                "publication_request_id": "publish-findings-dataset",
                "target_id": "rss-public",
                "artifact_ids": ["findings-data"],
            })
            adapter = AccumulatingAdapter()
            registry = AdapterRegistry()
            registry.register("rss", adapter)
            result = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            self.assertEqual(adapter.seen_existing, [None, b"publish-tracking-report"])
            self.assertEqual(
                result["plans"][1].payload.content,
                b"publish-tracking-reportpublish-findings-dataset",
            )

    def test_published_rss_retry_preserves_legacy_digest_after_algorithm_upgrade(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"][0]["target_id"] = "rss-public"
            registry = AdapterRegistry()
            registry.register("rss", RssPublicationAdapter())
            first = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            publication_id = first["plans"][0].publication_id
            first["run"]["publications"][0]["status"] = "published"
            legacy_digest = "a" * 64
            history = events + first["events"]
            history[-1]["details"]["content_digest"] = legacy_digest
            retry = prepare_publications(
                delivery, task, first["run"], root, registry,
                prior_events=history,
                existing_content_by_target={
                    "rss-public": first["plans"][0].payload.content
                },
            )
            self.assertEqual(retry["events"], [])
            self.assertEqual(retry["plans"][0].publication_id, publication_id)
            self.assertEqual(retry["plans"][0].content_digest, legacy_digest)
            self.assertTrue(retry["plans"][0].already_published)

    def test_published_rss_retry_rejects_digest_upgrade_without_matching_guid(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"][0]["target_id"] = "rss-public"
            registry = AdapterRegistry()
            registry.register("rss", RssPublicationAdapter())
            first = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            first["run"]["publications"][0]["status"] = "published"
            history = events + first["events"]
            history[-1]["details"]["content_digest"] = "a" * 64
            with self.assertRaisesRegex(PublicationError, "publication_payload_conflict"):
                prepare_publications(
                    delivery, task, first["run"], root, registry,
                    prior_events=history,
                    existing_content_by_target={"rss-public": b'<?xml version="1.0"?><rss version="2.0"><channel><title>Example topic</title><description>Example feed for the V2 contract.</description><language>fi</language></channel></rss>'},
                )

    def test_rss_adapter_publishes_through_generic_layer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"][0]["target_id"] = "rss-public"
            registry = AdapterRegistry()
            registry.register("rss", RssPublicationAdapter())
            result = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            plan = result["plans"][0]
            root_xml = __import__("xml.etree.ElementTree", fromlist=["ElementTree"]).fromstring(
                plan.payload.content
            )
            item = root_xml.find("./channel/item")
            self.assertEqual(plan.format, "rss")
            self.assertEqual(plan.payload.media_type, "application/rss+xml")
            self.assertEqual(plan.payload.path, "feeds/example-topic-v2/research.xml")
            self.assertEqual(item.find("guid").text, plan.publication_id)
            self.assertIsNone(item.find("link"))

    def test_html_adapter_receives_cross_run_correction_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["supersedes_delivery_id"] = "223e4567-e89b-42d3-a456-426614174000"
            registry = AdapterRegistry()
            registry.register("html", HtmlPublicationAdapter())
            result = prepare_publications(
                delivery,
                task,
                run,
                root,
                registry,
                prior_events=events,
                superseded_publications_by_delivery={
                    "223e4567-e89b-42d3-a456-426614174000": {
                        "html-public": "323e4567-e89b-42d3-a456-426614174000"
                    }
                },
            )
            document = result["plans"][0].payload.content.decode("utf-8")
            self.assertIn(
                'name="aiheseurain:supersedes-publication-id" content="323e4567-e89b-42d3-a456-426614174000"',
                document,
            )

    def test_html_publication_path_is_readable_date_scoped_and_unique(self):
        publication_id = "63c898ec-5626-4c99-9f15-af5bc67245c8"
        artifact = ArtifactInput(
            manifest={
                "media_type": "text/html",
                "title": "Jäkälien käyttö ravintona ja ravintoaineiden lähteenä",
                "created_at": "2026-12-02T20:43:58+02:00",
            },
            content=b"<p>Raportin sisalto.</p>",
        )
        payload = HtmlPublicationAdapter().prepare(
            publication_id=publication_id,
            request={"topic_id": "jakalat", "task_type": "research"},
            target={"settings": {"language": "fi"}},
            artifacts={"lichen-report": artifact},
        )
        self.assertEqual(
            payload.path,
            f"publications/jakalat/research/{publication_id}/index.html",
        )
        other = HtmlPublicationAdapter().prepare(
            publication_id="73c898ec-5626-4c99-9f15-af5bc67245c8",
            request={"topic_id": "jakalat", "task_type": "research"},
            target={"settings": {"language": "fi"}},
            artifacts={"lichen-report": artifact},
        )
        self.assertNotEqual(payload.path, other.path)

    def test_html_publication_path_is_readable_date_scoped_and_unique(self):
        publication_id = "63c898ec-5626-4c99-9f15-af5bc67245c8"
        artifact = ArtifactInput(
            manifest={
                "media_type": "text/html",
                "title": "Jäkälien käyttö ravintona ja ravintoaineiden lähteenä",
                "created_at": "2026-12-02T20:43:58+02:00",
            },
            content=b"<p>Raportin sisalto.</p>",
        )
        payload = HtmlPublicationAdapter().prepare(
            publication_id=publication_id,
            request={"topic_id": "jakalat", "task_type": "research"},
            target={"settings": {"language": "fi"}},
            artifacts={"lichen-report": artifact},
        )
        self.assertEqual(
            payload.path,
            f"publications/jakalat/research/{publication_id}/index.html",
        )
        other = HtmlPublicationAdapter().prepare(
            publication_id="73c898ec-5626-4c99-9f15-af5bc67245c8",
            request={"topic_id": "jakalat", "task_type": "research"},
            target={"settings": {"language": "fi"}},
            artifacts={"lichen-report": artifact},
        )
        self.assertNotEqual(payload.path, other.path)

    def test_html_adapter_publishes_without_any_rss_dependency(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            registry = AdapterRegistry()
            registry.register("html", HtmlPublicationAdapter())
            result = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            plan = result["plans"][0]
            document = plan.payload.content.decode("utf-8")
            self.assertEqual(plan.format, "html")
            self.assertEqual(plan.payload.media_type, "text/html")
            self.assertTrue(plan.payload.path.endswith("/index.html"))
            self.assertIn("<h1>", document)
            self.assertNotIn("<rss", document.lower())
            self.assertNotIn("<item", document.lower())

    def test_routes_multiple_requests_and_reuses_one_artifact(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"].append({
                "publication_request_id": "publish-rss-copy",
                "target_id": "rss-public",
                "artifact_ids": ["research-report"],
            })
            result = prepare_publications(
                delivery, task, run, root, self.registry(),
                prior_events=events,
                occurred_at="2026-12-02T10:01:00+02:00",
            )
            self.assertEqual(len(result["plans"]), 2)
            self.assertEqual(len(result["events"]), 2)
            self.assertEqual(len(result["run"]["publications"]), 2)
            self.assertEqual(
                {plan.format for plan in result["plans"]},
                {"html", "rss"},
            )
            self.assertEqual(
                result["plans"][0].content_digest,
                hashlib.sha256(result["plans"][0].payload.content).hexdigest(),
            )
            self.assertEqual(result["run"]["last_event_sequence"], run["last_event_sequence"] + 2)

    def test_rss_aggregate_can_rebase_without_changing_publication_identity(self):
        class RebaseAdapter:
            accumulates_existing_content = True

            def prepare(self, *, publication_id, request, target, artifacts, existing_content=None):
                item = f"<item><guid>{publication_id}</guid><title>Stable item</title></item>".encode()
                content = (existing_content or b"<rss><channel>") + item + b"</channel></rss>"
                return PublicationPayload(
                    path="feeds/example.xml",
                    content=content,
                    media_type="application/rss+xml",
                    content_digest=hashlib.sha256(item).hexdigest(),
                )

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"][0]["target_id"] = "rss-public"
            registry = AdapterRegistry()
            registry.register("rss", RebaseAdapter())
            first = prepare_publications(
                delivery, task, run, root, registry, prior_events=events,
            )
            second = prepare_publications(
                delivery, task, first["run"], root, registry,
                prior_events=events + first["events"],
                existing_content_by_target={"rss-public": b"<rss><channel><item>Concurrent</item>"},
            )
            self.assertEqual(second["events"], [])
            self.assertEqual(second["plans"][0].publication_id, first["plans"][0].publication_id)
            self.assertEqual(second["plans"][0].content_digest, first["plans"][0].content_digest)
            self.assertNotEqual(second["plans"][0].payload_digest, first["plans"][0].payload_digest)

    def test_same_delivery_target_and_artifact_set_cannot_be_published_twice(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            first = prepare_publications(
                delivery, task, run, root, self.registry(), prior_events=events,
            )
            delivery["publication_requests"].append({
                "publication_request_id": "publish-tracking-report-again",
                "target_id": "html-public",
                "artifact_ids": ["research-report"],
            })
            with self.assertRaisesRegex(PublicationError, "duplicate_delivery_publication"):
                prepare_publications(
                    delivery, task, first["run"], root, self.registry(),
                    prior_events=events + first["events"],
                )

    def test_uses_producer_supplied_publication_id_and_reuses_it_on_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["schema_version"] = "2.2.0"
            delivery["publication_requests"][0]["publication_id"] = "jakalien-kaytto-ravintona"
            first = prepare_publications(
                delivery, task, run, root, self.registry(), prior_events=events,
            )
            self.assertEqual(first["plans"][0].publication_id, "jakalien-kaytto-ravintona")
            retry = prepare_publications(
                delivery, task, first["run"], root, self.registry(),
                prior_events=events + first["events"],
            )
            self.assertEqual(retry["plans"][0].publication_id, "jakalien-kaytto-ravintona")
            self.assertTrue(retry["plans"][0].is_retry)

    def test_retry_reuses_publication_id_and_does_not_duplicate_intent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            first = prepare_publications(
                delivery, task, run, root, self.registry(),
                prior_events=events,
                occurred_at="2026-12-02T10:01:00+02:00",
            )
            retry = prepare_publications(
                delivery, task, first["run"], root, self.registry(),
                prior_events=events + first["events"],
                occurred_at="2026-12-02T10:02:00+02:00",
            )
            self.assertEqual(retry["events"], [])
            self.assertEqual(retry["plans"][0].publication_id, first["plans"][0].publication_id)
            self.assertTrue(retry["plans"][0].is_retry)

    def test_json_artifact_requires_and_obeys_typed_schema(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            artifact = next(item for item in delivery["artifacts"] if item["media_type"] == "application/json")
            delivery["publication_requests"][0]["artifact_ids"] = [artifact["artifact_id"]]
            path = root / artifact["path"]
            bad = b'{"records":[{"title":42}]}'
            path.write_bytes(bad)
            artifact["size_bytes"] = len(bad)
            artifact["sha256"] = hashlib.sha256(bad).hexdigest()
            with self.assertRaisesRegex(PublicationError, "json_artifact_schema_validation_failed"):
                prepare_publications(delivery, task, run, root, self.registry(), prior_events=events)

    def test_missing_json_schema_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            json_artifact = next(
                item for item in delivery["artifacts"]
                if item["media_type"] == "application/json"
            )
            delivery["publication_requests"][0]["artifact_ids"] = [json_artifact["artifact_id"]]
            task["resolved_config"]["artifact_schemas"] = {}
            with self.assertRaisesRegex(PublicationError, "artifact_schema_missing_or_invalid"):
                prepare_publications(delivery, task, run, root, self.registry(), prior_events=events)

    def test_unrequested_json_evidence_without_task_schema_does_not_block_html_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            task["resolved_config"].pop("artifact_schemas", None)
            result = prepare_publications(
                delivery, task, run, root, self.registry(), prior_events=events,
            )
            self.assertEqual(len(result["plans"]), 1)
            self.assertEqual(result["plans"][0].format, "html")
            self.assertEqual(result["plans"][0].artifact_ids, ("research-report",))

    def test_unknown_target_disabled_target_and_unknown_adapter_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"][0]["target_id"] = "missing"
            with self.assertRaisesRegex(PublicationError, "unknown_publication_target"):
                prepare_publications(delivery, task, run, root, self.registry(), prior_events=events)
            delivery["publication_requests"][0]["target_id"] = "html-public"
            task["resolved_config"]["publication_targets"][0]["enabled"] = False
            with self.assertRaisesRegex(PublicationError, "publication_target_disabled"):
                prepare_publications(delivery, task, run, root, self.registry(), prior_events=events)
            task["resolved_config"]["publication_targets"][0]["enabled"] = True
            task["resolved_config"]["publication_targets"][0]["format"] = "unknown"
            with self.assertRaisesRegex(PublicationError, "unknown_publication_adapter"):
                prepare_publications(delivery, task, run, root, self.registry(), prior_events=events)

    def test_unknown_artifact_schema_version_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            json_artifact = next(
                item for item in delivery["artifacts"]
                if item["media_type"] == "application/json"
            )
            delivery["publication_requests"][0]["artifact_ids"] = [json_artifact["artifact_id"]]
            task["resolved_config"]["artifact_schemas"]["structured_dataset"]["$schema"] = (
                "https://json-schema.org/draft/07/schema#"
            )
            with self.assertRaisesRegex(PublicationError, "unsupported_artifact_schema_version"):
                prepare_publications(delivery, task, run, root, self.registry(), prior_events=events)

    def test_json_artifacts_are_validated_but_not_public_without_explicit_request(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"] = []
            result = prepare_publications(
                delivery, task, run, root, self.registry(), prior_events=events,
            )
            self.assertEqual(result["plans"], [])
            self.assertEqual(result["events"], [])
            self.assertEqual(result["run"]["publications"], [])

    def test_missing_requested_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            delivery["publication_requests"][0]["artifact_ids"] = ["missing-artifact"]
            with self.assertRaisesRegex(PublicationError, "publication_artifact_missing"):
                prepare_publications(delivery, task, run, root, self.registry(), prior_events=events)

    def test_target_settings_cannot_export_credentials(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            task["resolved_config"]["publication_targets"][0]["settings"] = {
                "api_key": "ghp_abcdefghijklmnopqrstuvwxyz0123456789"
            }
            with self.assertRaisesRegex(PublicationError, "publication_target_secret_detected"):
                prepare_publications(delivery, task, run, root, self.registry(), prior_events=events)

    def test_public_payload_secret_and_unsafe_path_are_rejected(self):
        class UnsafeAdapter:
            def __init__(self, path, content):
                self.path = path
                self.content = content

            def prepare(self, **kwargs):
                return PublicationPayload(self.path, self.content, "text/html")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            delivery, task, run, events = self.fixture(root)
            registry = AdapterRegistry()
            registry.register("html", UnsafeAdapter("publications/x/index.html", b"ghp_abcdefghijklmnopqrstuvwxyz0123456789"))
            with self.assertRaisesRegex(PublicationError, "public_content_security_block"):
                prepare_publications(delivery, task, run, root, registry, prior_events=events)
            registry = AdapterRegistry()
            registry.register("html", UnsafeAdapter("../private.txt", b"safe"))
            with self.assertRaisesRegex(PublicationError, "unsafe_publication_path"):
                prepare_publications(delivery, task, run, root, registry, prior_events=events)


if __name__ == "__main__":
    unittest.main()
