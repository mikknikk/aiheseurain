"""Atomic local persistence for V2 operational run state on instance main."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


class OperationalStoreError(ValueError):
    """The main-branch V2 operational state is inconsistent."""


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    temporary.replace(path)
    if path.read_bytes() != payload:
        raise OperationalStoreError(f"operational_state_readback_mismatch:{path.name}")


def persist_main_run_state(main_root: Path, run: dict[str, Any], events: list[dict[str, Any]]) -> None:
    """Write run/events and refresh the active manifest digest as one local operation."""
    run_id = run.get("run_id")
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}", run_id):
        raise OperationalStoreError("invalid_operational_run_id")
    if run.get("last_event_sequence") != len(events):
        raise OperationalStoreError("operational_event_sequence_mismatch")
    run_bytes = (json.dumps(run, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    event_bytes = "".join(
        json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"
        for event in events
    ).encode("utf-8")
    run_path = main_root / "data/producer/runs" / run_id / "run.json"
    events_path = main_root / "data/producer/runs" / run_id / "events.jsonl"
    _atomic_write(run_path, run_bytes)
    _atomic_write(events_path, event_bytes)

    task_path = main_root / "data/producer/tehtava.json"
    if not task_path.is_file():
        raise OperationalStoreError("active_task_file_missing")
    try:
        task = json.loads(task_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise OperationalStoreError("active_task_file_unreadable") from error
    if not isinstance(task, dict) or task.get("run_id") != run_id:
        raise OperationalStoreError("active_task_file_run_mismatch")
