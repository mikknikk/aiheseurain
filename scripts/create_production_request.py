"""Create a durable manual request for one configured V2 production task."""
from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    from .instance_scheduler import read_json
    from .validate_schemas import load_schema_catalog, validate_data
except ImportError:
    from instance_scheduler import read_json
    from validate_schemas import load_schema_catalog, validate_data


REQUESTER_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
REQUEST_SCHEMA = Path(__file__).resolve().parents[1] / "schemas/queue/production-request.schema.json"


def create_request(
    instance_root: Path,
    *,
    production_task_id: str,
    requester_id: str,
    reason: str,
    now: str | None = None,
    request_id: str | None = None,
) -> Path:
    """Create and schema-validate a request without changing its task definition."""
    if not REQUESTER_ID.fullmatch(requester_id):
        raise ValueError("requester_id must be a non-empty identifier.")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
        raise ValueError("reason must contain 1–2000 characters.")
    definitions = []
    for path in sorted((instance_root / "config/production-tasks").glob("*.json")):
        definition = read_json(path)
        if definition.get("production_task_id") == production_task_id:
            definitions.append((path, definition))
    if len(definitions) != 1:
        raise ValueError("production_task_id must identify exactly one configured production task.")
    definition_path, definition = definitions[0]
    if definition.get("enabled") is not True:
        raise ValueError("The production task is disabled.")
    if definition.get("execution", {}).get("mode") != "manual":
        raise ValueError("Manual requests are allowed only for execution.mode=manual.")
    task_type_id = definition.get("task_type")
    task_types = [
        read_json(path) for path in sorted((instance_root / "config/task-types").glob("*.json"))
        if read_json(path).get("id") == task_type_id
    ]
    if len(task_types) != 1 or task_types[0].get("schema_version") != "2.0.0":
        raise ValueError("The production task must reference exactly one existing V2 task type.")
    topic_id = definition.get("topic_id")
    if topic_id is not None:
        topics = [
            read_json(path) for path in sorted((instance_root / "config/topics").glob("*.json"))
            if read_json(path).get("topic_id") == topic_id
        ]
        if len(topics) != 1 or topics[0].get("task_type") != task_type_id:
            raise ValueError("The configured topic must exist and use the same task type.")
    for profile_id in definition.get("profiles", []):
        matching_profiles = [
            read_json(path) for path in sorted((instance_root / "config/profiles").glob("*.json"))
            if read_json(path).get("id") == profile_id
        ]
        if len(matching_profiles) != 1 or matching_profiles[0].get("task_type") != task_type_id:
            raise ValueError(f"Profile {profile_id!r} is missing or incompatible with the task type.")
    period_requirement = task_types[0].get("processing", {}).get("period_requirement")
    if period_requirement == "required" and "period" not in definition:
        raise ValueError("The task type requires a period in the production task definition.")
    if period_requirement == "not_used" and "period" in definition:
        raise ValueError("The task type does not allow a period.")
    instance = read_json(instance_root / "config/instance.json")
    timezone_name = instance.get("timezone")
    try:
        zone = ZoneInfo(timezone_name)
    except (TypeError, ValueError, ZoneInfoNotFoundError) as error:
        raise ValueError("The instance timezone is missing or invalid.") from error
    if now is None:
        requested = datetime.now(timezone.utc).astimezone(zone)
    else:
        requested = datetime.fromisoformat(now)
        if requested.tzinfo is None or requested.utcoffset() is None:
            raise ValueError("now must be an offset-aware ISO 8601 timestamp.")
        requested = requested.astimezone(zone)
    identifier = request_id or str(uuid.uuid4())
    try:
        if str(uuid.UUID(identifier, version=4)) != identifier:
            raise ValueError
    except (ValueError, AttributeError) as error:
        raise ValueError("request_id must be a canonical UUIDv4.") from error
    request = {
        "schema_version": "1.0.0",
        "request_id": identifier,
        "production_task_id": production_task_id,
        "requester_id": requester_id,
        "requested_at": requested.isoformat(timespec="seconds"),
        "reason": reason.strip(),
    }
    catalog, catalog_errors = load_schema_catalog()
    if catalog_errors:
        raise ValueError("Schema catalog is invalid: " + "; ".join(catalog_errors))
    errors = validate_data(request, REQUEST_SCHEMA, catalog, "production-request")
    if errors:
        raise ValueError("Production request is invalid: " + "; ".join(errors))
    target = instance_root / "data/production-requests" / f"{identifier}.json"
    if target.exists():
        raise FileExistsError(f"Request already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(request, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Add a manual V2 production task request to the queue.")
    parser.add_argument("--instance-root", type=Path, default=Path("."))
    parser.add_argument("--production-task-id", required=True)
    parser.add_argument("--requester-id", required=True)
    parser.add_argument("--reason", required=True)
    parser.add_argument("--now", help="Optional offset-aware ISO 8601 timestamp for tests.")
    args = parser.parse_args()
    try:
        path = create_request(
            args.instance_root,
            production_task_id=args.production_task_id,
            requester_id=args.requester_id,
            reason=args.reason,
            now=args.now,
        )
    except (OSError, ValueError, KeyError) as error:
        print(f"Error: manual production request was not created: {error}", file=sys.stderr)
        return 1
    print(path.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
