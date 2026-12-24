"""Exercise releases from local Git history. CI fetches the pinned commits."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

from policy import MODELS, PROFILES, ROUTES, validate

SOURCE = Path(__file__).resolve().parent
RELEASES = {
    "1.3.0": "fd09dffe627c1042fbccb6afeead85c9b346eba2",
    "1.2.0": "e1a34493e1a92ab2109eec0357a22c13deda8bd4",
    "1.1.0": "ad4b3df284496d60b422fd420c7ee09dc5d08cb1",
    "1.0.0": "bc938450ff1b8c8e7bb86410136e91335f1811ae",
    "0.4.0": "5768df15041d179b631082be95f6e18c673bf3d5",
    "0.5.0": "e64e17a9a3bb11381f3003a515657d7330bc840d",
    "0.6.0": "b0742a0bd377ce7a74149cf5e2c8d36c7ff67214",
    "0.7.0": "0053b89ec8218d477a0038929a6234ccc265330b",
}


class Compatibility(unittest.TestCase):
    def test_public_schema(self):
        schema = json.loads((SOURCE / "dual-agent.schema.json").read_text())
        validate(tomllib.loads((SOURCE / ".dual-agent.toml").read_text()))
        self.assertEqual(set(schema["$defs"]["model"]["enum"]), set(MODELS))
        fields = schema["properties"]
        profiles = fields["workflow"]["properties"]["profile"]["enum"]
        self.assertEqual(set(profiles), set(PROFILES))
        for key, _, default, _, reviewer, _ in ROUTES:
            self.assertEqual(fields["models"]["properties"][key]["default"], default)
            if reviewer:
                self.assertEqual(fields["models"]["properties"][key + "_reviewer"]["default"], reviewer)
                self.assertIn(key, fields["fallbacks"]["properties"])

    def test_upgrade_from_releases(self):
        if not (SOURCE / ".git").exists():
            self.skipTest("release checkout needs git history")
        with tempfile.TemporaryDirectory() as tmp:
            for version, commit in RELEASES.items():
                result = subprocess.run(["git", "cat-file", "-e", commit], cwd=SOURCE,
                                        stderr=subprocess.DEVNULL)
                if result.returncode and not os.environ.get("GITHUB_ACTIONS"):
                    self.skipTest("fetch release history for upgrade tests")
                folder = Path(tmp) / version
                folder.mkdir()
                archive = subprocess.check_output(["git", "archive", commit], cwd=SOURCE)
                subprocess.run(["tar", "-x", "-C", folder], input=archive, check=True)
            for version in RELEASES:
                with self.subTest(version=version):
                    self.upgrade(Path(tmp), version)

    def upgrade(self, tmp, version):
        project = tmp / ("project-" + version)
        project.mkdir()
        config = project / ".dual-agent.toml"
        answers = "payments\nGitHub\nmake test\nnone\nmake lint\n" + "\n" * 10 + "y\n"

        def cli(script, *args, cwd=project):
            result = subprocess.run([sys.executable, "-B", script, *args], cwd=cwd,
                                    env={**os.environ, "PATH": ""}, input=answers,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        if version == "0.4.0":
            cli(tmp / version / "adopt.py", ".")
            cli(tmp / "0.5.0" / "daw", "init")
        else:
            config.write_text('''schema = 1
[workflow]
high_stakes = "payments"
tracker = "GitHub"
[gates]
test = "make test"
lint = "make lint"
[models]
backend = "sol" # local selection
''')
            cli(tmp / version / "daw", "init", "--yes")
        if version in ("1.1.0", "1.2.0", "1.3.0"):
            cli(SOURCE / "daw", "verify", tmp / version / "examples/review.json",
                "--head", "2" * 40, "--issue", "42", cwd=tmp / version)
        original = config.read_bytes()
        cli(SOURCE / "daw", "update", "--yes")
        cli(SOURCE / "daw", "diff")
        self.assertEqual(config.read_bytes(), original)
        routing = (project / "agent-workflow/routing.md").read_text()
        self.assertIn("claude-opus-5-6", routing)
        if version != "0.4.0":
            self.assertIn("| Routine backend | `gpt-6.3-astra`", routing)
        for path in project.rglob("*.md"):
            self.assertNotIn("{{", path.read_text())
