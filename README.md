# dual-agent-workflow

One model writes the code. A fresh model from a different vendor reviews it. Choose the pair
for each kind of work during setup. The defaults use **Claude Code** and **Codex** with
**GPT-6.3 Astra**. **Google Gemini 4 Neon** through **Antigravity** is optional.

This repository supplies a policy and role instructions. Your project owns the installed Markdown
files. The wizard saves your choices in `.dual-agent.toml`.

## Start with an agent

Open the target project in Claude Code, Codex or Antigravity. Copy one prompt into a fresh session.
Each prompt fetches the latest stable release and leaves the changes for your review.

- **[Install dual-agent-workflow](INSTALL_PROMPT.md)** for the first time.
- **[Upgrade dual-agent-workflow](UPGRADE_PROMPT.md)** while preserving project settings and local rules.

## Quick start

1. Open a new branch in an isolated worktree of the project that will use the workflow.
2. From that worktree, run the setup wizard with Python 3.11+ and a local copy of this repository.

   ```bash
   /path/to/dual-agent-workflow/daw init
   ```

3. Enter the high-stakes backend area, issue tracker and exact test, integration and lint commands.
   Enter `none` for integration if the project has no separate integration suite.
4. Choose the orchestrator, planner, and each Engineer and Reviewer. Press Enter to accept any
   default. The wizard excludes the Engineer's vendor from the reviewer choices.
   Confirm the profile, fallback order and review settings. Press Enter to keep the profile limits.
5. Review the table and file list. Answer `y` to create missing files. The wizard runs no project
   commands. It skips identical files and stops before writing if a destination conflicts.
6. Verify the selected tools below. Review the new files with `git status --short` and inspect
   the project gates and routes before committing.

## Manage an installation

See the [version 1 compatibility guide](COMPATIBILITY.md) for migration paths and the
[configuration schema](dual-agent.schema.json) for supported settings and defaults.

Add the checkout directory to your PATH or invoke `daw` by its full path. Run the commands in
your project or pass its root as the final argument. `python3 adopt.py TARGET` also starts setup.

| Command | Effect |
|---|---|
| `daw init` | Ask for project settings or read an existing `.dual-agent.toml`. Preview and confirm before installation. |
| `daw doctor` | Check selected clients, login status where supported, skill files, gates, routes and installed files. |
| `daw diff` | Preview a configuration change or a newer template. Exit 0 for a match, 1 for changes, 2 for a conflict or invalid input. |
| `daw update` | Refresh managed files and the installed version after confirmation. |

Commit `.dual-agent.toml` and `.dual-agent.lock` with the installed files. The lock records the release
and hashes of generated files. Edit the TOML for project choices. Run `daw diff` and `daw update`
from the desired release. Both install commands accept `--yes` with a saved configuration.
Setup and upgrades also report diagnostics. Run `daw doctor` separately for a nonzero exit on
failed checks. Warnings indicate manual checks, including model access where login alone is insufficient.

For an existing v0.4.0 installation, first use `daw init` from [v0.5.0](https://github.com/pattertj/dual-agent-workflow/releases/tag/v0.5.0) with matching choices to adopt identical files.
If files conflict, generate into an empty directory and compare before merging. Save project-specific
instructions in a separate file or nested policies. Use the [guided merge](SETUP_PROMPT.md) for
custom policies. Local edits to a managed file block replacement until reconciled.

Example configuration with the remaining models set to their defaults:

```toml
schema = 1

[workflow]
high_stakes = "payments"
tracker = "GitHub Issues via gh"
base_branch = "main"

[gates]
test = "make test"
lint = "make lint"

[models]
frontend = "neon"
frontend_reviewer = "astra"
```

Model keys are `orchestrator`, `architect`, `frontend`, `high_stakes`, `backend` and `mechanical`.
Append `_reviewer` to any implementation key for its reviewer. The optional `integration` gate
sets a separate integration command.

## Choose a model for each job

| Assignment | Default model | Default review |
|---|---|---|
| Orchestration and planning (separate choices) | Claude Opus 5.6 | — |
| Frontend and design | Claude Opus 5.6 | GPT-6.3 Astra |
| High-stakes backend | GPT-6.3 Astra | Claude Opus 5.6 |
| Routine backend | GPT-6.3 Astra | Claude Opus 5.6 |
| Mechanical changes | GPT-6.3 Astra at low effort | Claude Opus 5.6, skipped for zero logic |

The wizard offers `astra`, `sol` (GPT-6.2 Sol), `opus`, `sonnet` and `neon`.
The [Claude 5.6 models](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6)
use `claude-opus-5-6` and `claude-sonnet-5-6`. Choose Sonnet for any role or fallback.
For example, set `backend_reviewer = "sonnet"` in `[models]` to use Sonnet for routine
backend reviews. Opus and Sonnet share Anthropic and cannot review each other's work.

For example, choose Neon for
frontend work and Astra for its review, then choose Astra for backend work and Neon for its review.
Select either for orchestration and planning to use only those two vendors. Astra and Sol share
one vendor, so they cannot review each other. Standalone docs and comments can qualify for the exemption below.

## Verify the selected tools

| Tool | Setup and check |
|---|---|
| Codex | Sign in. Check `codex login status` and confirm access to `gpt-6.3-astra` or the selected alternative. Standalone dispatch uses `codex exec`. |
| Claude Code | Use [Claude Code v2.1.354 or later](https://code.claude.com/docs/en/model-config) for 5.6. Confirm the selected model and effort. Add a standalone `@AGENTS.md` import to an existing `CLAUDE.md`. Claude Code reads `AGENTS.md` directly when no `CLAUDE.md` exists. |
| Google Antigravity | Open the worktree root. Check the model picker or `agy models` for Gemini 4 Neon and the required efforts. Check existing `GEMINI.md` and `.agents/rules/` for conflicts. Antigravity reads root `AGENTS.md` directly. See [model access](https://antigravity.google/docs/models/) and [rule discovery](https://antigravity.google/docs/customization-discovery/). |

For companion dispatch from Claude Code to Codex, run these commands inside Claude Code in order:
`/plugin marketplace add openai/codex-plugin-cc`, `/plugin install codex@openai-codex`,
`/reload-plugins`, `/codex:setup`. Verify the companion and cleanup scripts in the policy.

Install the [tdd skill](https://github.com/mattpocock/skills) for the tools that implement changes:
`npx skills add https://github.com/mattpocock/skills --skill tdd`. Confirm each Engineer can load it.

In a fresh session for each selected tool, ask it to list the project gates, the frontend and
high-stakes pairs, and the final-SHA approval rule. Compare with `AGENTS.md` and `agent-workflow/routing.md`.

## Profiles and fallbacks

Set `profile` in `[workflow]` or choose it in `daw init`. The legacy wizard uses standard.
Every profile requires the Architect, all three review axes and human approval on the final
SHA for high-stakes work. Strict extends approval to every change.

| Profile | Ordinary work | Other planning |
|---|---|---|
| `lightweight` | Correctness | Optional |
| `standard` (default) | Correctness plus spec when available | Optional |
| `strict` | Correctness, spec and standards | Required for features |

Outside strict mode, mechanical work gets correctness only. Standalone docs, comments and zero-logic
boilerplate are exempt for ordinary work. Every new SHA on a reviewed PR still needs a delta. Each required review uses a fresh reviewer from another vendor.

Configure ordered alternatives in the project file. For example, with the default backend
Engineer (Astra) and Reviewer (Opus):

```toml
[fallbacks]
backend = ["neon"]
```

Run `daw route backend --unavailable opus` from the project root. The JSON gives the selected
reviewer, skipped models and reasons, axes and human gate. Pass `--author MODEL` for each
additional author, `--unavailable MODEL` for each outage and `--no-spec` when appropriate.
A route fails if all choices conflict or are unavailable. Record the output with the review.
The command selects a reviewer. The orchestrator performs the dispatch.

## Review thresholds and limits

**Only round 1 covers the full PR. Every later round checks the delta from the last reviewed
commit**, including strict and high-stakes work. Each new reviewer verifies prior fixes and
checks regressions from the delta. Newly exposed critical defects can block. An unchanged
minor issue cannot restart review.

| Profile | Major confidence floor | Minimum rounds | Maximum rounds |
|---|---:|---:|---:|
| Lightweight | 90 | 1 | 2 |
| Standard | 85 | 1 | 3 |
| Strict | 80 | 2 | 4 |
| High-stakes override | 80 | 2 | 5 |

Give every finding an integer score from 0 to 100 with evidence. A score of 95–100 means
confirmed or reproducible, 85–94 strong evidence, 70–84 partial evidence and below 70 speculation.
Verify low-confidence security, data-loss and financial risks before dismissal.

- **Blocker** threshold is the lower of 80 and the profile floor. **Major** uses the floor.
  In-scope defects at the threshold require a verified fix, documented counterevidence or an
  approved disposition. Below-threshold observations are advisory.
- **Minor** never blocks. Its filing threshold is the higher of 95 and the floor. Filing also
  requires explicit opt-in and final-SHA human approval. **Nits** never block or generate issues.
- Prefer a different eligible reviewer vendor in strict and high-stakes rounds. Pass
  `--previous-reviewer opus` to `daw route` when Opus reviewed the last round. With one eligible
  vendor, start a fresh session. Repeat `--fixed-axis spec` or `--fixed-axis standards` for axes
  with pending **blocking** fixes. Correctness always runs and checks every advisory fix,
  including fixes from other axes. If the minimum requires a round on an unchanged head, confirm
  the empty delta without a new commit or a second full pass.
- At the limit, escalate any unresolved blockers, pending fixes or unreviewed changes to a human.
  A limit never authorizes a merge. A human can revise the budget and resume the delta chain.

Optional settings in `.dual-agent.toml` override the defaults. The wizard offers both sections.
See [configuration inheritance](COMPATIBILITY.md#review-settings) for the high-stakes rules.

```toml
[review]
confidence_floor = 85
minimum_rounds = 1
maximum_rounds = 3
minimum_blocking_severity = "major"
minimum_issue_severity = "major"
file_minor_findings = false
allow_risk_acceptance = true

[review.high_stakes]
confidence_floor = 80
minimum_rounds = 2
maximum_rounds = 5
prefer_distinct_reviewers = true
require_human_approval = true
```

### Polish and author independence

An approved PR still needs a correctness delta after any commit. Only a pending blocking
fix adds its original axis. The reviewer inspects the pinned diff for executable changes,
directives and changes to test discovery. See the [polish rules](templates/agent-workflow/review.md#polish-in-a-reviewed-pr)
for the optional `polish_only: true` check against Git. Use the ordinary route for ambiguous changes.

Normally exclude all authors across the PR. Outside strict and high-stakes work the orchestrator
can reword full-line Python comments alone in one direct child commit with no blocking fix pending.
Preview the exception with `daw route backend --previous-reviewer opus --orchestrator-polish`.
Use the actual previous reviewer. A fresh session of the configured Engineer model reviews
only that delta. The vendors must differ. The preview selects a reviewer. Run `daw verify`
with both Git objects to validate the claim. Other rounds still exclude all authors of
all non-exception rounds. See [dispatch rules](templates/agent-workflow/routing.md#optional-orchestrator-comment-fix).

## Measure review outcomes

Save the final JSON record for each PR in one directory per project. Run `daw metrics DIRECTORY`
for findings per PR, dismissal rate (0–1), rounds per PR and unique linked and created issues.
Mark a new issue with `issue_created: true`. Use `--github` in the project to count linked issues
currently closed, or pass repeated `--closed-issue NUMBER` flags for local data. Without closure
data the count is unknown. The optional GitHub check includes a per-PR summary.

## Verify a pull request

This repository uses its [reference settings](.dual-agent.toml) in CI to install and compare a
policy, test the wizard and verify a [worked PR](examples/pull-request.md). Run the same example
from this checkout with `./daw verify examples/review.json --head 2222222222222222222222222222222222222222 --issue 42`.
Local verification uses caller-supplied evidence. Repeat `--issue NUMBER` for each existing deferral
and pass `--approved-sha SHA` for a human approval. Use the real PR head for `--head`.

### Optional GitHub check

1. Commit the project configuration to the base branch. Copy [review.yml](examples/review.yml)
   into `.github/workflows/`. Review the release ref and pin it to the release commit for immutable builds.
2. Post a PR comment from a repository owner, member or collaborator. Include the complete
   [JSON record](examples/review.json) inside a fenced code block labelled `daw-review`.
   Include all PR author aliases, each round's review model and axes, and unique finding IDs.
   For the orchestrator exception add `authors` to every round and `polish_only: true` to its
   delta. The PR author list must equal the union of round lists. Legacy records can omit both.
   Include `severity`, `confidence`, `evidence` and `scope` (introduced, exposed or pre-existing).
   Use `risk` (security, data_loss or financial) and `verification` for sensitive findings.
   Use `fixed` with `verified_by` set to the original axis for blocking fixes or `correctness`
   for advisory fixes. The verifier infers the value when absent. Put the ID in the next
   round's `verified` or `unverified` list. Carry incomplete fixes forward until verified.
   Use `deferred` with an issue number, `accepted` for documented
   risk or `dismissed` for a rejected claim. Give a `reason` for each of these three decisions.
   Blocking dismissals need `counterevidence`. Blocking deferrals and acceptances require human
   approval. For a minimum-round empty delta use `empty_delta: true`, identical SHAs, correctness,
   no pending fixes and empty findings. For a fallback, include the round's
   `unavailable` aliases and the `skipped` object from `daw route`. For ordinary work
   without a spec, set `has_spec` to false.
3. Re-run the check after posting or editing the comment. PR updates and review submissions
   also trigger it. The verifier reads the latest eligible record, fetches deferred issues and
   checks the final SHA against the live PR. Required approvals must come from a different
   human account with owner, member or collaborator status.
4. Require `review-record` in the branch rules if every PR needs a record. This check always
   requires a record, including for changes the prose policy would exempt. Protect workflow
   edits and use native GitHub approval rules for sensitive paths.

The verifier checks the submitted model, work type and finding declarations for consistency.
The orchestrator remains responsible for accurate attribution, complete reports and risk classification.
The workflow uses read-only permissions and loads the policy from the base commit.
It reads PR history from a separate checkout and never runs code from that checkout.

## Existing policies

Generate the files in an empty directory for a manual merge. Start with the [setup prompt](SETUP_PROMPT.md).
The root policy links to `agent-workflow/` for routing, review, merge and selected providers.
Keep the shared roles and any selected Claude subagents alongside it.

See the [guide](GUIDE.md) for examples of the review loop and the high-stakes pipeline.

## The invariants (don't water these down)

1. **Reviewer is always from a different vendor than the author, fresh every round.** Never self-review.
   Round 1 reviews the full change, and later rounds review only the delta since the last review.
2. **TDD binds every Engineer** — via the `tdd` skill: red test first at agreed seams, prove it
   discriminates by mutating the fix.
3. **Every writing agent works in its own git worktree**; the shared main checkout stays read-only.
4. **Reviewers report findings only; they never edit.** The Engineer applies fixes except for
   the verified orchestrator comment exception. Always check the final delta.
5. **Reviewers score evidence on separate axes.** The orchestrator applies the confidence
   and severity thresholds and verifies sensitive risks.
6. **Resolve every finding** through a verified fix, a justified deferral, explicit risk
   acceptance or dismissal. Escalate unresolved work at the round limit.
7. **Human approval on the final SHA** applies to high-stakes work, strict changes and
   dispositions or project settings that require it.
8. **Work isn't done until `git push` succeeds.**

## Status

The 1.x releases support configuration schema 1. Pin the release used to generate your policy.

## License

[MIT](LICENSE).
