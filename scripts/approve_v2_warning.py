"""Manuaalinen päätös v2-vastaanoton varoituslöydöksistä."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.v2_operational_store import persist_main_run_state
from scripts.v2_receiver import ReceiverError, decide_warning_review, safe_path, utc_now


def read_events(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise ReceiverError("event_history_missing")
    events: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            raise ReceiverError(f"empty_event_line:{line_number}")
        value = json.loads(line)
        if not isinstance(value, dict):
            raise ReceiverError(f"event_object_required:{line_number}")
        events.append(value)
    return events


def write_atomic(path: Path, content: str) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Hyväksy tai hylkää v2-toimituksen varoituslöydökset.")
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--main-root", type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--delivery-id", required=True)
    parser.add_argument("--decision", choices=("approve", "reject"), required=True)
    parser.add_argument("--actor-id", required=True)
    parser.add_argument("--archive-revision", required=True)
    parser.add_argument("--now", default=utc_now())
    args = parser.parse_args()
    try:
        main_run_path = args.main_root / "data/producer/runs" / args.run_id / "run.json" if args.main_root else None
        is_main_run = main_run_path is not None and main_run_path.is_file()
        run_root = args.main_root if is_main_run else args.archive_root
        run_relative = f"data/producer/runs/{args.run_id}" if is_main_run else f"runs/{args.run_id}"
        run_path = safe_path(run_root, f"{run_relative}/run.json")
        delivery_path = safe_path(args.archive_root, f"deliveries/{args.run_id}/{args.delivery_id}/delivery.json")
        events_path = safe_path(run_root, f"{run_relative}/events.jsonl")
        run = json.loads(run_path.read_text(encoding="utf-8"))
        delivery = json.loads(delivery_path.read_text(encoding="utf-8"))
        events = read_events(events_path)
        result = decide_warning_review(
            run, delivery, events, decision=args.decision, actor_id=args.actor_id,
            archive_revision=args.archive_revision, decided_at=args.now,
        )
        if is_main_run:
            persist_main_run_state(args.main_root, result["run"], events + result["events"])
        else:
            run_text = json.dumps(result["run"], ensure_ascii=False, indent=2) + "\n"
            events_text = "".join(
                json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"
                for event in events + result["events"]
            )
            write_atomic(run_path, run_text)
            write_atomic(events_path, events_text)
        print(json.dumps({"run_id": args.run_id, "delivery_id": args.delivery_id, "status": result["status"]}))
        return 0
    except (OSError, ValueError, ReceiverError) as error:
        print(f"Warning review stopped safely: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
