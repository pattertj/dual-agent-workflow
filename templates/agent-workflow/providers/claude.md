**Claude Code (Anthropic).** Use the `architect`, `engineer` and `reviewer` subagents in
`.claude/agents/` from Claude Code. They use the `opus` alias. Verify the resolved model.
The Architect pins `xhigh`. Set `/effort` to the table value before dispatching an Engineer or Reviewer.
The Engineer's `isolation: worktree` branches from the default branch. Verify the requested base. Reviewers
start in the orchestrator's checkout, so always supply the worktree path. Dispatch all axes
in the same message. Read-only roles still have Bash access. In standalone Claude sessions,
select the model and effort directly and give the same contract and inputs.
