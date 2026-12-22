**Claude Code (Anthropic).** Use the `architect`, `engineer` and `reviewer` subagents in
`.claude/agents/` with [Claude Code v2.1.354 or later](https://code.claude.com/docs/en/model-config).

Use the model selected for the current work type and any fallback. A role with one Claude
model pins its full ID. If a role uses both models, its `model: inherit` setting requires
you to pass `opus` or `sonnet` explicitly at dispatch or first select the exact model in
the parent session. Verify the resolved ID against the routing table. If it differs,
start a fresh session with `claude --model <full-id>` and the shared role contract.

The Architect pins `xhigh`. Set `/effort` to the table value before dispatching an Engineer or Reviewer.
The Engineer's `isolation: worktree` branches from the default branch. Verify the requested base. Reviewers
start in the orchestrator's checkout, so always supply the worktree path. Dispatch all axes
in the same message. Read-only roles still have Bash access. In standalone Claude sessions,
select the model and effort directly and give the same contract and inputs.
