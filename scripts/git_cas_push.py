"""Tee instanssin main-haaraan fast-forward/CAS-suojattu päivitys.

Työnkulku muodostaa commitin vasta odotetun HEAD-revision pohjalta.
Tämä apuskripti varmistaa vielä ennen pushia, että commit jatkaa kyseistä
revisiota, ja pyytää GitHubilta päivityksen vain jos etähaara on yhä sama.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path


SHA = re.compile(r"^[0-9a-f]{40}$")


def compare_and_swap_push(
    expected_head: str, remote: str = "origin", branch: str = "main",
    cwd: Path | None = None,
) -> bool:
    """Palauta True vain, jos odotettu HEAD oli yhä etähaaran kärjessä."""
    if not SHA.fullmatch(expected_head):
        raise ValueError("expected_head ei ole kelvollinen 40-merkkinen commit-SHA.")
    local_head = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        check=True, capture_output=True, text=True, cwd=cwd,
    ).stdout.strip()
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", expected_head, local_head],
        capture_output=True, cwd=cwd,
    )
    if ancestor.returncode != 0:
        return False
    result = subprocess.run(
        [
            "git", "push",
            f"--force-with-lease=refs/heads/{branch}:{expected_head}",
            remote,
            f"HEAD:refs/heads/{branch}",
        ],
        capture_output=True,
        text=True,
        cwd=cwd,
    )
    if result.returncode != 0:
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")
        return False
    return True


def main() -> int:
    """Käsittele yhden atomisen instanssipäivityksen CAS-push."""
    parser = argparse.ArgumentParser(description="Tee fast-forward/CAS-suojattu Git-päivitys.")
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--branch", default="main")
    args = parser.parse_args()
    try:
        if compare_and_swap_push(args.expected_head, args.remote, args.branch):
            print("CAS-päivitys onnistui.")
            return 0
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"CAS-päivitys epäonnistui: {error}", file=sys.stderr)
        return 2
    print("CAS-konflikti: etähaara muuttui tai commit ei jatka odotettua HEADia.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
