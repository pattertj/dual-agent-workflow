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
        self.assertIn("**Work quietly.**", self.policy.read_text())
        engineer = (self.root / "agent-roles/engineer.md").read_text()
        for heading in ("## Reuse before you write", "### Reuse", "### Friction"):
            self.assertIn(heading, engineer.splitlines())
        checklist, session = (self.root / "agent-workflow/merge.md").read_text().split("## Landing the Plane")
        self.assertLess(checklist.index("**Friction saved.**"), checklist.index("**Squash-merge.**"))
        self.assertIn("| What was slow or repeated | Time lost | Blocked work? (yes/no) | Likely cause |", engineer)
        self.assertIn("`### Friction`", routing)
        self.assertIn("**Review friction**", session)
        self.assertIn('"reviewer": "neon"', self.daw("route", "backend", "--unavailable", "opus"))
        self.daw("route", "backend", "--author", "neon", "--unavailable", "opus", expected=2)
        self.config.write_text(self.config.read_text().replace('["neon"]', '["astra"]'))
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

    def test_unsupported_versions_and_unknown_fields_do_not_write(self):
        for bad in (CONFIG.replace("schema = 1", "schema = 2"), CONFIG + 'fronend = "astra"\n'):
            self.config.write_text(bad)
            self.daw("init", "--yes", expected=2)
            self.assertFalse(self.policy.exists())
        self.config.write_text(CONFIG)
        self.daw("init", "--yes")
        original = self.policy.read_bytes()
        lock = self.root / ".dual-agent.lock"
        lock.write_text('{"version":"99.0.0","files":{}}')
        self.assertIn("newer", self.daw("update", "--yes", expected=2))
        self.assertEqual(self.policy.read_bytes(), original)

    def test_removed_provider_and_upgrade_conflict(self):
        self.daw("init", "--yes")
        guide = self.root / "agent-workflow/providers/antigravity.md"
        guide.write_text("project instructions")
        self.config.write_text(CONFIG.replace("neon", "opus"))
        self.daw("update", "--yes", expected=2)
        self.assertEqual(guide.read_text(), "project instructions")
        self.assertIn("gemini-4-neon", (self.root / "agent-workflow/routing.md").read_text())
        guide.unlink()
        self.daw("update", "--yes")
        self.assertFalse(guide.exists())
        self.assertIn("match", self.daw("diff"))

    def test_doctor_checks_model_listing(self):
        self.daw("init", "--yes")
        for tool in ["agy", "codex", "claude"]:
            path = self.root / tool
            path.write_text("#!/bin/sh\necho '{\"loggedIn\": true}'\n")
            path.chmod(0o755)
        result = self.daw("doctor", PATH=str(self.root), expected=1)
        self.assertIn("FAIL gemini-4-neon", result)
        (self.root / "agy").write_text("#!/bin/sh\necho 'Gemini 4 Neon'\n")
        result = self.daw("doctor", PATH=str(self.root))
        self.assertIn("OK   gemini-4-neon", result)

    def test_review_defaults_and_overrides(self):
        import json
        for profile, defaults in (("lightweight", (90, 1, 2)), ("standard", (85, 1, 3)), ("strict", (80, 2, 4))):
            self.config.write_text(CONFIG.replace("[workflow]", f'[workflow]\nprofile = "{profile}"'))
            for work, expected in (("backend", defaults), ("high_stakes", (80, 2, 5))):
                review = json.loads(self.daw("route", work))["review"]
                self.assertEqual((review["confidence_floor"], review["minimum_rounds"],
                                  review["maximum_rounds"]), expected)
        self.config.write_text(CONFIG + """
[review]
confidence_floor = 91
allow_risk_acceptance = false
[review.high_stakes]
maximum_rounds = 4
[fallbacks]
high_stakes = ["neon"]
""")
        high = json.loads(self.daw("route", "high_stakes", "--previous-reviewer", "opus"))
        self.assertEqual(high["reviewer"], "neon")
        self.assertEqual(high["mode"], "delta")
        self.assertEqual(high["axes"], ["correctness"])
        delta = json.loads(self.daw("route", "high_stakes", "--previous-reviewer", "opus",
                                    "--fixed-axis", "standards"))
        self.assertEqual(delta["axes"], ["correctness", "standards"])
        self.assertFalse(high["review"]["allow_risk_acceptance"])
        self.assertEqual(high["review"]["maximum_rounds"], 4)
        self.assertEqual(json.loads(self.daw("route", "backend"))["review"]["confidence_floor"], 91)
        for option in ("confidence_floor = 101", "maximum_rounds = false", "minimum_rounds = 4",
                       'minimum_blocking_severity = "nit"', "high_stakes.require_human_approval = false"):
            self.config.write_text(CONFIG + "\n[review]\n" + option)
            self.daw("route", "backend", expected=2)

    def test_wizard_saves_custom_rounds_and_thresholds(self):
        import tomllib
        self.config.unlink()
        answers = ["payments", "GitHub", "make test", "none", "make lint", "", ""]
        answers.extend([""] * 14)  # ten model selections and four fallback lists
        answers += ["y", "89", "2", "4", "", "", "", "false", "", ""]
        answers += ["80", "2", "6", "", "", "", "", "", "", "y"]
        result = subprocess.run(
            [sys.executable, "-B", SOURCE / "daw", "init"], cwd=self.root, text=True,
            input="\n".join(answers) + "\n", capture_output=True, env={**os.environ, "PATH": ""},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        values = tomllib.loads(self.config.read_text())["review"]
        self.assertEqual(values["confidence_floor"], 89)
        self.assertFalse(values["allow_risk_acceptance"])
        self.assertEqual(values["high_stakes"]["maximum_rounds"], 6)
        policy = (self.root / "agent-workflow/review.md").read_text()
        self.assertIn("| maximum_rounds | 4 | 6 |", policy)
        self.assertIn("| major threshold | 89 | 80 |", policy)

    def test_orchestrator_polish_route(self):
        import json
        flags = ("--previous-reviewer", "opus", "--orchestrator-polish")
        route = json.loads(self.daw("route", "backend", *flags))
        self.assertEqual(route["authors"], ["opus"])
        self.assertEqual(route["reviewer"], "astra")
        self.assertEqual(route["axes"], ["correctness"])
        self.assertTrue(route["polish_only"])
        self.daw("route", "backend", "--orchestrator-polish", expected=2)
        self.daw("route", "high_stakes", *flags, expected=2)
        for option in (("--author", "astra"), ("--fixed-axis", "correctness"), ("--unavailable", "astra")):
            self.daw("route", "backend", *flags, *option, expected=2)
        self.config.write_text(CONFIG.replace("[workflow]", '[workflow]\nprofile = "strict"'))
        self.daw("route", "backend", *flags, expected=2)

    def test_reviewer_checklists(self):
        self.daw("init", "--yes")
        for path in ("agent-roles/reviewer.md", ".claude/agents/reviewer.md"):
            with self.subTest(path=path):
                contract = (self.root / path).read_text()
                self.assertIn("every PR body claim", contract)
                self.assertIn("recorded evidence", contract)
                self.assertIn("docs, policy files and runbooks", contract)
                self.assertIn("same PR", contract)

    def test_claude_role_selection_and_fallback(self):
        import json
        self.config.write_text(CONFIG.replace("neon", "sonnet"))
        self.daw("init", "--yes")
        agents = self.root / ".claude/agents"
        self.assertIn("model: claude-opus-5-6\n", (agents / "architect.md").read_text())
        self.assertIn("model: claude-sonnet-5-6\n", (agents / "engineer.md").read_text())
        self.assertIn("model: claude-opus-5-6\n", (agents / "reviewer.md").read_text())
        self.config.write_text(self.config.read_text() + '\n[fallbacks]\nbackend = ["sonnet"]\n')
        self.daw("update", "--yes")
        self.assertIn("model: inherit\n", (agents / "reviewer.md").read_text())
        route = json.loads(self.daw("route", "backend", "--unavailable", "opus"))
        self.assertEqual(route["reviewer"], "sonnet")
        self.assertIn("independent", self.daw("route", "backend", "--author", "sonnet", expected=2))
        self.assertIn("match", self.daw("diff"))

    def test_claude_vendor_conflicts(self):
        for choices in ('frontend = "opus"\nfrontend_reviewer = "sonnet"',
                        'frontend = "sonnet"\nfrontend_reviewer = "opus"',
                        'frontend = "sonnet"\nfrontend_reviewer = "astra"\n[fallbacks]\nfrontend = ["opus"]'):
            with self.subTest(choices=choices):
                self.config.write_text(CONFIG.split("[models]")[0] + "[models]\n" + choices)
                self.assertIn("different vendor", self.daw("init", "--yes", expected=2))
                self.assertFalse(self.policy.exists())

    def test_sonnet_as_only_claude_fallback(self):
        self.config.write_text(CONFIG + '''orchestrator = "astra"
architect = "astra"
high_stakes_reviewer = "neon"
backend_reviewer = "neon"
mechanical_reviewer = "neon"
[fallbacks]
backend = ["sonnet"]
''')
        self.daw("init", "--yes")
        reviewer = self.root / ".claude/agents/reviewer.md"
        self.assertIn("model: claude-sonnet-5-6\n", reviewer.read_text())
        self.assertIn('"reviewer": "sonnet"', self.daw("route", "backend", "--unavailable", "neon"))
        self.config.write_text(self.config.read_text().split("[fallbacks]")[0])
        self.daw("update", "--yes")
        self.assertFalse(reviewer.exists())

    def test_claude_reviewer_includes_orchestrator_comment_route(self):
        self.config.write_text(CONFIG.replace("neon", "sonnet") + 'orchestrator = "astra"\n')
        self.daw("init", "--yes")
        reviewer = self.root / ".claude/agents/reviewer.md"
        self.assertIn("model: inherit\n", reviewer.read_text())
        route = self.daw("route", "frontend", "--previous-reviewer", "astra", "--orchestrator-polish")
        self.assertIn('"reviewer": "sonnet"', route)

    def test_legacy_codex_settings(self):
        old = CONFIG.replace('frontend_reviewer = "astra"', 'frontend_reviewer = "sol"')
        old += '\n[fallbacks]\nfrontend = ["astra", "opus"]\n'
        self.config.write_text(old)
        self.assertIn("WARN legacy sol settings use astra", self.daw("init", "--yes"))
        self.assertEqual(self.config.read_text(), old)
        self.assertIn('"reviewer": "astra"', self.daw("route", "frontend"))
        routing = (self.root / "agent-workflow/routing.md").read_text()
        self.assertIn("- Frontend: claude-opus-5-6", routing.splitlines())
        self.assertIn('"reviewer": "opus"', self.daw("route", "frontend", "--unavailable", "astra"))
        self.config.write_text(old.replace('["astra", "opus"]', '["sol", "opus"]'))
        self.assertIn("duplicate reviewer", self.daw("route", "frontend", expected=2))
        self.config.write_text(CONFIG.replace('frontend_reviewer = "astra"', 'frontend_reviewer = "opus"')
                               + '\n[fallbacks]\nfrontend = ["sol"]\n')
        self.assertIn('"reviewer": "astra"', self.daw("route", "frontend", "--unavailable", "opus"))
