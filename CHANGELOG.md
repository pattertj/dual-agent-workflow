# Changelog

All notable changes to this template are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Because this is a policy
*template* rather than software, "breaking" means a change that alters an existing rule or placeholder
in a way that would change how already-adopted repos behave if they re-copied the templates.

## [Unreleased]

<!-- Add new entries here as you revise the policy. -->

## [1.4.0] - 2026-12-23

### Friction, reuse and handoffs

- Engineers report friction: what was slow, the time lost, whether it blocked work and the
  likely cause. The orchestrator saves it in one PR comment on receipt (on the task until a PR
  exists) and checks it before merge.
- At session end the orchestrator checks the last 10 merged PRs and files or updates one issue
  for the costliest recurring or blocking item. Fixes use the normal PR workflow.
- Engineers search for existing code before adding a helper and record the result under Reuse.
- Agents skip acknowledgements and update tasks with only state, branch and SHA, blocker and
  next action. The orchestrator updates tasks for the read-only roles.
- **Upgrade:** Run `daw diff` and `daw update`. Schema 1 and review records are unchanged. For
  a hand merge update the root policy, Engineer contract, routing and merge checklist.

## [1.3.0] - 2026-12-21

### Claude 5.6 and Codex model choices

- Use GPT-6.3 Astra for all Codex assignments. The CLI reads
  [legacy settings](COMPATIBILITY.md#codex-model-settings) without rewriting the project file.
  Existing `sol` settings resolve to `astra` with a warning. Finish reviews that recorded
  the old alias with the original verifier and configuration.
- Update `opus` to Claude Opus 5.6 and add Claude Sonnet 5.6 as `sonnet` for all roles
  and fallbacks. Opus remains the Claude default. Both models share Anthropic.
- Generate Claude subagent model settings from project choices. Run `daw diff` and
  `daw update` to refresh managed files. Use Claude Code v2.1.354 or later for 5.6.

## [1.2.0] - 2026-12-19

### Review policy and verification

- Correctness checks all advisory fixes in the next delta. Only blocking fixes require
  their original axes. Keep fixed IDs and the final-SHA check after approval.
- Allow the orchestrator to reword full-line Python comments on ordinary, non-strict work with Git
  verification, per-round authors and an independent correctness reviewer. Preserve
  PR-wide independence for substantive changes and all high-stakes or strict work.
- Check PR body claims against evidence on spec. Check docs, policy files and runbooks
  against changed behaviour on standards.
- Keep schema 1 and v1.1 review records. See the [upgrade notes](COMPATIBILITY.md#upgrade-to-12)
  for manual merges and the optional GitHub verifier.

## [1.1.0] - 2026-12-18

### Review quality and convergence

- Round 1 reviews the full PR. Every later round reviews only the delta from the last reviewed
  SHA, including strict and high-stakes work. A fresh reviewer can confirm an empty delta to
  meet the minimum when no fixes are pending.
- Configure confidence thresholds, round limits, reviewer rotation, issue filing and risk
  acceptance in the wizard or TOML. Standard defaults to a major threshold of 85 and 1–3 rounds.
  Escalate unresolved work to a human at the cap.
- Keep minor findings and nits advisory. Minor issues require opt-in and approval. Record a
  verified fix, justified deferral, accepted risk or dismissal for each finding.
- Use `daw metrics` to measure findings, dismissals, reviews and follow-up issue counts.
- Start from the README's self-contained install and upgrade prompts.

### Upgrade

- Schema 1 settings remain supported. Preview changes with `daw diff` and apply with `daw update`.
- The optional v1.1 verifier requires severity, numeric confidence, scope and evidence per
  finding. Finish active PRs with the previous verifier or update their records before switching.
  See [compatibility and migration](COMPATIBILITY.md#review-settings).

## [1.0.0] - 2026-12-18

### Stable configuration

- Publish configuration schema 1, supported defaults, migration paths and rollback instructions.
- Verify upgrades from v0.4.0 via v0.5.0 and directly from v0.5.0, v0.6.0 and v0.7.0. Preserve project choices and detect conflicting edits before replacement.
- Validate installed checksums and reject newer locks. Report a missing Neon listing as a failed diagnostic.
- Use the v1.0.0 verifier in the optional GitHub workflow.

## [0.7.0] - 2026-12-18

### Added

- Validate full and delta rounds with `daw verify`. Check author independence, reviewer selection, required axes, fixes, deferrals and final-SHA approvals.
- Copy the optional read-only GitHub workflow from `examples/review.yml` to check PRs against base-branch settings and live GitHub evidence.
- Exercise the repository configuration, generated files and a worked PR in CI.

## [0.6.0] - 2026-12-18

### Added

- Choose lightweight, standard or strict review during setup. High-stakes work retains the Architect, three review axes and human approval.
- Configure ordered reviewer fallbacks. Run `daw route` to check availability exclusions and author independence.

### Changed

- **Upgrade:** Run `daw diff` and `daw update` to move detailed instructions to `agent-workflow/`. Existing configuration defaults to standard. Only selected providers get dispatch files.

## [0.5.0] - 2026-12-18

### Added

- Save project settings and model choices in `.dual-agent.toml`. Preview and install policy
  upgrades with `daw init`, `daw diff` and `daw update`. Local edits block replacement.
- Run `daw doctor` for file, tool and model checks. Setup reports missing prerequisites.

### Changed

- The wizard now requires Python 3.11+ for standard-library TOML support. The original
  `python3 adopt.py TARGET` command remains available.

## [0.4.0] - 2026-12-18

### Added

- Optional Google Gemini 4 Neon through Antigravity for coordination, planning, implementation
  and review. Each implementation route requires a reviewer from a different model vendor.
- Interactive `adopt.py` setup with model choices per role and work type, a file preview and
  checks for existing instructions. The guided merge prompt covers existing projects.

### Changed

- **Breaking:** GPT-6.3 Astra (`gpt-6.3-astra`) is the default Codex model for all work types
  and reviews. The default pairing is Claude and Codex.
- **Upgrade:** Merge the new Models table and Project gates into `AGENTS.md`. Move the test,
  integration and lint commands there, update the shared Engineer and Reviewer contracts and
  install `agent-roles/architect.md` with the updated Claude subagents. The Claude Engineer
  inherits session effort so it can follow the project's routing table.

## [0.3.0] - 2026-10-20

### Added

- **Role definitions** in `templates/`, copied into the target repo as-is:
  - `agent-roles/engineer.md` and `agent-roles/reviewer.md`: role contracts both vendors follow,
    covering inputs, rules, stop conditions and a fixed report format.
  - `.claude/agents/architect.md`, `engineer.md` and `reviewer.md`: Claude Code subagents. The
    architect and reviewer are read-only, with no edit tools. The engineer uses
    `isolation: worktree` and preloads the `tdd` skill. All three use the `opus` alias, so a Claude
    model bump needs no edits here.
- **TDD via the `tdd` skill** (mattpocock/skills) for both vendors' engineers: pre-agreed seams
  (supplied by the Architect's design doc), vertical slices, red for the right reason, no tautological
  or implementation-coupled tests, and refactoring left to review. The existing
  mutate-the-fix discrimination proof is kept.
- **Review axes**, adapted from mattpocock/skills `code-review`: correctness, spec and standards, each
  run by a separate fresh reviewer in parallel, with no cross-axis reranking. The standards axis
  carries a Fowler code-smell baseline as MINOR judgement calls that the repo's documented standards
  override. Unlike the source skill, reviewers have no word cap.
- **Merge checklist** inline in `AGENTS.md` (review record, no lost findings, no SHA drift, CI, human
  SHA approval on the high-stakes path, squash-merge, clean-up). It replaces the dependency on an
  unshipped `/merge` skill.
- **Process hygiene** for Codex dispatch, based on the `codex` plugin's source:
  - The plugin starts a detached app-server broker per git workspace root, so one per Engineer
    worktree, with no idle timeout. Its `SessionEnd` hook tears down only the session directory's
    broker, so worktree brokers leak.
  - The policy now tears down each worktree's broker before removing the worktree, by running the
    plugin's own `SessionEnd` cleanup against that worktree.
  - Other rules: background runs, collecting or cancelling jobs through the companion, a check for
    leftover brokers once per session, and engineers tearing down what their tests start.
- Every companion call passes `--cwd <worktree>`, and reviewer subagents get a `Worktree:` input.
  Without them, jobs, brokers and reviews run against the orchestrator's checkout.
- The orchestrator calls companion `adversarial-review`, `status`, `result` and `cancel` directly. The
  plugin's `/codex:*` slash commands are `disable-model-invocation`, so a model can't run them.
- A recorded decision on why Codex is dispatched through the plugin companion rather than an MCP
  server, and what would reopen the question.

### Changed

- **Breaking:** review rounds are incremental.
  - Round 1 reviews the full PR diff against base. Each later round reviews only the delta since the
    previous round's `Reviewed-SHA`: it first verifies each fixed finding, then looks for new defects
    the delta introduces or exposes.
  - After a rebase, the delta is the `range-diff` of the PR's own commits.
  - Delta rounds run correctness, plus every axis that had a finding fixed.
  - Engineers add fixes as new commits rather than amending or rebasing mid-loop, and map each finding
    to its fix commit.
  - The merge checklist requires a gap-free chain of rounds from base to HEAD.
- **Breaking:** the confidence-floor override is now built into the repo's own `reviewer` subagent
  instead of being restated in each dispatch prompt. Re-copy `templates/` along with `AGENTS.md`.
- Engineer reports are evidence-backed (red output, discrimination proof, gate results, deviations,
  processes left running), so the "probationary" check on Codex runs compares the report against the
  diff.
- Effort mechanics corrected: Claude Code subagents *do* accept an `effort` frontmatter field.
  `architect` and `engineer` pin `xhigh`. `reviewer` inherits the session's effort, so the
  orchestrator still sets `high` or `xhigh` per path.

## [0.2.0] - 2026-10-02

### Changed

- **Breaking:** model routing bumped to the current tiers. Claude: `claude-opus-4-8[1m]` →
  `claude-opus-5-5[1m]`. Codex: the high-stakes / frontend-review tier `gpt-5.6-sol` → `gpt-6-astra`;
  the routine / boilerplate tier `gpt-5.6-terra` → `gpt-6.1-sol`. The Codex dispatch command and
  `/codex:adversarial-review` examples now pass these full IDs (the `codex` plugin doesn't resolve
  `astra`/`sol` aliases).
- Claude Code (v2.1.277+) reads `AGENTS.md` natively, including nested `AGENTS.md` files in
  subdirectories. `CLAUDE.md` is now **optional**: `CLAUDE.template.md` is only for repos that already
  have a `CLAUDE.md` (which Claude Code reads *instead of* `AGENTS.md` by default) or that run older
  Claude Code. README, GUIDE and SETUP_PROMPT updated to match.
- Effort mechanics clarified: Codex `task` takes `--effort` per call (up to `xhigh`) while Codex review
  reads `model_reasoning_effort` from `~/.codex/config.toml`. Claude effort is a session setting, not a
  per-subagent one.
- Claude Engineer subagents use `isolation: worktree` for the per-agent worktree rule.
- Setup docs include the Codex plugin install steps (`openai/codex-plugin-cc`, `codex@openai-codex`,
  `/codex:setup`).

## [0.1.0] - 2026-07-29

### Added

- `AGENTS.template.md` — canonical cross-vendor policy (Claude Code + Codex). Work-type routing table,
  cross-vendor review rule, reviewer confidence-floor override, staged high-stakes delivery pipeline,
  Codex dispatch mechanics, review-finding adjudication, and "landing the plane" session-completion
  rules. Placeholders: `{{HIGH_STAKES_DOMAIN}}`, `{{TASK_TRACKER}}`, `{{TEST_CMD}}`,
  `{{INTEGRATION_CMD}}`, `{{LINT_CMD}}`.
- `CLAUDE.template.md` — thin pointer that imports `AGENTS.md` via `@AGENTS.md`; holds no policy of its
  own so the two files can't drift.
- `SETUP_PROMPT.md` — a prompt to hand an agent running inside a target repo so it performs the setup
  (inspect repo, fill placeholders, verify Codex dispatch, wire the files, report back).
- `GUIDE.md` — from-scratch explainer for newcomers: the one-sentence idea, why cross-vendor review
  beats self-review, the roles, the routing table, first-time setup, and two day-in-the-life
  walkthroughs.
- `README.md` — repo landing page and quick start.
- `.github/ISSUE_TEMPLATE/policy-change.md` — issue template for proposing policy changes.
- `LICENSE` — MIT.

[Unreleased]: https://github.com/pattertj/dual-agent-workflow/compare/v1.4.0...HEAD
[1.4.0]: https://github.com/pattertj/dual-agent-workflow/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/pattertj/dual-agent-workflow/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/pattertj/dual-agent-workflow/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/pattertj/dual-agent-workflow/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/pattertj/dual-agent-workflow/compare/v0.7.0...v1.0.0
[0.7.0]: https://github.com/pattertj/dual-agent-workflow/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/pattertj/dual-agent-workflow/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/pattertj/dual-agent-workflow/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/pattertj/dual-agent-workflow/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/pattertj/dual-agent-workflow/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/pattertj/dual-agent-workflow/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/pattertj/dual-agent-workflow/releases/tag/v0.1.0
