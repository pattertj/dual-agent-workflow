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
