import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "dispatch_queue_check.sh"


class ExternalCronTriggerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.env_file = self.root / "aiheseurain.env"
        self.fake_bin = self.root / "bin"
        self.fake_bin.mkdir()
        self.args_file = self.root / "curl-args.txt"
        self.curl = self.fake_bin / "curl"
        self.curl.write_text(
            "#!/bin/sh\n"
            "printf '%s\\n' \"$@\" >> \"$CURL_ARGS_FILE\"\\n"
            "printf '%s\\n' '--DISPATCH-END--' >> \"$CURL_ARGS_FILE\"\\n"
            "printf '204'\n",
            encoding="utf-8",
        )
        self.curl.chmod(0o700)
        self.write_env()
        self.env = os.environ.copy()
        self.env.update({
            "AIHESEURAIN_ENV_FILE": str(self.env_file),
            "CURL_ARGS_FILE": str(self.args_file),
            "PATH": f"{self.fake_bin}:{self.env.get('PATH', '')}",
        })

    def write_env(self, extra=""):
        self.env_file.write_text(
            "GITHUB_TOKEN=test-token\n"
            "GITHUB_REPOSITORY=mikknikk/aiheseuranta\n"
            "GITHUB_WORKFLOW=queue-check.yml\n"
            "GITHUB_BRANCH=main\n"
            "GITHUB_API_URL=https://api.github.com/\n"
            + extra,
            encoding="utf-8",
        )
        self.env_file.chmod(0o600)

    def run_script(self):
        return subprocess.run(
            ["sh", str(SCRIPT)],
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_dispatch_uses_configured_repository_and_returns_success(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.args_file.read_text(encoding="utf-8")
        self.assertIn(
            "https://api.github.com/repos/mikknikk/aiheseuranta/actions/workflows/queue-check.yml/dispatches",
            args,
        )
        self.assertIn(
            "https://api.github.com/repos/mikknikk/aiheseuranta/actions/workflows/publish-pages.yml/dispatches",
            args,
        )
        self.assertNotIn("test-token", args)
        self.assertIn('{"ref":"main","inputs":{"trigger_type":"scheduled"}}', args)
        self.assertIn('{"ref":"main","inputs":{"confirm_publication":true}}', args)
        self.assertEqual(args.count("--DISPATCH-END--"), 2)
        self.assertIn("2022-11-28", args)

    def test_rejects_environment_file_with_group_or_other_permissions(self):
        self.env_file.chmod(0o640)
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("käyttöoikeuksien tulee olla 600", result.stderr)
        self.assertFalse(self.args_file.exists())

    def test_rejects_invalid_repository_before_calling_curl(self):
        self.write_env('GITHUB_REPOSITORY=not-a-repository\n')
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GITHUB_REPOSITORY", result.stderr)
        self.assertFalse(self.args_file.exists())


if __name__ == "__main__":
    unittest.main()
