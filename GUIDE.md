# Cross-vendor agent workflow — a guide for newcomers

This explains cross-vendor review from the ground up: what it is, why it's
shaped this way, how to stand it up in a repo, and how a normal day of work flows through it. If you've
never run a two-agent workflow before, start here.

---

## 1. The one-sentence idea

**Choose an Engineer and a fresh Reviewer from different model vendors for each type of work.**

Everything else in `AGENTS.md` — the routing table, the pipeline, the merge gates — exists to serve
that rule and to keep the process honest.

## 2. Why bother (the problem it solves)

An AI that reviews its own work is a bad reviewer. It's anchored to the choices it just made, it shares
the same blind spots, and it tends to rubber-stamp. You get the *feeling* of review without the
substance.

Using a **different vendor** for review breaks that:

- **Independence by construction.** The reviewer literally did not write the code and doesn't share the
  author's model biases, so it catches things a self-review never would.
- **Two model families, two sets of blind spots.** Different model families can fail differently. Where they
  disagree is exactly where the interesting bugs live.
- **A paper trail.** Findings get written down, adjudicated, and resolved with a recorded reason — so
  nothing quietly disappears.

The cost is coordination overhead, which is why the process scales *down* for cheap changes (one light
review) and *up* for risky ones (a full staged pipeline + human sign-off).

## 3. The cast

| Role | Who | What they do |
|---|---|---|
| **Orchestrator** | Your selected coordinator | Plans the work, dispatches roles, and adjudicates findings. |
| **Architect** | The Planning model | Traces risky changes, confirms the cause and defines a test plan. Read-only. |
| **Engineer** | The model assigned to the work type | Implements the change test-first in an isolated worktree. |
| **Reviewer** | A different vendor from every author in the review scope | Reviews one axis, reports findings, never edits. |
| **Human** | You | Approve the final SHA for high stakes and all strict changes. |

Start a new Reviewer session for each axis and round. The Engineer normally applies fixes. The orchestrator
records findings, decisions and the exact commit that each Reviewer inspected.

## 4. Choose the models

The [setup wizard](adopt.py) asks who coordinates the work, who designs high-stakes changes, and
who writes and reviews each kind of code. The [default routes](README.md#choose-a-model-for-each-job)
use Claude Opus 5.6 for planning, coordination and UI. Codex uses GPT-6.3 Astra for backend work,
mechanical edits and UI review. GPT-6.2 Sol is an optional OpenAI alternative.

**Example with both Claude models.** Keep Opus 5.6 for planning and choose Sonnet 5.6
for frontend work. Choose Astra for frontend review. Both Claude models use Anthropic,
so switching between them cannot satisfy the independent review rule. When one role
uses both models, follow the [Claude dispatch instructions](templates/agent-workflow/providers/claude.md).

**Example with Google.** Choose Neon for frontend work and Astra for frontend review. Choose
Astra for high-stakes backend work and Neon for its review. You can keep Claude as coordinator,
or select Neon or Astra for that job too. Start Antigravity in the assigned worktree, choose
Gemini 4 Neon at the specified effort and give it the prompt from `agent-workflow/routing.md`. Check that
it reports the intended model, worktree, axis and SHA. A Neon agent in another session still
belongs to Google and cannot review a Neon implementation.

Split a change that spans UI and high-stakes logic. If the parts cannot be separated, the
high-stakes route governs. The human gate follows the risk even when the models change.

## 5. Where instructions live

- `AGENTS.md` holds the gates and links to `agent-workflow/` for routes, dispatch, review and merge.
  Check nested policies before editing a subtree.
- `agent-roles/` holds three shared contracts. Each role gets its contract plus the inputs for
  this issue. The Claude subagents in `.claude/agents/` point to these same files.
- `CLAUDE.md`, if present, imports `@AGENTS.md`. Antigravity reads `AGENTS.md` alongside
  `GEMINI.md` and workspace rules. Check those files for conflicts. When you open the root,
  Antigravity skips discovery in subdirectories. See [Google's discovery rules](https://antigravity.google/docs/customization-discovery/).

## 6. Set up a project

Follow the [quick start](README.md#quick-start) in an isolated project worktree. Use the
[setup prompt](SETUP_PROMPT.md) for an existing policy. Check that the project gates match CI,
that the base ref and issue links match the project, and that each selected client loads the policy.
For example, ask each client “Who reviews a change to our login service? Which gates apply?”
Compare the answers with the installed table and the project's definition of high stakes.

## 7. A normal day with the default routes

**Small change** (fix a typo'd label, tweak a query):
1. You describe the change to Claude.
2. Claude routes it (UI → it builds; backend → it dispatches Codex), test-first, in a worktree.
3. Review the full change. Apply the review thresholds. Review any fixes as deltas.
4. CI green → squash-merge → issue closed. Done.

**High-stakes change** (touches `{{HIGH_STAKES_DOMAIN}}`):
1. **Architect** (Claude, read-only) confirms the root cause and writes a design doc.
2. **Engineer** (Codex Astra) implements it with the `tdd` skill: one slice at a time at the seams the
   design names, red test first, watch it fail, then make it pass. It runs the full suite +
   integration (if configured) + lint, opens a PR, and reports its evidence.
3. **Reviewers** (fresh Claude, one per axis: correctness, spec, standards) review the *entire* diff
   in round 1 and report findings. Each later round reviews only the fix commits since the last
   round: it checks every fix actually fixed its finding, then looks for new problems the fixes
   introduced. Codex fixes them. Use fresh reviewers, two rounds minimum and five maximum
   by default. Escalate unresolved work at the limit.
4. **You approve the final commit SHA.** (Strict also requires approval for ordinary work.)
5. Merge, close the issue, clean up the worktree.

## 8. The rules people trip over

- **Score confidence and impact separately.** A reproducible nit still needs no issue. A major
  defect needs a score of 85 to block ordinary standard work. See [review settings](README.md#review-thresholds-and-limits).
- **Reviewers never edit.** Each reviewer handles one axis. Spec checks every PR body claim
  against the diff or evidence, including checks run and conditions where behaviour stays
  unchanged. Standards checks docs, policy files and runbooks for contradictions in the same PR.
- **Route fixes by impact.** Each blocking fix needs its original axis. Keep `fixed` for
  advisory changes and set `verified_by: correctness`. The next correctness reviewer checks
  those IDs. A comment, prose or test-name delta alone needs correctness if no blocking fix
  remains. Check that executable lines, directives and test selection stay unchanged.
- **Keep author independence.** Exclude all authors across the PR except for the
  [verified comment case](README.md#polish-and-author-independence). On ordinary, non-strict
  work the orchestrator can reword Python comments alone. Record authors on all rounds.
  A fresh session of the Engineer model checks that one commit from a different vendor.
  Keep substantive edits, docs, test names and pending blocking fixes on the normal route.
- **Record the decision.** Verify fixes, link approved deferrals and explain accepted risks and
  dismissals. A blocking dismissal requires counterevidence.
- **Fresh reviewer every round.** Re-using the same reviewer anchors it to its earlier take. New one
  each time.
- **Only round 1 sees the whole change.** Later rounds review the complete delta, so make round 1
  thorough. Engineers add fixes as new commits rather than amending or rebasing mid-review, which
  keeps each delta small and readable.
- **Everyone works in their own worktree.** Two agents in one checkout will clobber each other and leak
  edits into `main`.
- **Avoid automatic follow-ups.** Apply issue thresholds to pre-existing defects.
  Keep polish advisory. Only newly exposed critical defects can block outside the changed code.
- **Not done until it's pushed.** A finished-but-unpushed branch is stranded work.

## 9. When *not* to use the full pattern

- Solo throwaway scripts, spikes, or scratch work — the ceremony isn't worth it.
- Repos with only one model vendor available — cross-vendor review can't happen, so simplify instead of
  faking it.
- Standalone ordinary docs and comments outside strict mode can skip review. A new SHA on
  a reviewed PR always needs another delta.

Scale the process to the risk. The staged pipeline is for the scary stuff; a one-line CSS fix gets one
quick review and ships.
