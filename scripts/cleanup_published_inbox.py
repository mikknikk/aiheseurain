"""Remove inbox copies only after archive and exact main-commit verification."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.delivery_envelope import DeliveryEnvelopeError, unpack_delivery_envelope
from scripts.process_v2_inbox import read_json
from scripts.v2_receiver import ReceiverError, cleanup_inbox_after_archive, safe_path


def _git_head(root: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def _is_ancestor(root: Path, revision: str) -> bool:
    if not isinstance(revision, str) or len(revision) != 40:
        return False
    result = subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", revision, "HEAD"],
        check=False, capture_output=True, text=True,
    )
    return result.returncode == 0


def cleanup_published_inbox(
    archive_root: Path,
    public_root: Path,
    inbox_root: Path,
    manifest_path: Path,
    main_revision: str,
    main_root: Path | None = None,
) -> list[str]:
    """Verify every publication and archived package before deleting inbox bytes."""
    archive_root = archive_root.resolve()
    public_root = public_root.resolve()
    inbox_root = inbox_root.resolve()
    if not _is_ancestor(public_root, main_revision):
        raise ReceiverError("main_revision_not_checked_out")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReceiverError("publication_manifest_unreadable") from error
    if not isinstance(manifest, list):
        raise ReceiverError("invalid_publication_manifest")

    by_delivery: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for entry in manifest:
        if not isinstance(entry, dict):
            raise ReceiverError("invalid_publication_manifest_entry")
        run_id = entry.get("run_id")
        delivery_id = entry.get("delivery_id")
        if not isinstance(run_id, str) or not isinstance(delivery_id, str):
            raise ReceiverError("publication_manifest_delivery_reference_missing")
        by_delivery.setdefault((run_id, delivery_id), []).append(entry)

    cleanup_paths: list[str] = []
    for (run_id, delivery_id), entries in by_delivery.items():
        main_run_path = main_root / "data/producer/runs" / run_id / "run.json" if main_root else None
        if main_run_path is not None and main_run_path.is_file():
            run = read_json(safe_path(main_root, f"data/producer/runs/{run_id}/run.json"))
        else:
            run = read_json(safe_path(archive_root, f"runs/{run_id}/run.json"))
        accepted = any(
            item.get("delivery_id") == delivery_id
            and item.get("status") == "accepted"
            for item in run.get("deliveries", [])
        )
        if not accepted:
            raise ReceiverError("delivery_not_accepted_in_archive")

        states = {
            item.get("publication_id"): item
            for item in run.get("publications", [])
            if item.get("delivery_id") == delivery_id
        }
        if not states:
            raise ReceiverError("archived_publication_state_missing")

        # For an accumulated feed, only the last staged payload for a shared
        # path represents the final bytes written to main.
        final_entry_by_path: dict[str, dict[str, Any]] = {}
        for entry in entries:
            final_entry_by_path[entry.get("path")] = entry
        for path, entry in final_entry_by_path.items():
            if not isinstance(path, str) or not isinstance(entry.get("payload_sha256"), str):
                raise ReceiverError("publication_manifest_path_or_digest_missing")
            safe_path(public_root, path)  # Validate the relative path before passing it to git.
            try:
                published = subprocess.run(
                    ["git", "-C", str(public_root), "show", f"{main_revision}:{path}"],
                    check=True, capture_output=True,
                ).stdout
            except (OSError, subprocess.CalledProcessError) as error:
                raise ReceiverError("main_publication_missing_at_verified_revision") from error
            if hashlib.sha256(published).hexdigest() != entry["payload_sha256"]:
                raise ReceiverError("main_publication_digest_mismatch")
            current_file = safe_path(public_root, path)
            if hashlib.sha256(current_file.read_bytes()).hexdigest() != entry["payload_sha256"]:
                raise ReceiverError("main_publication_digest_mismatch")

        for entry in entries:
            state = states.get(entry.get("publication_id"))
            if not state or state.get("published_path") != entry.get("path"):
                raise ReceiverError("archive_publication_reference_mismatch")
            if state.get("status") not in {"pending", "published"}:
                raise ReceiverError("publication_not_committed_to_main")
            if not _is_ancestor(public_root, state.get("revision")):
                raise ReceiverError("archive_main_revision_mismatch")

        cleanup_delivery_ids = {delivery_id} | {
            item.get("delivery_id")
            for item in run.get("deliveries", [])
            if item.get("status") == "superseded"
        }
        for cleanup_delivery_id in sorted(cleanup_delivery_ids):
            archived_metadata = safe_path(
                archive_root,
                f"deliveries/{run_id}/{cleanup_delivery_id}/delivery.json",
            )
            archived_package = archived_metadata.parent
            inbox_metadata = safe_path(
                inbox_root,
                f"deliveries/{cleanup_delivery_id}/delivery.json",
                must_exist=False,
            )
            inbox_package = inbox_metadata.parent
            if not archived_metadata.is_file() or archived_metadata.is_symlink():
                raise ReceiverError("archived_delivery_package_missing")
            if not inbox_metadata.is_file():
                # Already cleaned by a prior successful attempt.
                continue
            if inbox_package.is_symlink():
                raise ReceiverError("inbox_delivery_package_symlink")

            # Inbox-haaran alkuperäinen toimitus on nykyisessä sopimuksessa yksi
            # JSON-kääretiedosto. Pura se samaan paikalliseen pakettimuotoon kuin
            # vastaanotossa ennen arkistosisällön vertaamista. Vanha hakemistomuoto
            # palauttaa False ja jatkaa suoraan vertailuun.
            try:
                unpack_delivery_envelope(
                    inbox_root,
                    f"deliveries/{cleanup_delivery_id}/delivery.json",
                )
            except DeliveryEnvelopeError as error:
                raise ReceiverError("inbox_delivery_envelope_invalid") from error

            archived_files = sorted(p for p in archived_package.rglob("*") if p.is_file())
            if not archived_files:
                raise ReceiverError("archived_delivery_package_empty")
            for archived_file in archived_files:
                if archived_file.is_symlink():
                    raise ReceiverError("archived_delivery_symlink")
                suffix = archived_file.relative_to(archived_package).as_posix()
                inbox_file = safe_path(
                    inbox_root, f"deliveries/{cleanup_delivery_id}/{suffix}"
                )
                if inbox_file.read_bytes() != archived_file.read_bytes():
                    raise ReceiverError("inbox_archive_content_mismatch")
                cleanup_paths.append(inbox_file.relative_to(inbox_root).as_posix())

            inbox_files = sorted(p for p in inbox_package.rglob("*") if p.is_file())
            if len(inbox_files) != len(archived_files):
                raise ReceiverError("inbox_archive_file_set_mismatch")

    # Also remove terminally rejected deliveries and quarantined packages.
    # Inbox is a queue, not a second archive: deletion is allowed only after
    # the exact bytes and the terminal receiver record have been verified.
    deliveries_root = inbox_root / "deliveries"
    if deliveries_root.exists():
        for package in sorted(p for p in deliveries_root.iterdir() if p.is_dir()):
            delivery_id = package.name
            package_files = sorted(p for p in package.rglob("*") if p.is_file())
            if not package_files:
                continue
            if any(p.is_symlink() for p in package.rglob("*")):
                raise ReceiverError("inbox_delivery_symlink")

            # Quarantine preserves the original, possibly invalid JSON envelope.
            quarantine_matches = []
            for record_path in (archive_root / "quarantine" / delivery_id).glob("*/quarantine.json"):
                try:
                    record = json.loads(record_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if record.get("status") != "quarantined" or record.get("delivery_id") != delivery_id:
                    continue
                listed = record.get("files")
                if not isinstance(listed, list) or any(not isinstance(x, str) for x in listed):
                    continue
                if set(listed) != {p.relative_to(package).as_posix() for p in package_files}:
                    continue
                verified = True
                for relative in listed:
                    archived = safe_path(record_path.parent, relative)
                    original = safe_path(package, relative)
                    if archived.is_symlink() or not archived.is_file() or archived.read_bytes() != original.read_bytes():
                        verified = False
                        break
                if verified:
                    quarantine_matches.append(record_path)
            if quarantine_matches:
                # A matching quarantine record plus exact archived bytes is sufficient.
                cleanup_paths.extend(
                    p.relative_to(inbox_root).as_posix() for p in package_files
                )
                continue

            # Normal rejected deliveries have a run receipt and an archived package.
            metadata = package / "delivery.json"
            if not metadata.is_file():
                continue
            try:
                unpack_delivery_envelope(
                    inbox_root, f"deliveries/{delivery_id}/delivery.json"
                )
                delivery = read_json(metadata)
            except (DeliveryEnvelopeError, ReceiverError, OSError, ValueError):
                continue
            run_id = delivery.get("run_id")
            if delivery.get("delivery_id") != delivery_id or not isinstance(run_id, str):
                continue
            main_run_path = (
                main_root / "data/producer/runs" / run_id / "run.json"
                if main_root else None
            )
            if main_run_path is not None and main_run_path.is_file():
                run = read_json(safe_path(main_root, f"data/producer/runs/{run_id}/run.json"))
            else:
                archived_run_path = safe_path(archive_root, f"runs/{run_id}/run.json", must_exist=False)
                if not archived_run_path.is_file():
                    continue
                run = read_json(archived_run_path)
            receipt = next(
                (item for item in run.get("deliveries", [])
                 if item.get("delivery_id") == delivery_id),
                None,
            )
            if not receipt or receipt.get("status") not in {"rejected", "duplicate", "conflict"}:
                continue
            archived_package = safe_path(
                archive_root, f"deliveries/{run_id}/{delivery_id}", must_exist=False
            )
            if not archived_package.is_dir() or archived_package.is_symlink():
                raise ReceiverError("archived_rejected_delivery_missing")
            archived_files = sorted(p for p in archived_package.rglob("*") if p.is_file())
            inbox_files = sorted(p for p in package.rglob("*") if p.is_file())
            if {p.relative_to(package).as_posix() for p in inbox_files} != {
                p.relative_to(archived_package).as_posix() for p in archived_files
            }:
                raise ReceiverError("rejected_inbox_archive_file_set_mismatch")
            for archived in archived_files:
                if archived.is_symlink():
                    raise ReceiverError("archived_rejected_delivery_symlink")
                relative = archived.relative_to(archived_package).as_posix()
                original = safe_path(package, relative)
                if archived.read_bytes() != original.read_bytes():
                    raise ReceiverError("rejected_inbox_archive_content_mismatch")
                cleanup_paths.append(original.relative_to(inbox_root).as_posix())

    if cleanup_paths:
        cleanup_inbox_after_archive(inbox_root, sorted(set(cleanup_paths)))
    return sorted(set(cleanup_paths))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Clean inbox deliveries only after exact main publication verification."
    )
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--public-root", type=Path, required=True)
    parser.add_argument("--main-root", type=Path)
    parser.add_argument("--inbox-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--main-revision", required=True)
    parser.add_argument("--output-manifest", type=Path, required=True)
    args = parser.parse_args()
    try:
        paths = cleanup_published_inbox(
            args.archive_root, args.public_root, args.inbox_root,
            args.manifest, args.main_revision, main_root=args.main_root,
        )
        args.output_manifest.parent.mkdir(parents=True, exist_ok=True)
        args.output_manifest.write_text(
            json.dumps({"paths": paths}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps({"removed_paths": paths}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, ReceiverError, subprocess.CalledProcessError) as error:
        print(f"Inbox cleanup stopped safely: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
