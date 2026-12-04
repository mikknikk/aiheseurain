"""Validate dependency manifests, workflow action pins, and permissions."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml

PINNED_REQUIREMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*(?:\[[A-Za-z0-9_,.-]+\])?==[A-Za-z0-9][A-Za-z0-9.!+_-]*(?:\s*;.*)?$")
SHA = re.compile(r"^[0-9a-f]{40}$")
DOCKER_DIGEST = re.compile(r"^docker://.+@sha256:[0-9a-f]{64}$")
INTERNAL_MAIN_REUSABLE_WORKFLOW = re.compile(r"^mikknikk/aiheseurain/[.]github/workflows/(?:instance-start|queue-instance|publish-pages-instance|security-audit-instance|receive-v2-instance|orchestrate-v2-instance|approve-v2-warning-instance|archive-terminal-v2-instance)[.]yml@main$")
PERMISSION_VALUES = {"read", "write", "none"}
PERMISSION_SCOPES = {
    "actions", "attestations", "checks", "contents", "deployments", "discussions",
    "id-token", "issues", "packages", "pages", "pull-requests", "repository-projects",
    "security-events", "statuses",
}
UNSUPPORTED_MANIFESTS = {
    "pyproject.toml", "Pipfile", "Pipfile.lock", "poetry.lock", "uv.lock",
    "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
    "Cargo.toml", "Cargo.lock", "go.mod", "go.sum",
}


class SecurityConfigurationError(ValueError):
    """Dependency or workflow configuration is not auditable."""


def dependency_manifests(root: Path) -> list[Path]:
    unsupported = sorted(
        path.relative_to(root).as_posix()
        for name in UNSUPPORTED_MANIFESTS
        for path in root.rglob(name)
        if ".git" not in path.parts and "node_modules" not in path.parts
    )
    if unsupported:
        raise SecurityConfigurationError("unsupported_dependency_manifests:" + ",".join(unsupported))
    return sorted(
        path for path in root.rglob("requirements*.txt")
        if ".git" not in path.parts and "node_modules" not in path.parts
    )


def check_requirements(path: Path) -> list[str]:
    errors: list[str] = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith(("-", "git+", "http:", "https:")) or not PINNED_REQUIREMENT.fullmatch(line):
            errors.append(f"{path.name}:{number}:requirement_not_exactly_pinned")
    return errors


def _check_permissions(value: Any, where: str) -> list[str]:
    if not isinstance(value, dict):
        return [where + ":explicit_permission_map_required"]
    errors: list[str] = []
    for scope, permission in value.items():
        if scope not in PERMISSION_SCOPES:
            errors.append(where + ":unknown_permission_scope:" + str(scope))
        elif permission not in PERMISSION_VALUES:
            errors.append(where + ":invalid_permission_value:" + str(scope))
    return errors


def _check_uses(value: Any, where: str, *, allow_internal_main: bool = False) -> list[str]:
    if not isinstance(value, str) or not value:
        return [where + ":invalid_uses_reference"]
    if value.startswith("./"):
        return []
    reference_value = value.split("#", 1)[0].strip()
    if allow_internal_main and INTERNAL_MAIN_REUSABLE_WORKFLOW.fullmatch(reference_value):
        return []
    if reference_value.startswith("docker://"):
        return [] if DOCKER_DIGEST.fullmatch(reference_value) else [where + ":docker_action_not_digest_pinned"]
    if "@" not in reference_value:
        return [where + ":action_or_reusable_workflow_not_sha_pinned"]
    reference = reference_value.rsplit("@", 1)[1].split()[0]
    if not SHA.fullmatch(reference):
        return [where + ":action_or_reusable_workflow_not_sha_pinned"]
    return []


def check_workflows(root: Path) -> list[str]:
    workflow_dir = root / ".github" / "workflows"
    if not workflow_dir.is_dir():
        return ["workflow_directory_missing:" + str(workflow_dir)]
    files = sorted([*workflow_dir.glob("*.yml"), *workflow_dir.glob("*.yaml")])
    if not files:
        return ["no_workflow_files"]
    errors: list[str] = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        try:
            workflow = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        except (OSError, UnicodeError, yaml.YAMLError):
            errors.append(relative + ":invalid_yaml")
            continue
        if not isinstance(workflow, dict):
            errors.append(relative + ":workflow_must_be_mapping")
            continue
        errors.extend(_check_permissions(workflow.get("permissions"), relative + ":workflow"))
        jobs = workflow.get("jobs", {})
        if not isinstance(jobs, dict) or not jobs:
            errors.append(relative + ":jobs_missing")
            continue
        top_permissions = workflow.get("permissions", {})
        if isinstance(top_permissions, dict) and any(value == "write" for value in top_permissions.values()):
            for job_name, job in jobs.items():
                if isinstance(job, dict) and "permissions" not in job:
                    errors.append(relative + ":job:" + str(job_name) + ":workflow_write_requires_job_permission_map")
        for job_name, job in jobs.items():
            if not isinstance(job, dict):
                errors.append(relative + ":invalid_job:" + str(job_name))
                continue
            if "permissions" in job:
                errors.extend(_check_permissions(job["permissions"], relative + ":job:" + str(job_name)))
            if "uses" in job:
                errors.extend(_check_uses(job["uses"], relative + ":job:" + str(job_name), allow_internal_main=True))
            steps = job.get("steps", [])
            if steps is not None and not isinstance(steps, list):
                errors.append(relative + ":invalid_steps:" + str(job_name))
                continue
            for index, step in enumerate(steps or []):
                if not isinstance(step, dict) or "uses" not in step:
                    continue
                errors.extend(_check_uses(step["uses"], f"{relative}:job:{job_name}:step:{index}"))
    return errors


def audit_repository(root: Path, name: str) -> dict[str, Any]:
    manifests = dependency_manifests(root)
    errors: list[str] = []
    for manifest in manifests:
        errors.extend(check_requirements(manifest))
    errors.extend(check_workflows(root))
    return {
        "repository": name,
        "dependency_manifests": [path.relative_to(root).as_posix() for path in manifests],
        "workflow_errors": [error for error in errors if ":workflow" in error or ":job:" in error or "workflow_" in error or "workflow_directory" in error or "no_workflow" in error],
        "errors": errors,
        "passed": not errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check dependency pins and GitHub Actions security configuration.")
    parser.add_argument("--software-root", type=Path, required=True)
    parser.add_argument("--instance-root", type=Path, required=True)
    parser.add_argument("--report", type=Path, help="Write machine-readable audit results to this path.")
    args = parser.parse_args()
    results = [
        audit_repository(args.software_root, "software"),
        audit_repository(args.instance_root, "instance"),
    ]
    serialized = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(serialized, encoding="utf-8")
    print(serialized, end="")
    if not all(item["passed"] for item in results):
        return 1
    print("Riippuvuus- ja GitHub Actions -määritysten tarkistus läpäisty.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
