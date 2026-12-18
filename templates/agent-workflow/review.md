# Review procedure

Read `agent-workflow/routing.md` for the work type and required axes. Use these project settings.

{{REVIEW_SETTINGS}}

## Scope and rounds

1. Start a fresh reviewer per required axis in parallel. Separate correctness, spec and
   standards. Use an eligible vendor independent of every author. When distinct reviewers
   are preferred, pass `--previous-reviewer MODEL` to `daw route` on later rounds. Prefer
   the first available configured vendor different from the last reviewer. If only one
   independent vendor is available, start a new session with that vendor.
2. Review the **full PR only in round 1**. Every subsequent round is **delta only** from
   the last Reviewed-SHA, including strict and high-stakes reviews. After a rewrite use
   the range-diff in `agent-roles/reviewer.md`. Check CI on the new head.
3. Verify prior fixes first. Run correctness plus every axis with pending fixes.
   Pass `--fixed-axis AXIS` for each such axis when routing a delta. Only
   unresolved fixes, defects introduced by the delta (including regressions in callers)
   and critical defects it newly exposes can block. Leave unchanged code outside the
   delta. Never reopen a round for an unchanged minor issue.
4. Meet the minimum rounds. If the head is unchanged and no fixes await verification,
   a fresh reviewer confirms the empty delta. Record `empty_delta: true`, the identical
   previous and current SHA, correctness and empty findings. Only use this to meet the
   minimum. Never manufacture a commit or repeat a full review.
5. Stop at the maximum. If unresolved blockers, unverified fixes or a changed SHA remain,
   escalate to a human. A human can authorize a revised limit through project policy.
   Continue the same delta chain. Reaching the limit never authorizes a merge.

## Score and triage

Each reviewer follows `agent-roles/reviewer.md`. Record severity, an integer confidence
from 0 to 100, a failure condition and evidence. Classify impact independently from certainty.
The orchestrator applies the table above after discovery. Each threshold is inclusive.

- Block only relevant defects meeting both their confidence and minimum blocking severity.
  Below the floor, treat scores of 70 or higher as advisory and discard weaker speculation.
  Verify low-confidence security, data-loss and financial concerns with a targeted test or
  trace before disposition. Record the result and rescore confirmed defects.
- MINOR and NIT never block. Dismiss nits. Minor fixes are optional during active work.
  Avoid extra commits just for polish. Filing a minor issue requires the configured opt-in,
  the minor confidence threshold and explicit human approval on the final SHA.
- Give every recorded finding one disposition. An advisory observation needs no issue.
  Never relabel an introduced regression as pre-existing to bypass a gate.

| Disposition | Required evidence |
|---|---|
| fixed | Fix commit and verification in a later delta. Carry incomplete fixes forward by ID. |
| deferred | Reason and an existing issue. Meet the filing threshold. Obtain final-SHA human approval for blocking deferrals. |
| accepted | Document the residual risk and reason. Check that acceptance is enabled. Obtain final-SHA human approval for blocking risks. |
| dismissed | Give the reason. Disprove a blocking claim with specific counterevidence. |

Post a PR comment headed `### Code review — round N` with each axis report, mode, range,
decisions, `Reviewed-SHA:` and `Reviewer:`. A verdict alone cannot clear an unresolved finding.
Only the Engineer edits code. Verify the final SHA before merge.

## Optional automated check

Include a fenced `daw-review` JSON summary with the final comment. Record all rounds, authors,
actual reviewer models, fallback reasons, scores, evidence, dispositions and fix verification.
Use the [record format](https://github.com/pattertj/dual-agent-workflow/blob/v1.1.0/examples/review.json).
Mark newly created follow-ups with `issue_created: true`. Keep one final JSON record per PR
for `daw metrics`. Keep full axis reports alongside the summary.
