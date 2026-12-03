"""Finalize V2 queue staging after the immutable task snapshot commit."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import subprocess
from pathlib import Path


SHA = re.compile(r"^[0-9a-f]{40}$")


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: JSON root must be an object.")
    return value


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def finalize(archive_root: Path, task_revision: str) -> list[str]:
    """Bind staged run records to the exact commit containing their task files."""
    if not SHA.fullmatch(task_revision):
        raise ValueError("task_revision must be a 40-character lowercase commit SHA.")
    staging_root = archive_root / ".queue-staging"
    if not staging_root.exists():
        return []
    finalized: list[str] = []
    for staging_path in sorted(staging_root.glob("*.json")):
        staging = read_json(staging_path)
        run = staging.get("run")
        events = staging.get("events")
        if staging.get("schema_version") != "1.0.0" or not isinstance(run, dict) or not isinstance(events, list):
            raise ValueError(f"{staging_path}: invalid queue staging record.")
        run_id = run.get("run_id")
        if not isinstance(run_id, str) or staging_path.stem != run_id:
            raise ValueError(f"{staging_path}: run_id does not match staging filename.")
        task_path = archive_root / "tasks" / run_id / "task.json"
        if not task_path.is_file():
            raise ValueError(f"{staging_path}: committed task snapshot is missing.")
        digest = hashlib.sha256(task_path.read_bytes()).hexdigest()
        if digest != staging.get("task_sha256"):
            raise ValueError(f"{task_path}: task snapshot digest does not match staging record.")
        task = read_json(task_path)
        if task.get("run_id") != run_id or task.get("task_class") != "production":
            raise ValueError(f"{task_path}: task snapshot identity does not match production run.")
        task_request = run.get("task_request")
        if not isinstance(task_request, dict):
            raise ValueError(f"{staging_path}: run is missing task_request reference.")
        if task_request.get("path") != f"tasks/{run_id}/task.json":
            raise ValueError(f"{staging_path}: task_request path is not canonical.")
        task_request["revision"] = task_revision
        if task_request.get("repository") != "instance" or task_request.get("schema_version") != "2.0.0":
            raise ValueError(f"{staging_path}: task_request repository or schema version is invalid.")
        if not events:
            raise ValueError(f"{staging_path}: run must contain initial events.")
        for sequence, event in enumerate(events, 1):
            if not isinstance(event, dict) or event.get("run_id") != run_id or event.get("sequence") != sequence:
                raise ValueError(f"{staging_path}: event sequence or run reference is invalid.")
        run_dir = archive_root / "runs" / run_id
        run_path = run_dir / "run.json"
        events_path = run_dir / "events.jsonl"
        if run_path.exists() or events_path.exists():
            existing = read_json(run_path) if run_path.exists() else {}
            if existing != run:
                raise ValueError(f"{run_dir}: an incompatible run record already exists.")
            existing_events = events_path.read_text(encoding="utf-8") if events_path.exists() else ""
            expected_events = "".join(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n" for item in events)
            if existing_events != expected_events:
                raise ValueError(f"{run_dir}: existing events do not match staged events.")
        else:
            write_json(run_path, run)
            events_path.write_text(
                "".join(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n" for item in events),
                encoding="utf-8",
            )
        staging_path.unlink()
        finalized.append(run_id)
    if staging_root.exists() and not any(staging_root.iterdir()):
        staging_root.rmdir()
    return finalized



def finalize_main(main_root: Path, task_revision: str | None, instance_repository: str) -> list[str]:
    """Finalize main-branch V2 task preparation after the snapshot CAS commit."""
    if task_revision is not None and not SHA.fullmatch(task_revision):
        raise ValueError("task_revision must be a 40-character lowercase commit SHA.")
    if not isinstance(instance_repository, str) or "/" not in instance_repository:
        raise ValueError("instance_repository must be owner/name.")
    staging_root = main_root / "data/producer/.queue-staging"
    if not staging_root.exists():
        return []
    finalized: list[str] = []
    for staging_path in sorted(staging_root.glob("*.json")):
        staging = read_json(staging_path)
        run, events = staging.get("run"), staging.get("events")
        if staging.get("schema_version") != "1.0.0" or not isinstance(run, dict) or not isinstance(events, list) or not events:
            raise ValueError(f"{staging_path}: invalid V2 main queue staging record.")
        run_id = run.get("run_id")
        if not isinstance(run_id, str) or staging_path.stem != run_id:
            raise ValueError(f"{staging_path}: run_id does not match staging filename.")
        task_path = main_root / "data/producer/tasks" / run_id / "task.json"
        if not task_path.is_file():
            raise ValueError(f"{staging_path}: committed main task snapshot is missing.")
        if task_revision is None:
            result = subprocess.run(
                ["git", "-C", str(main_root), "log", "-1", "--format=%H", "--", str(task_path.relative_to(main_root))],
                check=True, capture_output=True, text=True,
            )
            current_task_revision = result.stdout.strip()
        else:
            current_task_revision = task_revision
        if not SHA.fullmatch(current_task_revision):
            raise ValueError(f"{task_path}: cannot determine exact snapshot commit SHA.")
        task_bytes = task_path.read_bytes()
        task_digest = hashlib.sha256(task_bytes).hexdigest()
        if task_digest != staging.get("task_sha256"):
            raise ValueError(f"{task_path}: task snapshot SHA-256 does not match staging record.")
        task = read_json(task_path)
        if task.get("run_id") != run_id or task.get("task_class") != "production":
            raise ValueError(f"{task_path}: task identity does not match production run.")
        task_ref = run.get("task_request")
        if not isinstance(task_ref, dict) or task_ref.get("path") != f"data/producer/tasks/{run_id}/task.json":
            raise ValueError(f"{staging_path}: task_request path is not canonical.")
        if task_ref.get("repository") != "instance" or task_ref.get("schema_version") != "2.0.0":
            raise ValueError(f"{staging_path}: task_request repository or schema version is invalid.")
        task_ref["revision"] = current_task_revision
        for sequence, event in enumerate(events, 1):
            if not isinstance(event, dict) or event.get("run_id") != run_id or event.get("sequence") != sequence:
                raise ValueError(f"{staging_path}: invalid event sequence or run reference.")
        run_dir = main_root / "data/producer/runs" / run_id
        run_path, events_path = run_dir / "run.json", run_dir / "events.jsonl"
        run_bytes = (json.dumps(run, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        events_bytes = "".join(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n" for item in events).encode("utf-8")
        if run_path.exists() or events_path.exists():
            if not run_path.is_file() or run_path.read_bytes() != run_bytes:
                raise ValueError(f"{run_dir}: incompatible existing run record.")
            if not events_path.is_file() or events_path.read_bytes() != events_bytes:
                raise ValueError(f"{run_dir}: incompatible existing event history.")
        else:
            run_path.parent.mkdir(parents=True, exist_ok=True)
            run_path.write_bytes(run_bytes)
            events_path.write_bytes(events_bytes)
        manifest = {
            "schema_version": "1.0.0",
            "status": "active",
            "readiness": "ready",
            "blockers": [],
            "updated_at": run.get("issued_at"),
            "instance_repository": instance_repository,
            "task_class": "production",
            "run_id": run_id,
            "task_snapshot": {
                "repository": instance_repository, "branch": "main",
                "path": f"data/producer/tasks/{run_id}/task.json",
                "revision": current_task_revision, "sha256": task_digest,
            },
            "run": {
                "repository": instance_repository, "branch": "main",
                "path": f"data/producer/runs/{run_id}/run.json",
                "sha256": hashlib.sha256(run_bytes).hexdigest(),
            },
            "producer_prompt": task.get("producer_prompt"),
        }
        write_json(main_root / "data/producer/active-task.json", manifest)
        staging_path.unlink()
        finalized.append(run_id)
    if staging_root.exists() and not any(staging_root.iterdir()):
        staging_root.rmdir()
    return finalized

def main() -> int:
    parser = argparse.ArgumentParser(description="Finalize V2 production task/run archive records.")
    parser.add_argument("--archive-root", type=Path)
    parser.add_argument("--main-root", type=Path)
    parser.add_argument("--task-revision")
    parser.add_argument("--instance-repository")
    args = parser.parse_args()
    try:
        if bool(args.archive_root) == bool(args.main_root):
            parser.error("exactly one of --archive-root or --main-root is required")
        if args.main_root:
            if not args.instance_repository:
                parser.error("--instance-repository is required with --main-root")
            finalized = finalize_main(args.main_root, args.task_revision, args.instance_repository)
        else:
            if not args.task_revision:
                parser.error("--task-revision is required with --archive-root")
            finalized = finalize(args.archive_root, args.task_revision)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error: V2 queue finalization stopped safely: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"finalized_run_ids": finalized}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
