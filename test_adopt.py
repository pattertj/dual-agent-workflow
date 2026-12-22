"""Exercise the setup wizard through its command-line interface."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("adopt.py").resolve()


class AdoptionTests(unittest.TestCase):
    def setUp(self):
        project = tempfile.TemporaryDirectory()
        self.addCleanup(project.cleanup)
        self.root = Path(project.name)
        self.policy = self.root / "AGENTS.md"

    def wizard(self, models=None, integration="none", confirm="y", expected=0):
        answers = ["payments", "GitHub Issues via gh", "make test", integration, "make lint"]
        answers.extend(models or [""] * 10)
        answers.append(confirm)
        result = subprocess.run(
            [sys.executable, SCRIPT, self.root],
            input="\n".join(answers) + "\n",
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_defaults_and_repeat_install(self):
        output = self.wizard()
        self.assertNotRegex(output, r"\bsol\b")
        policy = self.policy.read_text()
        self.assertNotIn("{{", policy)
        self.assertNotIn("- Integration:", policy)
        self.assertIn("Full suite: `make test`", policy)
        self.assertIn("Lint: `make lint`", policy)
        policy = (self.root / "agent-workflow/routing.md").read_text()
        self.assertIn("| Frontend | `claude-opus-5-6` | `xhigh` | `gpt-6.3-astra`", policy)
        for work in ("High-stakes backend", "Routine backend", "Mechanical"):
            self.assertIn(f"| {work} | `gpt-6.3-astra`", policy)
        for role in ("architect", "engineer", "reviewer"):
            self.assertTrue((self.root / ".claude/agents" / f"{role}.md").is_file())
            self.assertNotIn("{{", (self.root / "agent-roles" / f"{role}.md").read_text())
        self.assertIn("All files match", self.wizard())

    def test_google_and_codex_only(self):
        models = ["neon", "astra", "neon", "astra", "astra", "neon",
                  "astra", "neon", "astra", "neon"]
        self.wizard(models, integration="make integration")
        policy = self.policy.read_text()
        self.assertIn("Integration: `make integration`", policy)
        policy = (self.root / "agent-workflow/routing.md").read_text()
        self.assertIn("| Orchestration | `gemini-4-neon`", policy)
        self.assertIn("| Planning | `gpt-6.3-astra`", policy)
        policy = (self.root / "agent-workflow/routing.md").read_text()
        self.assertIn("| Frontend | `gemini-4-neon` | `xhigh` | `gpt-6.3-astra`", policy)
        self.assertIn("| Routine backend | `gpt-6.3-astra` | `high` | `gemini-4-neon`", policy)
        self.assertFalse((self.root / ".claude").exists())

    def test_same_provider_rejected_even_across_models(self):
        output = self.wizard(["", "", "opus", "sonnet", "neon"] + [""] * 6)
        self.assertIn("different vendor", output)
        policy = (self.root / "agent-workflow/routing.md").read_text()
        self.assertIn("| Frontend | `claude-opus-5-6` | `xhigh` | `gemini-4-neon`", policy)

    def test_decline_and_conflicts_leave_project_intact(self):
        self.wizard(confirm="")
        self.assertEqual(list(self.root.iterdir()), [])
        self.policy.write_text("local rules")
        self.wizard(expected=1)
        self.assertEqual(self.policy.read_text(), "local rules")
        self.assertEqual(list(self.root.iterdir()), [self.policy])

    def test_claude_import_and_symlinks(self):
        pointer = self.root / "CLAUDE.md"
        pointer.write_text("project notes")
        self.wizard(expected=1)
        self.assertFalse(self.policy.exists())
        pointer.write_text("project notes\n@AGENTS.md\n")
        link = self.root / ".claude"
        link.symlink_to(self.root, target_is_directory=True)
        self.wizard(expected=1)
        self.assertFalse(self.policy.exists())
        link.unlink()
        self.wizard()
        self.assertEqual(pointer.read_text(), "project notes\n@AGENTS.md\n")

    def test_sonnet_as_only_claude_model(self):
        choices = ["sonnet", "sonnet", "sonnet", "astra"] + ["astra", "sonnet"] * 3
        output = self.wizard(choices)
        self.assertIn("claude-sonnet-5-6", output)
        routing = (self.root / "agent-workflow/routing.md").read_text()
        self.assertIn("| Planning | `claude-sonnet-5-6`", routing)
        self.assertNotIn("claude-opus", routing)
        self.assertTrue((self.root / "agent-workflow/providers/claude.md").is_file())
        for role in ("architect", "engineer", "reviewer"):
            agent = (self.root / ".claude/agents" / f"{role}.md").read_text()
            self.assertIn("model: claude-sonnet-5-6\n", agent)
        (self.root / "CLAUDE.md").write_text("missing import")
        self.wizard(expected=1)
