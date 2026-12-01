"""Testaa Gitin fast-forward/CAS-kirjoituksen onnistuminen ja kilpailutilanne."""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.git_cas_push import compare_and_swap_push


def git(cwd: Path, *args: str) -> str:
    """Suorita Git-komento testirepositoriossa."""
    result = subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def configure(cwd: Path) -> None:
    """Aseta testirepositorion paikallinen commit-identiteetti."""
    git(cwd, "config", "user.name", "Aiheseurain test")
    git(cwd, "config", "user.email", "test@example.invalid")


class GitCasPushTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.remote = self.root / "remote.git"
        self.repo = self.root / "working"
        self.competitor = self.root / "competitor"
        subprocess.run(["git", "init", "--bare", str(self.remote)], check=True, capture_output=True)
        subprocess.run(["git", "init", "-b", "main", str(self.repo)], check=True, capture_output=True)
        configure(self.repo)
        (self.repo / "seed.txt").write_text("seed\n", encoding="utf-8")
        git(self.repo, "add", "seed.txt")
        git(self.repo, "commit", "-m", "seed")
        git(self.repo, "remote", "add", "origin", str(self.remote))
        git(self.repo, "push", "-u", "origin", "main")
        self.initial_head = git(self.repo, "rev-parse", "HEAD")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_push_succeeds_when_remote_still_has_expected_head(self) -> None:
        (self.repo / "queue.json").write_text("task\n", encoding="utf-8")
        git(self.repo, "add", "queue.json")
        git(self.repo, "commit", "-m", "queue task")
        local_head = git(self.repo, "rev-parse", "HEAD")

        self.assertTrue(compare_and_swap_push(self.initial_head, cwd=self.repo))
        self.assertEqual(git(self.remote, "rev-parse", "refs/heads/main"), local_head)

    def test_competing_push_is_rejected_without_overwriting_remote_head(self) -> None:
        subprocess.run(
            ["git", "clone", "--branch", "main", str(self.remote), str(self.competitor)],
            check=True, capture_output=True,
        )
        configure(self.competitor)
        (self.competitor / "other.txt").write_text("other\n", encoding="utf-8")
        git(self.competitor, "add", "other.txt")
        git(self.competitor, "commit", "-m", "competing update")
        git(self.competitor, "push", "origin", "main")
        competing_head = git(self.remote, "rev-parse", "refs/heads/main")

        (self.repo / "queue.json").write_text("stale task\n", encoding="utf-8")
        git(self.repo, "add", "queue.json")
        git(self.repo, "commit", "-m", "stale queue task")

        self.assertFalse(compare_and_swap_push(self.initial_head))
        self.assertEqual(git(self.remote, "rev-parse", "refs/heads/main"), competing_head)

    def test_non_ancestor_expected_head_is_rejected_before_push(self) -> None:
        git(self.repo, "checkout", "--orphan", "unrelated")
        (self.repo / "unrelated.txt").write_text("unrelated\n", encoding="utf-8")
        git(self.repo, "add", "unrelated.txt")
        git(self.repo, "commit", "-m", "unrelated history")

        self.assertFalse(compare_and_swap_push(self.initial_head))
        self.assertEqual(git(self.remote, "rev-parse", "refs/heads/main"), self.initial_head)


if __name__ == "__main__":
    unittest.main()
