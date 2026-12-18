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

### Models

Use this project's selections for every dispatch. Planning is the read-only Architect role.
The orchestrator coordinates work and adjudicates findings. Each implementation row selects
both the Engineer and its independent Reviewer.

| Work | Model | Effort | Reviewer | Review effort |
|---|---|---|---|---|
| Orchestration | `claude-opus-5-5[1m]` | `xhigh` | — | — |
| Planning | `claude-opus-5-5[1m]` | `xhigh` | — | — |
| Frontend | `claude-opus-5-5[1m]` | `xhigh` | `gpt-6.3-astra` | `high` |
| High-stakes backend | `gpt-6.3-astra` | `high` | `claude-opus-5-5[1m]` | `xhigh` |
| Routine backend | `gpt-6.3-astra` | `high` | `claude-opus-5-5[1m]` | `high` |
| Mechanical | `gpt-6.3-astra` | `low` | `claude-opus-5-5[1m]` | `high` |

- High-stakes means {{HIGH_STAKES_DOMAIN}} backend logic and logic-bearing migrations. Split
  frontend/UI and high-stakes logic when possible. Otherwise use the high-stakes row for both.
  UI alone uses Frontend. Ordinary services, reads, CRUD and glue use Routine backend.
- Mechanical changes (codegen, renames, config, dependencies and scaffolding) get a light pass.
  Skip review for zero-logic boilerplate, docs and comments.
- **Use a different model vendor from every author**, even after fixes or a change of tools.
  Astra and Sol are both OpenAI, Opus is Anthropic and Gemini 4 Neon is Google. A different
  client, session or model from the same vendor cannot provide cross-vendor review. Record the
  actual models. If a model is unavailable or the pair conflicts, obtain a valid selection before
  continuing. Keep the review axes and human gate for the work type.

#### Review axes

Each review round is split into separate **axes**, each run by its own fresh reviewer in parallel, so
that one axis can't mask another. Code that follows every standard can still implement the wrong
thing, and vice versa:

- **correctness**: bugs, regressions, security, resource handling, test quality.
- **spec**: missing or partial requirements, scope creep, wrong implementations, unjustified
  deviations from the design doc. Quote the spec line for each finding.
- **standards**: documented repo standards plus a fixed code-smell baseline, which are always
  MINOR judgement calls.

| Change | Axes (round 1) |
|---|---|
| Staged pipeline (high-stakes) | correctness + spec + standards |
| Everything else with logic | correctness + spec (spec is skipped when there is no issue or spec) |
| Boilerplate (light pass) | correctness |

**Round 1 reviews the full change; every later round reviews only the delta.** Round 1 covers the
whole PR diff against base. From round 2 on, a review covers only what changed since the previous
round's `Reviewed-SHA`. The reviewer first checks that each finding marked fixed really is fixed,
then looks for defects the delta introduces, including breakage it causes in code it didn't touch.
Delta rounds run **correctness**, plus every other axis that had a finding fixed in the previous
round.

The trade-off is deliberate. Delta rounds are faster, cheaper and stay focused on the fixes. But a
defect that round 1 missed in unchanged code won't be caught by a later round. Round 1 has to be the
thorough one.

If the branch was rebased or rewritten, the previous SHA is no longer an ancestor of HEAD. The delta
is then the `git range-diff` of the PR's own commits (see `agent-roles/reviewer.md`). A
`range-diff` doesn't show how the rebased code interacts with the new upstream commits. CI on the
new HEAD is the check for that.

The full reviewer contract, shared by all vendors, is `agent-roles/reviewer.md`. Reviewers **report
everything they find and classify severity (BLOCKER / MAJOR / MINOR) in a separate pass after
discovery**. They have no confidence floor and no word cap. Models take a reporting floor literally
and under-report: they find real bugs, then suppress them for missing an arbitrary bar. On the
high-stakes path a suppressed finding is a shipped defect. Filtering is the adjudicating agent's job,
not the finder's. The shared reviewer contract includes this rule.
If you ever review with a stock plugin agent instead (`feature-dev` or `pr-review-toolkit`
`code-reviewer`, which only report at confidence ≥ 80), override that floor in the dispatch prompt.
Don't edit those plugin files: they live outside this repo and are overwritten on update.

### Multi-agent delivery pipeline (high-stakes work)

For high-risk issues ({{HIGH_STAKES_DOMAIN}}), run each issue through a staged agent pipeline; stages
hand off via files/PRs, never shared state:

1. **Architect** (Planning row, read-only). Follow `agent-roles/architect.md`. Confirm the root
   cause, compare approaches and return a self-contained design with seams and a test plan.
   The orchestrator saves it in {{TASK_TRACKER}} and hands it to the Engineer verbatim.
2. **Engineer** (High-stakes backend row, own worktree). Follow `agent-roles/engineer.md`.
   Implement the design test-first, prove the tests discriminate, run the **Project gates** and
   open a PR with `Closes #N`. Justify deviations and return the evidence-backed Engineer report.
3. **Principal review** (same row's Reviewer). Run all three axes on the full PR in round 1.
   Follow the delta rules above for later rounds. Only the Engineer fixes findings. Repeat with
   fresh reviewers until all findings are resolved under **Review-finding adjudication**.
4. **Merge** using the checklist below. High-stakes work requires **human approval on the final
   SHA** regardless of the selected models. Other work uses its own row and review axes without
   the staged design or human gate.

#### Model routing & cross-vendor review (dispatch mechanics)

The orchestrator starts a fresh session for each role, including one per review axis per round.
Use only the tools selected in **Models**. If direct dispatch is unavailable, hand the same prompt
to a fresh session in the named worktree and collect the report. Dispatched agents follow their
role contract. Only the orchestrator publishes review comments and decides what to fix or file.

**Dispatch inputs.** Start each prompt with the assigned role, model, effort and the instruction
to read `AGENTS.md` and the role contract. Supply these inputs:

| Role | Contract | Inputs |
|---|---|---|
| Architect | `agent-roles/architect.md` | Issue, spec and checkout for read-only inspection |
| Engineer | `agent-roles/engineer.md` | Issue, branch, isolated worktree, agreed seams, design verbatim if present, findings to fix |
| Reviewer | `agent-roles/reviewer.md` | Author vendors, worktree, axis, mode, base ref, exact HEAD SHA, spec location, previous Reviewed-SHA and adjudicated findings for delta |

Example Engineer prompt (replace the angle brackets):

```text
Role: Engineer. Read AGENTS.md and agent-roles/engineer.md and follow them exactly.
Model / effort: <model> / <effort>. Issue: #<N> <title>.
Branch / worktree: <branch> in <path>. Seams under test: <agreed public interfaces>.
Design: <verbatim design or n/a>. Findings to fix: <adjudicated findings or n/a>.
```

Example review prompt:

```text
Role: Reviewer. Read AGENTS.md and agent-roles/reviewer.md and follow them exactly.
Model / effort: <model> / <effort>. Author vendors: <vendors>. Report only. Never edit.
Worktree: <path>. Axis: <correctness|spec|standards>. Mode: <full|delta>.
Base: <base ref>. HEAD: <SHA>. Spec: <issue or design>.
Previous: <Reviewed-SHA or n/a>. Prior findings: <findings or n/a>.
```

Check the Engineer report against the diff, assertion failure, mutation and actual gate results.
Run any missing gates before merge. Check the review checkout is clean before and after each
review and still at the requested SHA. Discard a review that changed the checkout.

**Claude Code (Anthropic).** Use the `architect`, `engineer` and `reviewer` subagents in
`.claude/agents/` from Claude Code. They use the `opus` alias. Verify the resolved model.
The Architect pins `xhigh`. Set `/effort` to the table value before dispatching an Engineer or Reviewer.
The Engineer's `isolation: worktree` branches from the default branch. Verify the requested base. Reviewers
start in the orchestrator's checkout, so always supply the worktree path. Dispatch all axes
in the same message. Read-only roles still have Bash access. In standalone Claude sessions,
select the model and effort directly and give the same contract and inputs.

**Google Antigravity (optional).** Use Google Gemini 4 Neon directly for a selected role.
Check `agy models` for availability. Select Neon and the table's effort in the app or start
a fresh CLI session in the assigned worktree. For example, for a high-effort review:

```bash
(cd "$worktree" && agy --model gemini-4-neon-high -p "$prompt")
```

For a `gemini-4-neon` assignment, take the effort-specific ID from `agy models` (for example
`gemini-4-neon-xhigh` for planning). For interactive work, omit `-p "$prompt"` and paste the
prompt. Use a clean, read-only checkout for Architect and Reviewer sessions. Print mode alone
does not prevent edits.
Choose the single model so automatic handoffs cannot mix author and reviewer vendors.
See [model selection](https://antigravity.google/docs/models/) and the
[CLI reference](https://antigravity.google/docs/cli/reference/).

**Codex (OpenAI).** Use the full model ID from the row (`gpt-6.3-astra` by default).
For standalone dispatch set `model`, `effort`, `worktree` and `prompt_file` from the assignment.
Use `read-only` for Architect and Reviewer, `workspace-write` for Engineer.

```bash
codex exec --cd "$worktree" --model "$model" -c "model_reasoning_effort=\"$effort\"" \
  --sandbox read-only - < "$prompt_file"
```

**Claude Code → Codex companion.** When using the plugin, resolve its current version and run
the companion directly. The `/codex:*` slash commands require a human. Example Engineer task:

```bash
CODEX_ROOT=$(ls -d ~/.claude/plugins/cache/openai-codex/codex/*/ | sort -V | tail -1)
node "$CODEX_ROOT/scripts/codex-companion.mjs" task --cwd "$worktree" \
  --model "$model" --effort "$effort" --write --prompt-file "$prompt_file"
```

- Use `--write` only for Engineers. If the sandbox blocks a test or a commit, report the
  limitation so the orchestrator can complete the gate in an appropriate environment.
- **Always pass `--cwd`** on `task`, `adversarial-review`, `status`, `result` and `cancel`.
  The plugin keys its jobs and app-server broker by git workspace root.
- Use a read-only `task` for spec and standards. For correctness use
  `node "$CODEX_ROOT/scripts/codex-companion.mjs" adversarial-review --cwd "$worktree" --model "$model" --base "$ref" --scope branch`
  with prior findings as focus text. Use the base ref in round 1 and the previous Reviewed-SHA
  for linear deltas. The shortcut inherits `model_reasoning_effort` from Codex config. Use a
  read-only `task` for correctness if the effort differs or a rewrite requires a range-diff.
- For UI changes include a screenshot or visual check.

Post each round's reports verbatim as a PR `### Code review — round N` comment with one subsection
per axis. Include mode, range, adjudication, `Reviewed-SHA: <HEAD_SHA>` and `Reviewer: <model>`
per axis.

**Process hygiene.** The Codex companion starts an **app-server broker** (an
`app-server-broker.mjs` process plus its `codex app-server` child) **per git workspace root**.
Apply the broker steps only to worktrees that used the companion. Brokers and `--background` task workers are
spawned *detached* (their own session), so killing the shell or process group that launched them
doesn't reach them, and brokers have no idle timeout. The plugin's `SessionEnd` hook tears down only
the broker for the session's own directory. Worktree brokers outlive the session unless you tear them
down, and so does every broker if the session ends abnormally.
- Start companion runs with the Bash tool's `run_in_background`, never in the foreground with a
  timeout. Waiting is the harness's job; killing a run by accident is not.
- Collect each job's output (`codex-companion.mjs result --cwd <worktree> [job-id]`). To abandon a
  run, cancel it (`codex-companion.mjs cancel --cwd <worktree> <job-id>`; `status --cwd <worktree>`
  lists the jobs). `cancel` interrupts the Codex turn and kills the worker's process tree.
- **Before removing a worktree, tear down its broker.** Run the plugin's own `SessionEnd`
  cleanup pointed at that worktree. It shuts down the broker and its app-server, kills this session's
  still-running jobs there, and clears the plugin's state for the worktree:
  ```
  printf '{"cwd":"%s","session_id":"%s"}' "<worktree>" "$CODEX_COMPANION_SESSION_ID" |
    node "$CODEX_ROOT/scripts/session-lifecycle-hook.mjs" SessionEnd
  ```
  Run it while the worktree still exists: the plugin resolves the worktree's git root to find its
  state. This calls an internal plugin script, not a documented command, so re-check it after a plugin
  update.
- Never `pkill -f codex`. It also kills other sessions' runs.
- Processes that tests start are the Engineer's to tear down (`agent-roles/engineer.md`). Any it
  reports under "Left running" are the orchestrator's to stop.

**At session start**, check access to the selected models and efforts. For companion users, check
for stale brokers with `ps -eo pid,etime,command | grep -E '[a]pp-server-broker|[c]odex app-server|[c]odex-companion'`.
Report orphaned processes to the human. Another session may own them.

#### Review-finding adjudication

A strong adversarial reviewer keeps surfacing real defects, including **pre-existing** and
**out-of-scope** ones — that is a feature, not noise. Deciding which findings gate *this* PR is the
**adjudicating agent's** job (the orchestrator), never the reviewer's. After each review round,
classify every finding:

- **In-scope regression the diff introduces** → fix, then run a delta review round over the fix.
- **Out-of-scope / pre-existing / adjacent / scope-creep** → file an issue (area + priority label),
  link it in the `### Code review` comment; it does **not** block this PR.
- **Minor / nit on changed lines** → fix if trivial; otherwise file a low-priority issue.
- **Standards-axis smells** are judgement calls → fix, file, or record a one-line reason for rejecting
  them in the review comment.
- **Spec-axis scope creep** → remove it, or justify it in the PR body and in the review comment.

The review loop exits when every finding is **fixed or filed** — not merely when the verdict reads
`approve`. Merging over a `needs-attention` verdict is allowed **only** when every residual finding has
a filed issue and the adjudication (each finding → fixed / deferred-to-`#N` / false-positive) is
recorded in the review comment. Every deferral issue must exist **before** merge — a `Closes #N` that
silently drops a finding is the exact failure this prevents.

**Anti-abuse:** "out of scope" means genuinely unrelated to the diff's purpose, not a real regression
rationalized away to clear the gate. When in doubt, treat it as in-scope, or ask the human. On the
high-stakes path, human approval on the final SHA is the backstop against mis-scoping a real blocker as
pre-existing.

#### Merge checklist

Run these in order. If any step fails, stop. Don't merge around it. A repo may wrap this checklist in
its own `/merge` skill, but the checklist is the policy.

1. **Review record posted.** The PR has a `### Code review — round N` comment for every round, each
   with every axis's report, the adjudication of each finding (fixed / deferred-to-`#N` /
   false-positive / rejected judgement call) and a `Reviewed-SHA:` trailer.
   - The rounds must chain without gaps: round 1 is `full` from base, and each later round's range
     starts at the previous round's `Reviewed-SHA`.
   - In the last round, every prior finding marked fixed was `verified`.
2. **No lost findings.** Every deferred finding (MINOR, pre-existing, out-of-scope) has an issue that
   already exists and is linked from the review comment.
3. **No SHA drift.** The PR's current head SHA equals the last round's `Reviewed-SHA`. Any commit after
   that review, including a rebase, needs another delta round. That round is not optional.
4. **CI green** on that head SHA.
5. **Human approval on that SHA**, on the high-stakes path only.
6. **Squash-merge.** `Closes #N` closes the issue. If the PR ships only part of the issue, the
   follow-up issue must already exist (see the operational rules below).
7. **Clean up.** Tear down any companion broker (see **Process hygiene**), then remove the
   worktree, delete the branch, and fast-forward the local `main`.

## Landing the Plane (Session Completion)

**When ending a work session, work is NOT complete until `git push` succeeds.**

1. **File issues for remaining work** — before you declare done.
2. **Run quality gates** (if code changed) — tests, linters, builds.
3. **Update issue status** — close finished work, update in-progress items.
4. **Sync and push** — rebase onto the base branch first; a branch behind `origin/main` has not been
   verified against what it will merge into:
   ```bash
   git pull --rebase
   git push
   git status  # MUST show "up to date with origin"
   ```
5. **Clean up** — collect or cancel any Codex jobs this session started, tear down each worktree's
   Codex broker, then remove the worktree once merged and prune remote branches, so no Codex process
   outlives the session (see **Process hygiene**).
6. **Verify** — all changes committed AND pushed.
7. **Hand off** — provide context for the next session.

**Critical rules:** NEVER stop before pushing. NEVER say "ready to push when you are" — YOU push. If
push fails, resolve and retry until it succeeds. Never push to a protected or shared branch unless the
workflow explicitly authorizes it.

## Operational rules learned the hard way

- Merging PRs sequentially moves `origin/main` — every in-flight engineer must rebase before its next
  push.
- Concurrent agents sharing a test database must use unique fixture IDs and per-ID cleanup, never
  `TRUNCATE`.
- A PR that defers part of its issue's scope must file the follow-up issue BEFORE merge (a `Closes #N`
  on a partially-shipped issue silently orphans the rest).
