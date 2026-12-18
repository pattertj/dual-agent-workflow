#!/usr/bin/env python3
"""Set up dual-agent-workflow in an existing project worktree."""

import argparse
from pathlib import Path
import re
import sys


SOURCE = Path(__file__).resolve().parent
# A model's provider determines review independence, even across clients.
MODELS = {
    "astra": ("OpenAI", "gpt-6.3-astra"),
    "sol": ("OpenAI", "gpt-6.2-sol"),
    "opus": ("Anthropic", "claude-opus-5-5[1m]"),
    "neon": ("Google", "gemini-4-neon"),
}
ROLES = ("architect", "engineer", "reviewer")


def ask(label):
    while True:
        value = input(f"{label}: ").strip()
        if value and "{{" not in value and "}}" not in value:
            return value
        print("Enter a value without template placeholders.")


def choose(label, default_id, author=None):
    choices = {
        name: model for name, (vendor, model) in MODELS.items()
        if author is None or vendor != MODELS[author][0]
    }
    default = next((name for name, model in choices.items() if model == default_id), None)
    if default is None:
        # The selected author can invalidate the template's default reviewer.
        default = "astra" if "astra" in choices else "opus"
    while True:
        name = input(f"{label} ({'/'.join(choices)}) [{default}]: ").strip().lower() or default
        if name in choices:
            return name
        print("Choose a listed model. Reviewers must come from a different vendor.")


def select_models(policy):
    print("\nChoose models by name. Press Enter to accept each default.")
    for name, (vendor, model) in MODELS.items():
        print(f"  {name:6} {vendor} {model}")

    # Read the defaults directly from the Models table in the manual template.
    start = policy.index("| Orchestration |")
    end = policy.index("\n\n", start)
    rows = []
    selected = set()
    for row in policy[start:end].splitlines():
        work, model, effort, reviewer, review_effort = row.strip("|").strip().split(" | ")
        author = choose(work, model.strip("`"))
        selected.add(author)
        if reviewer != "—":
            review = choose(f"  {work} reviewer", reviewer.strip("`"), author)
            selected.add(review)
            reviewer = f"`{MODELS[review][1]}`"
        rows.append(f"| {work} | `{MODELS[author][1]}` | {effort} | {reviewer} | {review_effort} |")
    table = "\n".join(rows)
    print("\n| Work | Model | Effort | Reviewer | Review effort |")
    print(table)
    return policy[:start] + table + policy[end:], selected


def render():
    policy = (SOURCE / "AGENTS.template.md").read_text(encoding="utf-8")
    values = {
        "HIGH_STAKES_DOMAIN": ask("High-stakes backend area"),
        "TASK_TRACKER": ask("Issue tracker and access method"),
        "TEST_CMD": ask("Full test command"),
        "INTEGRATION_CMD": ask("Integration command (type none if there is no separate tier)"),
        "LINT_CMD": ask("Lint command"),
    }
    policy, selected = select_models(policy)
    if values["INTEGRATION_CMD"].lower() == "none":
        policy = policy.replace("- Integration: `{{INTEGRATION_CMD}}`\n", "")
    for key, value in values.items():
        policy = policy.replace("{{" + key + "}}", value)
    if "{{" in policy:
        raise ValueError("unresolved placeholder in AGENTS.template.md")

    folders = ["agent-roles"]
    if "opus" in selected:
        folders.append(".claude/agents")
    files = {}
    for folder in folders:
        for role in ROLES:
            name = f"{folder}/{role}.md"
            files[name] = (SOURCE / "templates" / name).read_bytes()
    # Install the policy last so its referenced roles are available on first use.
    files["AGENTS.md"] = policy.encode()
    return files, selected


def check_path(root, path):
    for part in path.relative_to(root).parts:
        root = root / part
        if root.is_symlink():
            raise ValueError(f"refusing to follow symlink: {root}")
        if root != path and root.exists() and not root.is_dir():
            raise ValueError(f"expected a directory: {root}")


def adopt(target):
    root = target.resolve(strict=True)
    if not root.is_dir() or root == SOURCE:
        raise ValueError("choose the target project's worktree root")
    files, selected = render()
    pending = {}
    conflict = False
    print(f"\nPreview in {root}")
    for name, content in files.items():
        path = root / name
        check_path(root, path)
        if not path.exists():
            print(f"  create    {name}")
            pending[path] = content
        elif path.is_file() and path.read_bytes() == content:
            print(f"  identical {name}")
        else:
            print(f"  conflict  {name}")
            conflict = True

    if "opus" in selected:
        pointer = root / "CLAUDE.md"
        check_path(root, pointer)
        if pointer.exists() and not re.search(
            r"^@AGENTS\.md\s*$", pointer.read_text(encoding="utf-8"), re.MULTILINE
        ):
            print("  conflict  CLAUDE.md needs a standalone @AGENTS.md import")
            conflict = True
    if "neon" in selected and (root / "GEMINI.md").exists():
        print("  review    GEMINI.md also applies in Antigravity")

    if conflict:
        raise ValueError("no files written. Follow SETUP_PROMPT.md to merge existing policy.")
    if not pending:
        print("All files match.")
        return
    if input("Create these files? [y/N] ").strip().lower() not in ("y", "yes"):
        print("No files written.")
        return
    for path, content in pending.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as output:
            output.write(content)
    print("Installed. Review the files and verify the tools as described in README.md.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="existing project worktree root")
    try:
        adopt(parser.parse_args().target)
    except (EOFError, KeyboardInterrupt):
        sys.exit("Setup interrupted.")
    except (OSError, ValueError) as error:
        sys.exit(f"adopt: {error}")
