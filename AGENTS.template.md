# AGENTS.md

Read this policy before making any change. Codex, Claude Code (v2.1.277+) and Google Antigravity
read the root `AGENTS.md`. When `CLAUDE.md` exists, include `@AGENTS.md` in it. Antigravity also
reads `GEMINI.md` and workspace rules. Check for conflicts and read subtree instructions explicitly,
especially when Antigravity opens the root and skips discovery below it.

Before modifying a subtree, read the nearest applicable nested `AGENTS.md`. A nested `AGENTS.md` may
impose **stricter** requirements than this file for its own subtree; where they conflict, the stricter
rule wins. Stop for human clarification before any destructive, irreversible, production, security, or
{{HIGH_STAKES_DOMAIN}} action.

## Task tracking

Task tracking is **{{TASK_TRACKER}}**. Classify each item by type (Bug/Feature/Task/Chore), priority,
risk, and an area label.

**Work quietly.** Don't send acknowledgements or progress chatter. Message another agent only when
blocked or when it must act. Required reports, review records and escalations still apply.
On a handoff, block or state change, update the task with only what the next agent needs:
state, branch and pushed SHA (if any), blocker (or none), next action. Link evidence instead of
pasting it. Architects and Reviewers only report. The orchestrator updates the task for them.

## Shell hygiene

Always use non-interactive flags for file/network operations so an aliased `-i` prompt can't hang an
agent (`cp -f`, `mv -f`, `rm -f`/`rm -rf`, `ssh -o BatchMode=yes`, `apt-get -y`, etc.).

Before any recursive deletion, resolve and inspect the target path. Never run `rm -rf` outside the
current worktree, against an empty or unverified variable-expanded path, or against a repository root
unless the task explicitly requires it and the target has been confirmed.

## Development Workflow

**Always use TDD for bug fixes and feature work: write a failing test first, then implement until it
passes.** Start from a red test that captures the bug/requirement, never from the implementation. Prove
discrimination by mutating the fix and watching the test go red. This is binding on **every**
implementer.

**Use the `tdd` skill** (mattpocock/skills, `npx skills add https://github.com/mattpocock/skills --skill tdd`).
Check that each implementation tool can load it.

Test only at agreed **seams** (public interfaces, never internals), in **vertical
slices** (one test → minimal code → repeat, never all tests first), with expected values from an
independent source (no tautological tests), and mock only at system boundaries. Refactoring is not
part of the red → green loop. It comes back from review as findings. On dispatched work the seam
list comes from the Architect's design doc or the dispatch prompt. The full Engineer contract is
`agent-roles/engineer.md`.

### Project gates

Run these commands in the Engineer's worktree before opening the PR. Record each result.

- Full suite: `{{TEST_CMD}}`
- Integration: `{{INTEGRATION_CMD}}`
- Lint: `{{LINT_CMD}}`

## Git / Worktrees

Every agent that modifies repository files must work in its own isolated git worktree. Never edit from
the shared main checkout, and never allow two writing agents to share a worktree. Read-only
investigators and reviewers may use a clean checkout or a throwaway worktree. Treat the shared main
checkout as read-only.

Concurrent agents may rewrite shared branches and orphan commits, and sharing a worktree causes edits
to collide and leak into `main`'s working tree. Keep `main` clean except for deliberate controller
commits.

## PR Workflow

Standard delivery flow for fixes: **diagnose root cause → TDD fix → code review → CI green →
squash-merge → close the issue.** Don't skip steps — verify the root cause before designing the fix,
and close the associated issue once the PR ships.

Diagnose from tests, telemetry, logs, traces, and sanitized snapshots. A direct production-database
query **requires human approval**, and must be **read-only** with an explicit statement timeout, a max
row count, and explicitly selected columns (no `SELECT *`); redact results before they enter any
committed artifact.

## Workflow

Use the **{{PROFILE}}** profile. Read `agent-workflow/routing.md` before choosing a model, dispatching
work or applying the profile. Read only the relevant provider instructions for each dispatch:
{{PROVIDERS}}

- Use the Architect for design when required by the profile. Read `agent-roles/architect.md`.
  The orchestrator records the design in {{TASK_TRACKER}} and sends it verbatim to the Engineer.
- The Engineer follows `agent-roles/engineer.md`, runs the gates and opens a PR with `Closes #N`.
- Use a fresh Reviewer on each required axis and round. Apply the author vendor exclusions in
  `agent-workflow/routing.md`, including its narrow orchestrator comment rule.
  Read `agent-roles/reviewer.md` and `agent-workflow/review.md`. Reviewers report only.
  Review the full change once, then only deltas. Apply the review limits and confidence
  thresholds. Resolve or document findings and escalate unresolved work at the limit.
- Before merge or session completion read `agent-workflow/merge.md`. Check CI and the last reviewed
  SHA. High-stakes work always requires human approval on the final SHA. The strict profile extends
  this gate to all work. The Engineer pushes the work branch before handoff.
