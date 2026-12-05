"""Versionoidun yhden tiedoston inbox-toimituskääreen käsittely."""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any
import sys


class DeliveryEnvelopeError(ValueError):
    """Toimituskääre ei vastaa sopimusta tai sen sisältöä."""


def _safe_file(root: Path, relative: str) -> Path:
    if (
        not isinstance(relative, str)
        or not relative
        or relative.startswith("/")
        or ".." in Path(relative).parts
        or "." in Path(relative).parts
    ):
        raise DeliveryEnvelopeError("invalid_delivery_path")
    candidate = root / relative
    try:
        resolved = candidate.resolve(strict=False)
        resolved.relative_to(root.resolve(strict=True))
    except (OSError, ValueError) as error:
        raise DeliveryEnvelopeError("delivery_path_outside_inbox") from error
    if candidate.is_symlink():
        raise DeliveryEnvelopeError("delivery_symlink_not_allowed")
    return candidate


def create_delivery_envelope(
    delivery: dict[str, Any], artifact_contents: dict[str, bytes]
) -> dict[str, Any]:
    """Muodosta siirtokääre; tarkista payloadin tavut toimitusmetatietoa vasten."""
    if not isinstance(delivery, dict):
        raise DeliveryEnvelopeError("delivery_must_be_object")
    artifacts = delivery.get("artifacts")
    if not isinstance(artifacts, list):
        raise DeliveryEnvelopeError("delivery_artifacts_must_be_array")
    expected = {item.get("artifact_id"): item for item in artifacts if isinstance(item, dict)}
    if len(expected) != len(artifacts) or set(expected) != set(artifact_contents):
        raise DeliveryEnvelopeError("artifact_payload_set_mismatch")
    payloads = []
    for artifact_id, metadata in expected.items():
        content = artifact_contents[artifact_id]
        if not isinstance(content, bytes):
            raise DeliveryEnvelopeError(f"artifact_bytes_required:{artifact_id}")
        if len(content) != metadata.get("size_bytes"):
            raise DeliveryEnvelopeError(f"artifact_size_mismatch:{artifact_id}")
        if hashlib.sha256(content).hexdigest() != metadata.get("sha256"):
            raise DeliveryEnvelopeError(f"artifact_sha256_mismatch:{artifact_id}")
        payloads.append({
            "artifact_id": artifact_id,
            "content_base64": base64.b64encode(content).decode("ascii"),
        })
    return {
        "envelope_version": "1.0",
        "delivery": delivery,
        "artifacts": payloads,
    }



def verify_delivery_envelope(envelope: dict[str, Any]) -> dict[str, bytes]:
    """Tarkista valmiin JSON-kääreen payloadit manifestin kokoja ja tiivisteitä vasten."""
    if not isinstance(envelope, dict) or set(envelope) != {
        "envelope_version", "delivery", "artifacts"
    }:
        raise DeliveryEnvelopeError("invalid_delivery_envelope_fields")
    if envelope.get("envelope_version") != "1.0":
        raise DeliveryEnvelopeError("unsupported_delivery_envelope_version")
    delivery = envelope.get("delivery")
    payloads = envelope.get("artifacts")
    if not isinstance(delivery, dict) or not isinstance(payloads, list):
        raise DeliveryEnvelopeError("invalid_delivery_envelope_structure")
    metadata = delivery.get("artifacts")
    if not isinstance(metadata, list):
        raise DeliveryEnvelopeError("delivery_artifacts_must_be_array")

    expected: dict[str, dict[str, Any]] = {}
    for item in metadata:
        if not isinstance(item, dict) or not isinstance(item.get("artifact_id"), str):
            raise DeliveryEnvelopeError("invalid_artifact_metadata")
        artifact_id = item["artifact_id"]
        if artifact_id in expected:
            raise DeliveryEnvelopeError("duplicate_artifact_metadata_id")
        expected[artifact_id] = item

    decoded: dict[str, bytes] = {}
    for payload in payloads:
        if not isinstance(payload, dict) or set(payload) != {
            "artifact_id", "content_base64"
        }:
            raise DeliveryEnvelopeError("invalid_artifact_payload")
        artifact_id = payload["artifact_id"]
        if not isinstance(artifact_id, str) or artifact_id in decoded or artifact_id not in expected:
            raise DeliveryEnvelopeError("duplicate_or_unknown_artifact_payload")
        try:
            content = base64.b64decode(payload["content_base64"], validate=True)
        except (binascii.Error, ValueError, TypeError) as error:
            raise DeliveryEnvelopeError("invalid_artifact_base64") from error
        item = expected[artifact_id]
        if len(content) != item.get("size_bytes"):
            raise DeliveryEnvelopeError(f"artifact_size_mismatch:{artifact_id}")
        if hashlib.sha256(content).hexdigest() != item.get("sha256"):
            raise DeliveryEnvelopeError(f"artifact_sha256_mismatch:{artifact_id}")
        decoded[artifact_id] = content

    if set(decoded) != set(expected):
        raise DeliveryEnvelopeError("artifact_payload_set_mismatch")
    return decoded

def unpack_delivery_envelope(inbox_root: Path, delivery_path: str) -> bool:
    """Pura kääre nykyiseksi paikalliseksi toimituspaketiksi; legacy-paketti palauttaa False."""
    inbox_root = inbox_root.resolve(strict=True)
    metadata_path = _safe_file(inbox_root, delivery_path)
    try:
        envelope = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DeliveryEnvelopeError("invalid_delivery_envelope_json") from error
    if not isinstance(envelope, dict) or "envelope_version" not in envelope:
        return False
    if set(envelope) != {"envelope_version", "delivery", "artifacts"}:
        raise DeliveryEnvelopeError("invalid_delivery_envelope_fields")
    if envelope.get("envelope_version") != "1.0":
        raise DeliveryEnvelopeError("unsupported_delivery_envelope_version")
    delivery = envelope.get("delivery")
    payloads = envelope.get("artifacts")
    if not isinstance(delivery, dict) or not isinstance(payloads, list):
        raise DeliveryEnvelopeError("invalid_delivery_envelope_structure")
    delivery_id = delivery.get("delivery_id")
    if not isinstance(delivery_id, str) or delivery_path != f"deliveries/{delivery_id}/delivery.json":
        raise DeliveryEnvelopeError("delivery_envelope_path_mismatch")
    metadata_artifacts = delivery.get("artifacts")
    if not isinstance(metadata_artifacts, list):
        raise DeliveryEnvelopeError("delivery_artifacts_must_be_array")
    by_id = {}
    for item in metadata_artifacts:
        if not isinstance(item, dict) or not isinstance(item.get("artifact_id"), str):
            raise DeliveryEnvelopeError("invalid_artifact_metadata")
        artifact_id = item["artifact_id"]
        if artifact_id in by_id:
            raise DeliveryEnvelopeError("duplicate_artifact_metadata_id")
        by_id[artifact_id] = item
    decoded: list[tuple[Path, bytes]] = []
    seen: set[str] = set()
    for payload in payloads:
        if not isinstance(payload, dict) or set(payload) != {"artifact_id", "content_base64"}:
            raise DeliveryEnvelopeError("invalid_artifact_payload")
        artifact_id = payload["artifact_id"]
        if not isinstance(artifact_id, str) or artifact_id in seen or artifact_id not in by_id:
            raise DeliveryEnvelopeError("duplicate_or_unknown_artifact_payload")
        seen.add(artifact_id)
        metadata = by_id[artifact_id]
        path = metadata.get("path")
        prefix = f"deliveries/{delivery_id}/artifacts/"
        if not isinstance(path, str) or not path.startswith(prefix):
            raise DeliveryEnvelopeError("artifact_outside_delivery_package")
        destination = _safe_file(inbox_root, path)
        try:
            content = base64.b64decode(payload["content_base64"], validate=True)
        except (binascii.Error, ValueError, TypeError) as error:
            raise DeliveryEnvelopeError("invalid_artifact_base64") from error
        if len(content) != metadata.get("size_bytes"):
            raise DeliveryEnvelopeError(f"artifact_size_mismatch:{artifact_id}")
        if hashlib.sha256(content).hexdigest() != metadata.get("sha256"):
            raise DeliveryEnvelopeError(f"artifact_sha256_mismatch:{artifact_id}")
        decoded.append((destination, content))
    if seen != set(by_id):
        raise DeliveryEnvelopeError("artifact_payload_set_mismatch")

    # Kaikki payloadit tarkistetaan ennen ensimmäistäkään tiedostomuutosta.
    for destination, content in decoded:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if destination.read_bytes() != content:
                raise DeliveryEnvelopeError("artifact_path_content_conflict")
            continue
        fd, temporary = tempfile.mkstemp(prefix=".delivery-artifact-", dir=destination.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    serialized = json.dumps(delivery, ensure_ascii=False, indent=2) + "\n"
    fd, temporary = tempfile.mkstemp(prefix=".delivery-metadata-", dir=metadata_path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(serialized)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, metadata_path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Muodosta yhden tiedoston inbox-toimituskääre.")
    parser.add_argument("--root", type=Path, help="Toimituspaketin juurihakemisto")
    parser.add_argument("--manifest", help="delivery.json-polku suhteessa --root-arvoon")
    parser.add_argument("--output", type=Path, help="Kääreen tulostiedosto")
    parser.add_argument("--verify-envelope", type=Path, help="Tarkista valmis JSON-kääretiedosto")
    args = parser.parse_args()
    if args.verify_envelope is not None:
        try:
            envelope = json.loads(args.verify_envelope.read_text(encoding="utf-8"))
            decoded = verify_delivery_envelope(envelope)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return 1
        for artifact_id, content in decoded.items():
            print(f"OK: {artifact_id} size_bytes={len(content)} sha256={hashlib.sha256(content).hexdigest()}")
        print("Toimituskääreen artefaktit täsmäävät manifestiin.")
        return 0
    if args.root is None or args.manifest is None or args.output is None:
        parser.error("--root, --manifest ja --output vaaditaan kääreen muodostamiseen")
    root = args.root.resolve(strict=True)
    manifest_path = _safe_file(root, args.manifest)
    try:
        delivery = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(delivery, dict):
            raise DeliveryEnvelopeError("delivery_must_be_object")
        contents = {}
        for artifact in delivery.get("artifacts", []):
            path = _safe_file(root, artifact["path"])
            contents[artifact["artifact_id"]] = path.read_bytes()
        envelope = create_delivery_envelope(delivery, contents)
        output = args.output
        output.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(envelope, ensure_ascii=False, indent=2) + "\n"
        output.write_text(serialized, encoding="utf-8")
        # Tarkista myös levylle kirjoitettu lopputulos, ei vain muistissa ollut objekti.
        written = output.read_text(encoding="utf-8")
        if written != serialized:
            raise DeliveryEnvelopeError("envelope_file_readback_mismatch")
        verify_delivery_envelope(json.loads(written))
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Toimituskääre muodostettu: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
