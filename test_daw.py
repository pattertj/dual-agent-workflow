import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parent
CONFIG = """schema = 1

[workflow]
high_stakes = "payments"
tracker = "GitHub via gh"
base_branch = "develop"

[gates]
test = "make test"
lint = "make lint"

[models]
frontend = "neon"
frontend_reviewer = "astra"
"""


class Project(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.config = self.root / ".dual-agent.toml"
        self.config.write_text(CONFIG)
        self.policy = self.root / "AGENTS.md"

    def daw(self, *args, expected=0, **env):
        result = subprocess.run(
            [sys.executable, "-B", SOURCE / "daw", *args],
            cwd=self.root, text=True, capture_output=True, stdin=subprocess.DEVNULL,
            env={**os.environ, **env},
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_preview_update_and_conflict(self):
        self.daw("init", "--yes")
        self.assertIn("origin/develop", (self.root / "agent-workflow/merge.md").read_text())
        self.config.write_text(CONFIG.replace("make test", "test-all"))
        self.assertIn("+", self.daw("diff", expected=1))
        self.assertIn("make test", self.policy.read_text())
        self.daw("update", "--yes")
        self.assertIn("test-all", self.policy.read_text())
        self.assertIn("match", self.daw("diff"))
        self.policy.write_text("local policy")
        self.assertIn("conflict", self.daw("update", "--yes", expected=2))
        self.assertEqual(self.policy.read_text(), "local policy")

    def test_doctor_reports_missing_tools_and_drift(self):
        self.daw("init", "--yes")
        env = {"PATH": "", "HOME": str(self.root)}
        output = self.daw("doctor", expected=1, **env)
        for tool in ("codex", "claude", "agy"):
            self.assertIn(f"FAIL {tool}", output)
        self.assertIn("tdd", output)
        (self.root / "agent-roles/reviewer.md").unlink()
        self.assertIn("agent-roles/reviewer.md", self.daw("doctor", expected=1, **env))

    def test_profiles_modules_and_fallback(self):
        self.config.write_text(CONFIG.replace("[workflow]", '[workflow]\nprofile = "lightweight"')
                               + '\n[fallbacks]\nbackend = ["neon"]\n')
        self.daw("init", "--yes")
        routing = (self.root / "agent-workflow/routing.md").read_text()
        self.assertIn("lightweight", routing)
        self.assertIn("gemini-4-neon", routing)
        self.assertLess(len(self.policy.read_text().splitlines()), 100)
        self.assertIn('"reviewer": "neon"', self.daw("route", "backend", "--unavailable", "opus"))
        self.daw("route", "backend", "--author", "neon", "--unavailable", "opus", expected=2)
        self.config.write_text(self.config.read_text().replace('["neon"]', '["sol"]'))
        self.assertIn("vendor", self.daw("diff", expected=2))

    def test_strict_and_high_risk_controls(self):
        import json
        for profile in ("lightweight", "standard", "strict"):
            self.config.write_text(CONFIG.replace("[workflow]", f'[workflow]\nprofile = "{profile}"'))
            high = json.loads(self.daw("route", "high_stakes"))
            self.assertTrue(high["human_approval"])
            self.assertEqual(high["axes"], ["correctness", "spec", "standards"])
            ordinary = json.loads(self.daw("route", "backend"))
            self.assertEqual(ordinary["human_approval"], profile == "strict")
            self.assertEqual(len(ordinary["axes"]), {"lightweight": 1, "standard": 2, "strict": 3}[profile])
