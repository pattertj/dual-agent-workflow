# Project routes

{{PROFILE_RULES}}

### Models

Use this project's selections for every dispatch. Planning is the read-only Architect role.
The orchestrator coordinates work and adjudicates findings. Each implementation row selects
both the Engineer and its independent Reviewer.

| Work | Model | Effort | Reviewer | Review effort |
|---|---|---|---|---|
{{ROUTES}}

{{FALLBACKS}}

- High-stakes means {{HIGH_STAKES_DOMAIN}} backend logic and logic-bearing migrations. Split
  frontend/UI and high-stakes logic when possible. Otherwise use the high-stakes row for both.
  UI alone uses Frontend. Ordinary services, reads, CRUD and glue use Routine backend.
- **Exclude every author vendor across the PR** for the full review and ordinary deltas.
  The sole exception below isolates a verified orchestrator comment from that author set.
  Astra uses OpenAI. Opus and Sonnet share Anthropic. Neon uses Google. A different
  client, session or model from the same vendor cannot provide cross-vendor review. Record the
  actual models. If a model is unavailable or the pair conflicts, obtain a valid selection before
  continuing. Keep the review axes and human gate for the work type.

### Optional orchestrator comment fix

For ordinary work outside strict mode, the orchestrator alone may reword full-line Python
comments in one direct child of the last reviewed SHA. No blocking fix may be pending.
Check the exact limits in `agent-workflow/review.md` before editing in an isolated worktree.
For all other edits use the Engineer. Strict and high-stakes work always excludes every PR author.

1. Record nonempty `authors` aliases on **every** round, including all coauthors of the full
   diff in round 1 and each subsequent range. For an empty confirmation repeat the prior
   authors. Check the commit list and dispatch reports. Keep the union in PR-level `authors`.
2. Set `polish_only: true` on the orchestrator's delta. Preview with
   `daw route WORK --previous-reviewer MODEL --orchestrator-polish`. Dispatch a fresh
   correctness reviewer using the configured Engineer model at review effort. Exclude the
   orchestrator vendor. Stop if the vendors match or the model is unavailable.
3. Run `daw verify` with the Git history before merge. Never accept a label alone.
   In all other rounds exclude the union of authors of all non-exception rounds, even
   after fixes. Include the orchestrator if it also wrote any other change.
   Without round authors, exclude every PR author throughout.

#### Model routing & cross-vendor review (dispatch mechanics)

The orchestrator starts a fresh session for each role, including one per review axis per round.
Follow the reviewer rotation and limits in `agent-workflow/review.md`.
Use only the tools selected in **Models**. If direct dispatch is unavailable, hand the same prompt
to a fresh session in the named worktree and collect the report. Dispatched agents follow their
role contract. Only the orchestrator publishes review comments and records a disposition for each finding.

**Dispatch inputs.** Start each prompt with the assigned role, model, effort and the instruction
to read `AGENTS.md` and the role contract. Supply these inputs:

| Role | Contract | Inputs |
|---|---|---|
| Architect | `agent-roles/architect.md` | Issue, spec and checkout for read-only inspection |
| Engineer | `agent-roles/engineer.md` | Issue, branch, isolated worktree, agreed seams, design verbatim if present, findings to fix |
| Reviewer | `agent-roles/reviewer.md` | Excluded author vendors, worktree, axis, mode, base ref, exact HEAD SHA, PR body and evidence, spec location, previous Reviewed-SHA and adjudicated findings for delta |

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
Worktree: <path>. Axis: <correctness|spec|standards>. Mode: <full in round 1, delta thereafter>.
Base: <base ref>. HEAD: <SHA>. Spec: <issue or design>. PR body and evidence: <text or links>.
Previous: <Reviewed-SHA or n/a>. Prior findings: <findings or n/a>.
```

Check the Engineer report against the diff, assertion failure, mutation, reuse and actual gate results.
Save its Friction section when you receive it, unless it says "none". Keep one PR comment headed
`### Friction` and update it in place, with one entry per report labelled by the report's commit SHA.
If no PR exists yet, save the entry on the task and move it to the PR comment when the PR opens.
Run any missing gates before merge. Check the review checkout is clean before and after each
review and still at the requested SHA. Discard a review that changed the checkout.
