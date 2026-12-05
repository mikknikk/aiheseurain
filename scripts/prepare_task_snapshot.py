#!/usr/bin/env python3
"""Create the immutable instance snapshot used to validate an active task."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def git_output(instance_root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(instance_root), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def prepare_snapshot(
    instance_root: Path,
    software_revision: str,
    revisions_output: Path,
    snapshot_root: Path,
) -> Path:
    instance_root = instance_root.resolve()
    task_path = instance_root / "data/producer/tehtava.json"
    current_revision = git_output(instance_root, "rev-parse", "HEAD")
    validation_root = instance_root
    instance_revision = current_revision

    if task_path.is_file():
        task = json.loads(task_path.read_text(encoding="utf-8"))
        instance_revision = task["instance_revision"]
        git_output(instance_root, "cat-file", "-e", f"{instance_revision}^{{commit}}")

        if snapshot_root.exists():
            shutil.rmtree(snapshot_root)
        snapshot_root.mkdir(parents=True)
        archive = subprocess.run(
            ["git", "-C", str(instance_root), "archive", instance_revision],
            check=True,
            capture_output=True,
        )
        import tarfile
        import io

        with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:") as bundle:
            bundle.extractall(snapshot_root, filter="data")

        target_task = snapshot_root / "data/producer/tehtava.json"
        target_task.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(task_path, target_task)

        run_id = task["run_id"]
        source_run = instance_root / "data/producer/runs" / run_id
        if source_run.is_dir():
            target_run = snapshot_root / "data/producer/runs" / run_id
            target_run.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source_run, target_run)

        validation_root = snapshot_root

    revisions_output.parent.mkdir(parents=True, exist_ok=True)
    revisions_output.write_text(
        json.dumps(
            {"software": software_revision, "instance": instance_revision},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        + "\n",
        encoding="utf-8",
    )
    return validation_root


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance-root", type=Path, required=True)
    parser.add_argument("--software-revision", required=True)
    parser.add_argument("--revisions-output", type=Path, required=True)
    parser.add_argument("--snapshot-root", type=Path, required=True)
    args = parser.parse_args()

    validation_root = prepare_snapshot(
        args.instance_root,
        args.software_revision,
        args.revisions_output,
        args.snapshot_root,
    )
    print(validation_root)


if __name__ == "__main__":
    main()
