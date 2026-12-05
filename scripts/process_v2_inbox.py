"""Käsittele v2-inboxin toimitukset arkistoon ennen inboxin tyhjennystä.

Skripti muokkaa vain sille annettuja paikallisia checkout-hakemistoja. Git-commitit
ja CAS-pushit tehdään erillisessä GitHub Actions -työnkulussa, jotta arkisto voidaan
julkaista ja varmentaa ennen inbox-toimitusten poistamista.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from typing import Any

from scripts.delivery_envelope import DeliveryEnvelopeError, unpack_delivery_envelope
from scripts.v2_operational_store import persist_main_run_state
from scripts.v2_receiver import (
    ReceiverError,
    archive_delivery,
    archive_quarantine,
    cleanup_inbox_after_archive,
    DEFAULT_LIMITS,
    receive_delivery,
    schedule_receiver_retry,
    start_receiver_retry,
    fail_receiver_retry,
    expire_receiver_retry,
    parse_time,
    utc_now,
    safe_path,
)

SHA = re.compile(r"^[0-9a-f]{40}$")


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReceiverError(f"invalid_json:{path}") from error
    if not isinstance(value, dict):
        raise ReceiverError(f"json_object_required:{path}")
    return value


def read_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    try:
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                raise ReceiverError(f"empty_event_line:{path}:{line_number}")
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ReceiverError(f"event_object_required:{path}:{line_number}")
            events.append(value)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReceiverError(f"invalid_event_history:{path}") from error
    return events


def git_show(repository: Path, revision: str, relative_path: str) -> dict[str, Any]:
    if not SHA.fullmatch(revision):
        raise ReceiverError("invalid_task_request_revision")
    try:
        result = subprocess.run(
            ["git", "-C", str(repository), "merge-base", "--is-ancestor", revision, "HEAD"],
            capture_output=True,
        )
        if result.returncode != 0:
            raise ReceiverError("task_request_revision_not_in_archive_history")
        content = subprocess.run(
            ["git", "-C", str(repository), "show", f"{revision}:{relative_path}"],
            check=True, capture_output=True,
        ).stdout.decode("utf-8")
        value = json.loads(content)
    except (OSError, subprocess.CalledProcessError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReceiverError("task_request_snapshot_unreadable") from error
    if not isinstance(value, dict):
        raise ReceiverError("task_request_snapshot_not_object")
    return value


def resolved_receiver_limits(task: dict[str, Any]) -> dict[str, int]:
    """Lue tehtäväsnapshotin vastaanottorajat; käytä oletuksia puuttuviin arvoihin."""
    resolved = task.get("resolved_config", {})
    raw = resolved.get("receiver_limits", {}) if isinstance(resolved, dict) else {}
    if not isinstance(raw, dict):
        raise ReceiverError("receiver_limits_must_be_object")
    unknown = set(raw) - set(DEFAULT_LIMITS)
    if unknown:
        raise ReceiverError("unknown_receiver_limit:" + ",".join(sorted(unknown)))
    limits = dict(DEFAULT_LIMITS)
    for name in limits:
        value = raw.get(name, limits[name])
        if type(value) is not int or value < 1:
            raise ReceiverError(f"invalid_receiver_limit:{name}")
        limits[name] = value
    return limits


def load_all_runs(archive_root: Path, *, main_storage: bool = False) -> list[dict[str, Any]]:
    runs_root = archive_root / ("data/producer/runs" if main_storage else "runs")
    if not runs_root.exists():
        return []
    runs: list[dict[str, Any]] = []
    for path in sorted(runs_root.glob("*/run.json")):
        safe_path(archive_root, path.relative_to(archive_root).as_posix())
        runs.append(read_json(path))
    return runs


def process_delivery_with_retry(
    delivery: dict[str, Any],
    task: dict[str, Any],
    run: dict[str, Any],
    *,
    inbox_root: Path,
    archive_root: Path,
    delivery_path: str,
    inbox_revision: str,
    prior_events: list[dict[str, Any]],
    all_runs: list[dict[str, Any]],
    limits: dict[str, int],
    persist_run: bool = True,
    include_full_events: bool = False,
) -> tuple[dict[str, Any], list[str]] | tuple[dict[str, Any], list[str], list[dict[str, Any]]]:
    """Suorita idempotentti vastaanotto/arkistointi ja retry vain tilapäisille I/O-virheille."""
    current_run = run
    current_events = list(prior_events)
    if current_run.get("retry_state", {}).get("status") == "failed":
        raise ReceiverError("receiver_retry_exhausted_manual_review_required")
    attempt_number = int(current_run.get("retry_state", {}).get("attempt_number", 1))
    while True:
        try:
            result = receive_delivery(
                delivery, task, current_run,
                delivery_path=delivery_path, delivery_revision=inbox_revision,
                instance_root=inbox_root, prior_events=current_events,
                all_runs=all_runs, limits=limits,
            )
            conflict_revision = inbox_revision if result["status"] in ("conflict", "conflict_duplicate") else None
            full_events = current_events + result["events"]
            verified = archive_delivery(
                inbox_root, archive_root, delivery=delivery,
                delivery_path=delivery_path, run=result["run"],
                events=full_events, conflict_revision=conflict_revision,
                persist_run=persist_run,
            )
            return (result, verified, full_events) if include_full_events else (result, verified)
        except OSError as error:
            now = utc_now()
            attempt_id = str(uuid.uuid4())
            next_attempt_id = str(uuid.uuid4())
            try:
                scheduled = schedule_receiver_retry(
                    current_run, task, now=now, attempt_number=attempt_number,
                    attempt_id=attempt_id, next_attempt_id=next_attempt_id,
                    error_class="transient", idempotent=True,
                    prior_events=current_events,
                )
            except (ReceiverError, ValueError) as retry_error:
                raise ReceiverError(f"receiver_retry_unavailable:{retry_error}") from error
            if scheduled.get("event") is None:
                reason = str(scheduled.get("decision", {}).get("reason", "unknown"))
                if reason in ("deadline_reached", "retry_after_deadline"):
                    expired = expire_receiver_retry(
                        current_run, now=utc_now(), attempt_number=attempt_number,
                        attempt_id=attempt_id, prior_events=current_events,
                    )
                    full_events = current_events + [expired["event"]]
                    archive_delivery(
                        inbox_root, archive_root, delivery=delivery,
                        delivery_path=delivery_path, run=expired["run"],
                        events=full_events, persist_run=persist_run,
                    )
                    result = {
                        "status": "timed_out", "run": expired["run"],
                        "events": [expired["event"]],
                        "validation": expired["run"].get("validation", {}),
                    }
                    return (result, [], full_events) if include_full_events else (result, [])
                failed = fail_receiver_retry(
                    current_run, now=utc_now(), reason=reason,
                    prior_events=current_events,
                )
                full_events = current_events + [failed["event"]]
                archive_delivery(
                    inbox_root, archive_root, delivery=delivery,
                    delivery_path=delivery_path, run=failed["run"],
                    events=full_events, persist_run=persist_run,
                )
                result = {
                    "status": "retry_exhausted", "run": failed["run"],
                    "events": [failed["event"]],
                    "validation": failed["run"].get("validation", {}),
                }
                return (result, [], full_events) if include_full_events else (result, [])
            current_run = scheduled["run"]
            current_events.append(scheduled["event"])
            retry_at = current_run["retry_state"]["next_attempt_at"]
            delay = max(0.0, (parse_time(retry_at) - parse_time(utc_now())).total_seconds())
            time.sleep(delay)
            started = start_receiver_retry(
                current_run, now=utc_now(), prior_events=current_events,
            )
            if started.get("event") is None:
                raise ReceiverError("receiver_retry_start_missing_event") from error
            current_run = started["run"]
            current_events.append(started["event"])
            if started["status"] == "timed_out":
                # Määräajan ylittänyt tulos jätetään inboxiin myöhempää late-delivery-käsittelyä varten.
                archived = archive_delivery(
                    inbox_root, archive_root, delivery=delivery,
                    delivery_path=delivery_path, run=current_run,
                    events=current_events, persist_run=persist_run,
                )
                result = {
                    "status": "timed_out", "run": current_run,
                    "events": current_events[len(prior_events):],
                    "validation": current_run.get("validation", {}),
                }
                return (result, [], current_events) if include_full_events else (result, [])
            attempt_number = int(current_run["retry_state"]["attempt_number"])


def process_inbox(
    inbox_root: Path,
    archive_root: Path,
    inbox_revision: str,
    main_root: Path | None = None,
) -> dict[str, Any]:
    """Käsittele toimitukset; puutteelliset paketit arkistoidaan karanteeniin."""
    if not SHA.fullmatch(inbox_revision):
        raise ReceiverError("invalid_inbox_revision")
    # GitHub Actions antaa checkout-juuret suhteellisina; safe_path palauttaa
    # absoluuttisia polkuja. Normalisoi molemmat juuret ennen polkuvertailuja.
    inbox_root = inbox_root.resolve()
    archive_root = archive_root.resolve()
    main_root = main_root.resolve() if main_root is not None else None
    deliveries_root = inbox_root / "deliveries"
    package_dirs = sorted(path for path in deliveries_root.iterdir() if path.is_dir()) if deliveries_root.exists() else []
    if len(package_dirs) > DEFAULT_LIMITS["max_files"]:
        raise ReceiverError("inbox_delivery_count_limit")
    cleanup_paths: list[str] = []
    outcomes: list[dict[str, str]] = []

    def quarantine(metadata_path: Path, reason: str) -> None:
        package_relative = metadata_path.parent.relative_to(inbox_root).as_posix()
        delivery_id = metadata_path.parent.name
        verified = archive_quarantine(
            inbox_root, archive_root, package_relative=package_relative,
            delivery_id=delivery_id, inbox_revision=inbox_revision, reason=reason,
        )
        cleanup_paths.extend(verified)
        outcomes.append({"delivery_id": delivery_id, "run_id": "", "status": "quarantined"})

    for package_dir in package_dirs:
        package_relative = package_dir.relative_to(inbox_root).as_posix()
        safe_path(inbox_root, package_relative, must_exist=False)
        metadata_path = package_dir / "delivery.json"
        if not metadata_path.exists():
            quarantine(metadata_path, "delivery_metadata_missing")
            continue
        delivery_path = metadata_path.relative_to(inbox_root).as_posix()
        safe_path(inbox_root, delivery_path)
        # Base64 kasvattaa yhden tiedoston siirtokäärettä noin kolmanneksella.
        # Varsinaiset dekoodatut artefaktit tarkistetaan myöhemmin omia rajojaan vasten.
        max_envelope_bytes = DEFAULT_LIMITS["max_file_bytes"] + (DEFAULT_LIMITS["max_total_bytes"] * 4 // 3)
        if metadata_path.stat().st_size > max_envelope_bytes:
            quarantine(metadata_path, "delivery_metadata_size_limit")
            continue
        try:
            unpack_delivery_envelope(inbox_root, delivery_path)
            delivery = read_json(metadata_path)
        except (ReceiverError, DeliveryEnvelopeError) as error:
            quarantine(metadata_path, str(error))
            continue

        delivery_id = metadata_path.parent.name
        if delivery.get("delivery_id") != delivery_id:
            quarantine(metadata_path, "delivery_directory_id_mismatch")
            continue
        run_id = delivery.get("run_id")
        if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", run_id):
            quarantine(metadata_path, "delivery_invalid_or_missing_run_id")
            continue

        main_run_relative = f"data/producer/runs/{run_id}/run.json"
        archive_run_relative = f"runs/{run_id}/run.json"
        main_run_path = safe_path(main_root, main_run_relative, must_exist=False) if main_root is not None else None
        is_main_run = main_run_path is not None and main_run_path.is_file()
        operational_root = main_root if is_main_run else archive_root
        run_relative = main_run_relative if is_main_run else archive_run_relative
        try:
            run_path = safe_path(operational_root, run_relative)
            run = read_json(run_path)
        except (ReceiverError, OSError) as error:
            quarantine(metadata_path, f"run_snapshot_unavailable:{error}")
            continue

        task_reference = run.get("task_request", {})
        if not isinstance(task_reference, dict):
            quarantine(metadata_path, "task_request_reference_invalid")
            continue
        if task_reference.get("repository") != "instance":
            quarantine(metadata_path, "unsupported_task_request_repository")
            continue
        if task_reference.get("path") != "data/producer/tehtava.json":
            quarantine(metadata_path, "task_request_path_mismatch")
            continue
        try:
            if is_main_run:
                # Aktiivinen tehtävä haetaan täsmälleen tehtävän muodostaneesta commitista.
                task = git_show(operational_root, task_reference.get("revision", ""), task_reference["path"])
            else:
                # Arkistossa tehtävästä on muuttumaton, run-kohtainen kopio.
                task = read_json(safe_path(archive_root, f"tasks/{run_id}/task.json"))
        except (ReceiverError, OSError) as error:
            quarantine(metadata_path, f"task_request_snapshot_unavailable:{error}")
            continue
        if task.get("run_id") != run_id:
            quarantine(metadata_path, "task_request_run_id_mismatch")
            continue

        events_relative = (
            f"data/producer/runs/{run_id}/events.jsonl" if is_main_run
            else f"runs/{run_id}/events.jsonl"
        )
        events_path = operational_root / events_relative
        if events_path.exists():
            events_path = safe_path(operational_root, events_relative)
        prior_events = read_events(events_path)
        all_runs = (
            load_all_runs(archive_root) + load_all_runs(main_root, main_storage=True)
            if is_main_run else load_all_runs(archive_root)
        )
        limits = resolved_receiver_limits(task)
        result, verified, full_events = process_delivery_with_retry(
            delivery, task, run,
            inbox_root=inbox_root, archive_root=archive_root,
            delivery_path=delivery_path, inbox_revision=inbox_revision,
            prior_events=prior_events, all_runs=all_runs, limits=limits,
            persist_run=not is_main_run, include_full_events=True,
        )
        if is_main_run:
            persist_main_run_state(main_root, result["run"], full_events)
        cleanup_paths.extend(verified)
        outcomes.append({"delivery_id": delivery_id, "run_id": run_id, "status": result["status"]})

    return {"paths": sorted(set(cleanup_paths)), "outcomes": outcomes}

def cleanup_from_manifest(inbox_root: Path, manifest_path: Path) -> None:
    manifest = read_json(manifest_path)
    paths = manifest.get("paths")
    if not isinstance(paths, list) or any(not isinstance(path, str) for path in paths):
        raise ReceiverError("invalid_cleanup_manifest")
    cleanup_inbox_after_archive(inbox_root, paths)


def main() -> int:
    parser = argparse.ArgumentParser(description="Käsittele v2-inbox turvallisesti arkistoon.")
    parser.add_argument("--inbox-root", type=Path, required=True)
    parser.add_argument("--archive-root", type=Path)
    parser.add_argument("--main-root", type=Path)
    parser.add_argument("--inbox-revision")
    parser.add_argument("--manifest-output", type=Path)
    parser.add_argument("--cleanup-manifest", type=Path)
    args = parser.parse_args()
    try:
        if args.cleanup_manifest:
            cleanup_from_manifest(args.inbox_root, args.cleanup_manifest)
            print("Inboxin varmennetut toimitukset poistettiin.")
            return 0
        if not args.archive_root or not args.inbox_revision or not args.manifest_output:
            parser.error("--archive-root, --inbox-revision ja --manifest-output vaaditaan käsittelyssä")
        manifest = process_inbox(args.inbox_root, args.archive_root, args.inbox_revision, main_root=args.main_root)
        args.manifest_output.parent.mkdir(parents=True, exist_ok=True)
        args.manifest_output.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(manifest["outcomes"], ensure_ascii=False))
        return 0
    except (OSError, ReceiverError, ValueError) as error:
        print(f"V2-vastaanotto pysäytettiin turvallisesti: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
