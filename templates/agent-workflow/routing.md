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
- **Use a different model vendor from every author**, even after fixes or a change of tools.
  Astra and Sol are both OpenAI, Opus is Anthropic and Gemini 4 Neon is Google. A different
  client, session or model from the same vendor cannot provide cross-vendor review. Record the
  actual models. If a model is unavailable or the pair conflicts, obtain a valid selection before
  continuing. Keep the review axes and human gate for the work type.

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
Worktree: <path>. Axis: <correctness|spec|standards>. Mode: <full in round 1, delta thereafter>.
Base: <base ref>. HEAD: <SHA>. Spec: <issue or design>.
Previous: <Reviewed-SHA or n/a>. Prior findings: <findings or n/a>.
```

Check the Engineer report against the diff, assertion failure, mutation and actual gate results.
Run any missing gates before merge. Check the review checkout is clean before and after each
review and still at the requested SHA. Discard a review that changed the checkout.
