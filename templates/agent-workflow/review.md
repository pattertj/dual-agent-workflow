# Review procedure

Use the required axes from `agent-workflow/routing.md`.

#### Review axes

Each review round is split into separate **axes**, each run by its own fresh reviewer in parallel, so
that one axis can't mask another. Code that follows every standard can still implement the wrong
thing, and vice versa:

- **correctness**: bugs, regressions, security, resource handling, test quality.
- **spec**: missing or partial requirements, scope creep, wrong implementations, unjustified
  deviations from the design doc. Quote the spec line for each finding.
- **standards**: documented repo standards plus a fixed code-smell baseline, which are always
  MINOR judgement calls.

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

Post each round's reports verbatim as a PR `### Code review — round N` comment with one subsection
per axis. Include mode, range, adjudication, `Reviewed-SHA: <HEAD_SHA>` and `Reviewer: <model>`
per axis.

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

## Optional automated check

When the project uses the GitHub review-record check, add a fenced `daw-review` JSON summary
to the final comment. Include every round, author, actual reviewer, skipped model and finding.
Use the [record format](https://github.com/pattertj/dual-agent-workflow/blob/main/examples/review.json)
and verify the latest head before merge. Keep the full per-axis reports alongside the summary.
