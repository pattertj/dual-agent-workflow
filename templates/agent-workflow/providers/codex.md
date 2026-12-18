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
  read-only `task` for correctness if effort differs, the shortcut omits numeric scores or a rewrite requires a range-diff.
- For UI changes include a screenshot or visual check.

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
