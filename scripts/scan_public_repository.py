"""Scan every reachable instance-repository revision for sensitive content."""
from __future__ import annotations

import argparse
import fnmatch
from datetime import date
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.v2_receiver import SECRET_PATTERNS, _scan_structured  # noqa: E402

HETU = re.compile(rb"(?<![A-Z0-9])(\d{2})(\d{2})(\d{2})([+A-])(\d{3})([0-9A-Y])(?![A-Z0-9])", re.IGNORECASE)
HETU_CHECKSUM_ALPHABET = "0123456789ABCDEFHJKLMNPRSTUVWXY"
EMAIL = re.compile(rb"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
FINNISH_PHONE = re.compile(
    rb"(?<![A-Z0-9])(?:\+358[\s().-]?(?:4\d|[1-9])[\s().-]?\d{6,8}|"
    rb"0(?:4\d|[1-9])[\s().-]\d{6,8}|0(?:4\d|[1-9])[\s().-]\d{3,4}[\s().-]\d{3,4})(?![A-Z0-9])",
    re.IGNORECASE,
)
PRIVATE_URL = re.compile(
    rb"(?i)\bhttps?://(?:localhost|127(?:\.\d{1,3}){3}|10(?:\.\d{1,3}){3}|"
    rb"192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?::\d+)?"
)
PLACEHOLDER_EMAIL_DOMAINS = (b"example.com", b"example.org", b"example.net", b"invalid")
BOT_EMAIL = b"github-actions[bot]@users.noreply.github.com"


class ScanError(ValueError):
    """The public repository cannot pass the security scan."""


def git(repo: Path, *args: str, check: bool = True) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and result.returncode:
        raise ScanError("git_operation_failed:" + args[0])
    return result.stdout


def load_policy(path: Path, repository: str) -> dict[str, list[str]]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ScanError("invalid_path_policy") from error
    if not isinstance(value, dict) or value.get("schema_version") != "1.0.0":
        raise ScanError("unsupported_path_policy")
    branches = value.get("branches")
    if not isinstance(branches, dict) or not branches:
        raise ScanError("path_policy_branches_missing")
    normalized: dict[str, list[str]] = {}
    for branch, patterns in branches.items():
        if not isinstance(branch, str) or not branch or not isinstance(patterns, list) or not patterns:
            raise ScanError("invalid_path_policy_branch")
        if not all(isinstance(item, str) and item and not item.startswith("/") and ".." not in item.split("/") for item in patterns):
            raise ScanError("invalid_path_policy_pattern")
        normalized[branch] = patterns
    return normalized


def _branch_names(repo: Path) -> set[str]:
    raw = git(repo, "for-each-ref", "--format=%(refname:strip=3)", "refs/remotes/origin")
    return {line.decode("utf-8") for line in raw.splitlines() if line and line != b"HEAD"}


def _tree_entries(repo: Path, commit: str) -> list[tuple[str, str, str, str]]:
    raw = git(repo, "ls-tree", "-r", "-z", "--full-tree", commit)
    entries: list[tuple[str, str, str, str]] = []
    for item in raw.split(b"\0"):
        if not item:
            continue
        try:
            metadata, path_bytes = item.split(b"\t", 1)
            mode, kind, object_id = metadata.decode("ascii").split(" ")
            path = path_bytes.decode("utf-8")
        except (ValueError, UnicodeDecodeError) as error:
            raise ScanError("unreadable_git_tree_entry") from error
        entries.append((mode, kind, object_id, path))
    return entries


def _has_valid_hetu(data: bytes) -> bool:
    for match in HETU.finditer(data):
        day, month, year, century, individual, checksum = match.groups()
        full_year = {b"+": 1800, b"-": 1900, b"A": 2000}[century.upper()] + int(year)
        try:
            date(full_year, int(month), int(day))
        except ValueError:
            continue
        check_value = int(day + month + year + individual) % 31
        if HETU_CHECKSUM_ALPHABET[check_value] == checksum.decode("ascii").upper():
            return True
    return False


def _scan_blob(data: bytes, paths: set[str], object_id: str) -> list[dict[str, str]]:
    if b"\x00" in data:
        return [{"severity": "high", "code": "unscannable_binary_blob", "blob": object_id, "path": sorted(paths)[0]}]
    if data.startswith(b"version https://git-lfs.github.com/spec/v1"):
        return [{"severity": "high", "code": "git_lfs_content_unscanned", "blob": object_id, "path": sorted(paths)[0]}]
    findings: list[dict[str, str]] = []
    for pattern, severity, code in SECRET_PATTERNS:
        if pattern.search(data):
            findings.append({"severity": severity, "code": code, "blob": object_id, "path": sorted(paths)[0]})
    for pattern, code in (
        (FINNISH_PHONE, "personal_phone_number"),
        (PRIVATE_URL, "private_network_url"),
    ):
        if pattern.search(data):
            findings.append({"severity": "high", "code": code, "blob": object_id, "path": sorted(paths)[0]})
    if _has_valid_hetu(data):
        findings.append({"severity": "high", "code": "finnish_personal_identity_code", "blob": object_id, "path": sorted(paths)[0]})
    for match in EMAIL.finditer(data):
        address = match.group(0).lower()
        if address == BOT_EMAIL or any(domain in address for domain in PLACEHOLDER_EMAIL_DOMAINS):
            continue
        findings.append({"severity": "high", "code": "personal_email_address", "blob": object_id, "path": sorted(paths)[0]})
        break
    # Vastaanottimen karanteeniin siirtämä virheellinen delivery-envelope säilyy
    # muuttumattomana historiassa. Sen JSON-syntaksin tarkisti jo vastaanotin;
    # historiallinen raakasisältö skannataan silti yllä salaisuuksien varalta.
    quarantined_delivery_envelope = any(
        re.fullmatch(r"quarantine/[^/]+/[^/]+/delivery\\.json", path)
        for path in paths
    )
    structured_paths = [path for path in paths if path.lower().endswith((".json", ".jsonl"))]
    for path in structured_paths:
        try:
            decoded = data.decode("utf-8")
            if path.lower().endswith(".jsonl"):
                structured_values = [json.loads(line) for line in decoded.splitlines() if line.strip()]
            else:
                structured_values = [json.loads(decoded)]
        except (UnicodeDecodeError, json.JSONDecodeError):
            if quarantined_delivery_envelope and path.lower().endswith("/delivery.json"):
                continue
            findings.append({"severity": "high", "code": "unparseable_structured_content", "blob": object_id, "path": path})
            continue
        for structured in structured_values:
            for finding in _scan_structured(structured):
                findings.append({
                    "severity": "high",
                    "code": finding["code"],
                    "blob": object_id,
                    "path": path,
                })
    return findings


def scan_repository(repo: Path, policy_path: Path, repository: str) -> dict[str, Any]:
    if not (repo / ".git").exists():
        raise ScanError("instance_checkout_is_not_git_repository")
    policy = load_policy(policy_path, repository)
    actual_branches = _branch_names(repo)
    expected_branches = set(policy)
    if actual_branches != expected_branches:
        missing = sorted(expected_branches - actual_branches)
        unexpected = sorted(actual_branches - expected_branches)
        raise ScanError(f"branch_set_mismatch:missing={','.join(missing)}:unexpected={','.join(unexpected)}")

    findings: list[dict[str, str]] = []
    blobs: dict[str, set[str]] = defaultdict(set)
    checked_commits = 0
    checked_paths = 0
    for branch, patterns in sorted(policy.items()):
        ref = f"refs/remotes/origin/{branch}"
        commits = git(repo, "rev-list", ref).decode("ascii").splitlines()
        if not commits:
            raise ScanError("branch_has_no_commits:" + branch)
        for commit_index, commit in enumerate(commits):
            checked_commits += 1
            for mode, kind, object_id, path in _tree_entries(repo, commit):
                checked_paths += 1
                if mode == "120000":
                    findings.append({"severity": "high", "code": "symlink_in_public_repository", "path": path, "branch": branch})
                if mode == "160000" or kind == "commit":
                    findings.append({"severity": "high", "code": "submodule_in_public_repository", "path": path, "branch": branch})
                if mode == "100755":
                    findings.append({"severity": "high", "code": "executable_file_in_instance_repository", "path": path, "branch": branch})
                if kind != "blob":
                    continue
                # The path allowlist governs the current public branch tip.
                # Historical paths are still scanned for sensitive contents below.
                if commit_index == 0 and not any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns):
                    findings.append({"severity": "high", "code": "path_not_allowlisted", "path": path, "branch": branch})
                blobs[object_id].add(path)

    # Include tag-only and any other reachable objects as a defence-in-depth scan.
    all_objects = git(repo, "rev-list", "--objects", "--all", "HEAD").splitlines()
    for entry in all_objects:
        parts = entry.split(b" ", 1)
        if not parts:
            continue
        object_id = parts[0].decode("ascii")
        if len(parts) == 2:
            try:
                blobs[object_id].add(parts[1].decode("utf-8"))
            except UnicodeDecodeError:
                findings.append({"severity": "high", "code": "unreadable_git_object_path", "blob": object_id})

    blob_count = 0
    for object_id, paths in sorted(blobs.items()):
        kind = git(repo, "cat-file", "-t", object_id).decode("ascii").strip()
        if kind != "blob":
            continue
        blob_count += 1
        size_text = git(repo, "cat-file", "-s", object_id).decode("ascii").strip()
        size = int(size_text)
        if size > 10_000_000:
            findings.append({"severity": "high", "code": "blob_size_limit_exceeded", "blob": object_id, "path": sorted(paths)[0]})
            continue
        data = git(repo, "cat-file", "blob", object_id)
        findings.extend(_scan_blob(data, paths, object_id))

    blocking = [item for item in findings if item.get("severity") in {"critical", "high"}]
    branch_revisions = {
        branch: git(repo, "rev-parse", f"refs/remotes/origin/{branch}").decode("ascii").strip()
        for branch in sorted(actual_branches)
    }
    return {
        "repository": repository,
        "branches": sorted(actual_branches),
        "branch_revisions": branch_revisions,
        "commits_checked": checked_commits,
        "tree_paths_checked": checked_paths,
        "unique_blobs_scanned": blob_count,
        "findings": findings,
        "blocking_findings": len(blocking),
        "passed": not blocking,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan all reachable instance Git history and enforce path allowlists.")
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--report", type=Path, help="Write machine-readable scan results to this path.")
    args = parser.parse_args()
    result = scan_repository(args.repo_root, args.policy, args.repository)
    serialized = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(serialized, encoding="utf-8")
    print(serialized, end="")
    if not result["passed"]:
        return 1
    print("Tietoturvaskannaus läpäisty.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ScanError, ValueError) as error:
        raise SystemExit("Tietoturvaskannaus pysäytettiin turvallisesti: " + str(error))
