"""Yhden JSON-tiedoston inbox-toimituksen sopimustestit."""

from __future__ import annotations

import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.delivery_envelope import (
    DeliveryEnvelopeError,
    create_delivery_envelope,
    unpack_delivery_envelope,
    verify_delivery_envelope,
    validate_json_syntax,
)


class DeliveryEnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.delivery_id = "123e4567-e89b-42d3-a456-426614174000"
        self.root = Path(tempfile.mkdtemp())
        self.package = self.root / "deliveries" / self.delivery_id
        self.package.mkdir(parents=True)
        self.artifact = b'<item><title>Esimerkki</title></item>'
        self.delivery = {
            "schema_version": "2.3.0",
            "task_class": "tracking",
            "run_id": "run-1",
            "delivery_id": self.delivery_id,
            "software_revision": "a" * 40,
            "instance_revision": "b" * 40,
            "producer": {"id": "chatgpt"},
            "result": {
                "started_at": "2026-12-05T10:00:00+02:00",
                "completed_at": "2026-12-05T10:01:00+02:00",
                "summary": "Esimerkkitoimitus",
            },
            "task_ref": {
                "tracking_id": "123e4567-e89b-42d3-a456-426614174001",
                "topic_id": "muumit",
                "task_type": "news-report",
            },
            "class_result": {
                "result_status": "success",
                "period": {
                    "from": "2026-12-04T00:00:00+02:00",
                    "to": "2026-12-05T10:00:00+02:00",
                },
                "source_checks": [],
                "observations": [],
            },
            "artifacts": [{
                "artifact_id": "rss-item",
                "artifact_type": "rss_item",
                "media_type": "application/xml",
                "repository": "instance",
                "path": f"deliveries/{self.delivery_id}/artifacts/item.xml",
                "sha256": hashlib.sha256(self.artifact).hexdigest(),
                "size_bytes": len(self.artifact),
            }],
            "publication_requests": [],
            "quality_checks": [],
        }

    def test_round_trip_keeps_xml_artifact_bytes_exact(self):
        envelope = create_delivery_envelope(self.delivery, {"rss-item": self.artifact})
        self.assertEqual(envelope["envelope_version"], "1.0")
        self.assertEqual(
            base64.b64decode(envelope["artifacts"][0]["content_base64"]),
            self.artifact,
        )
        envelope_path = self.root / "delivery.json"
        envelope_path.write_text(json.dumps(envelope), encoding="utf-8")
        metadata_path = f"deliveries/{self.delivery_id}/delivery.json"
        (self.package / "delivery.json").write_text(
            json.dumps(envelope), encoding="utf-8"
        )

        unpack_delivery_envelope(self.root, metadata_path)

        restored = json.loads((self.package / "delivery.json").read_text(encoding="utf-8"))
        self.assertEqual(restored, self.delivery)
        restored_artifact = self.root / self.delivery["artifacts"][0]["path"]
        self.assertEqual(restored_artifact.read_bytes(), self.artifact)

    def test_local_json_syntax_validation_accepts_valid_envelope_file(self):
        envelope = create_delivery_envelope(self.delivery, {"rss-item": self.artifact})
        path = self.root / "valid-envelope.json"
        path.write_text(json.dumps(envelope), encoding="utf-8")
        validate_json_syntax(path)

    def test_local_json_syntax_validation_rejects_malformed_file(self):
        path = self.root / "malformed-envelope.json"
        path.write_text('{"envelope_version":"1.0"}}', encoding="utf-8")
        with self.assertRaisesRegex(DeliveryEnvelopeError, "generated_delivery_envelope_invalid_json"):
            validate_json_syntax(path)

    def test_creation_does_not_validate_integrity_metadata(self):
        delivery = json.loads(json.dumps(self.delivery))
        delivery["artifacts"][0]["size_bytes"] += 6
        delivery["artifacts"][0]["sha256"] = "0" * 64

        envelope = create_delivery_envelope(delivery, {"rss-item": self.artifact})

        # Tuottaja muodostaa kääreen; vastaanottajan tarkistus hylkää ristiriidan.
        with self.assertRaises(DeliveryEnvelopeError):
            verify_delivery_envelope(envelope)

    def test_verifies_serialized_envelope_payload_size_and_digest(self):
        envelope = create_delivery_envelope(self.delivery, {"rss-item": self.artifact})
        decoded = verify_delivery_envelope(json.loads(json.dumps(envelope)))
        self.assertEqual(decoded, {"rss-item": self.artifact})

    def test_rejects_truncated_base64_payload_even_when_json_is_valid(self):
        envelope = create_delivery_envelope(self.delivery, {"rss-item": self.artifact})
        original = base64.b64decode(envelope["artifacts"][0]["content_base64"])
        # Kuuden tavun katoaminen vastaa havaittua tuotantovirhettä.
        truncated = original[:-6]
        envelope["artifacts"][0]["content_base64"] = base64.b64encode(truncated).decode("ascii")

        with self.assertRaisesRegex(DeliveryEnvelopeError, "artifact_size_mismatch:rss-item"):
            verify_delivery_envelope(envelope)

    def test_rejects_base64_payload_with_matching_size_but_wrong_digest(self):
        envelope = create_delivery_envelope(self.delivery, {"rss-item": self.artifact})
        changed = bytearray(self.artifact)
        changed[0] ^= 1
        envelope["artifacts"][0]["content_base64"] = base64.b64encode(changed).decode("ascii")

        with self.assertRaisesRegex(DeliveryEnvelopeError, "artifact_sha256_mismatch:rss-item"):
            verify_delivery_envelope(envelope)

    def test_rejects_artifact_digest_mismatch_without_writing_files(self):
        envelope = create_delivery_envelope(self.delivery, {"rss-item": self.artifact})
        envelope["artifacts"][0]["content_base64"] = base64.b64encode(b"tampered").decode()
        (self.package / "delivery.json").write_text(json.dumps(envelope), encoding="utf-8")

        with self.assertRaises(DeliveryEnvelopeError):
            unpack_delivery_envelope(self.root, f"deliveries/{self.delivery_id}/delivery.json")

        self.assertFalse((self.package / "artifacts").exists())

    def test_rejects_missing_or_duplicate_artifact_payloads(self):
        envelope = create_delivery_envelope(self.delivery, {"rss-item": self.artifact})
        envelope["artifacts"].append(dict(envelope["artifacts"][0]))
        (self.package / "delivery.json").write_text(json.dumps(envelope), encoding="utf-8")
        with self.assertRaises(DeliveryEnvelopeError):
            unpack_delivery_envelope(self.root, f"deliveries/{self.delivery_id}/delivery.json")

    def test_rejects_path_outside_delivery_package(self):
        delivery = json.loads(json.dumps(self.delivery))
        delivery["artifacts"][0]["path"] = "elsewhere/item.xml"
        envelope = create_delivery_envelope(delivery, {"rss-item": self.artifact})
        (self.package / "delivery.json").write_text(json.dumps(envelope), encoding="utf-8")
        with self.assertRaises(DeliveryEnvelopeError):
            unpack_delivery_envelope(self.root, f"deliveries/{self.delivery_id}/delivery.json")


if __name__ == "__main__":
    unittest.main()
