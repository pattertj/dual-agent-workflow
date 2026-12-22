# Adopt dual-agent-workflow in an existing project

Open the target project's isolated worktree in Claude Code, Codex or Antigravity. Give the agent
a checkout of this repository, including the CLI and hidden `.claude/agents/` templates. Paste the text below.

---

Adapt dual-agent-workflow to this project. Preserve its local policy and commands. Show the result
for review before committing, pushing or installing tools.

## 1. Inspect the project

Read existing `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, nested instructions, role files and workspace
rules. Inspect CI, build scripts, contribution docs, branches and issue tracking. Identify the
high-stakes backend area, work types, base ref, tracker and exact test, integration and lint commands.
Cite where you found them. Ask about gaps and conflicting rules. Do not invent commands.

## 2. Ask me to choose models

Show this table **before writing files**. Offer to accept all defaults or change individual cells.
Ask which tools and models are available. Let me choose the orchestrator, Architect, and the Engineer
and Reviewer independently for each work type. Preserve existing project choices as proposals on
upgrades. Ask for a profile (lightweight, standard or strict) and ordered fallback reviewers.
Show ordinary and high-stakes confidence floors, round limits, blocking and issue thresholds,
risk acceptance and reviewer rotation. Ask me to confirm or adjust the review settings.
Keep every round after the first delta-only. Escalate unresolved blockers at the cap.
Save my choices in `.dual-agent.toml`. Run `daw init` or preview existing settings with `daw diff`.
Use the generated routing table in `agent-workflow/routing.md`.

| Work | Model | Reviewer |
|---|---|---|
| Orchestration | Opus | — |
| Planning (Architect) | Opus | — |
| Frontend | Opus | Astra |
| High-stakes backend | Astra | Opus |
| Routine backend | Astra | Opus |
| Mechanical | Astra | Opus |

| Choice | Vendor | Policy ID |
|---|---|---|
| Astra (Codex default) | OpenAI | `gpt-6.3-astra` |
| Sol | OpenAI | `gpt-6.2-sol` |
| Opus 5.6 (`opus`, Claude default) | Anthropic | `claude-opus-5-6` |
| Sonnet 5.6 (`sonnet`) | Anthropic | `claude-sonnet-5-6` |
| Neon (optional, Antigravity) | Google | `gemini-4-neon` |

Keep the effort columns. Require a different vendor for each Engineer/Reviewer pair. A model
switch within one vendor never qualifies. If a choice conflicts or a model is unavailable, explain
which row needs a replacement and ask me to select it. Strict requires human approval for all changes. Every profile requires it for high-stakes work.

## 3. Merge the policy

- Compare generated files including `agent-workflow/` with existing instructions. Show me a merge plan for conflicting
  instructions, gates or role files. Preserve project-specific rules and stricter subtree rules.
  Reconcile the base branch, tracker, issue references, push and merge procedure with this project.
- Fill `{{HIGH_STAKES_DOMAIN}}`, `{{TASK_TRACKER}}`, `{{TEST_CMD}}`, `{{INTEGRATION_CMD}}` and
  `{{LINT_CMD}}` in `AGENTS.md`. Remove the integration bullet when there is no separate suite.
  Keep the Engineer's command list in **Project gates** only.
- Install the shared Architect, Engineer and Reviewer contracts from `templates/agent-roles/`
  into `agent-roles/`. For Claude, use Claude Code v2.1.354 or later. Install the three
  generated `.claude/agents/` files so their model fields match the chosen routes.
  Merge existing roles without losing local behavior.
- For Claude, add a standalone `@AGENTS.md` import to any existing `CLAUDE.md` once.
  Use `CLAUDE.template.md` for a missing pointer only on clients older than v2.1.277.
- Antigravity reads the root policy directly. Reconcile existing `GEMINI.md` and `.agents/rules/`
  with it. Avoid duplicate policies. Keep explicit checks for nested instructions.

## 4. Verify and report

Check only the selected tools. Confirm model availability and effort, including `agy models` or the
Antigravity picker for Neon. Check `codex login status` for Codex. For companion dispatch check
both plugin scripts, the worktree-specific `--cwd` and broker cleanup. Check the `tdd` skill for
each Engineer. List any setup still needed and distinguish unavailable checks from passed checks.

Verify the installed files have no unresolved placeholders, broken role references or conflicting
routes. Walk through one routine and one high-stakes assignment without changing code. Check
worktree isolation, test-first evidence, fresh report-only reviewers per axis, full then delta
reviews, scored findings and documented dispositions, CI, human approval of the final high-stakes SHA and delivery rules.
Show the model choices, assumptions, outstanding conflicts and diff, including new files.
