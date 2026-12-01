"""Kirjaa epäonnistunut jonotarkistus ilman raportointiajon muodostamista."""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

try:
    from .instance_scheduler import append_queue_check, read_json, local_stamp
    from .task_queue import parse_time
except ImportError:  # Suora suoritus GitHub Actionsissa.
    from instance_scheduler import append_queue_check, read_json, local_stamp
    from task_queue import parse_time


def main() -> int:
    parser = argparse.ArgumentParser(description="Kirjaa epäonnistunut Aiheseuraimen jonotarkistus.")
    parser.add_argument("--instance-root", type=Path, required=True)
    parser.add_argument("--software-revision", required=True)
    parser.add_argument("--instance-revision", required=True)
    parser.add_argument("--trigger", choices=("scheduled", "manual"), required=True)
    parser.add_argument("--workflow-run-id", required=True)
    parser.add_argument("--error", required=True)
    parser.add_argument("--now")
    args = parser.parse_args()
    try:
        instance = read_json(args.instance_root / "config/instance.json")
        zone = ZoneInfo(instance["timezone"])
        now = args.now or datetime.now(timezone.utc).isoformat(timespec="seconds")
        observed_at = local_stamp(parse_time(now), zone)
        append_queue_check(
            args.instance_root,
            observed_at=observed_at,
            trigger_type=args.trigger,
            status="failed",
            result="validation_failed",
            software_revision=args.software_revision,
            instance_revision=args.instance_revision,
            check_interval_minutes=instance["queue_policy"]["check_interval_minutes"],
            workflow_run_id=args.workflow_run_id,
            error=args.error,
        )
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(f"Jonotarkistuksen virhetietuetta ei voitu tallentaa: {error}", file=sys.stderr)
        return 1
    print("Epäonnistunut jonotarkistus kirjattiin data/queue-checks.jsonl-historiaan.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
