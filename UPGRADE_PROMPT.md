# Upgrade dual-agent-workflow

Open the project that uses the workflow in Claude Code, Codex or Antigravity. Copy the entire
block into a fresh session. For a new installation, use the [install prompt](INSTALL_PROMPT.md).

```text
Upgrade this project's dual-agent-workflow installation to the latest stable release.

1. Read the project's instructions and check Git status. Work on a new branch in an
   isolated worktree. Preserve existing edits and untracked instructions. Inspect
   .dual-agent.lock, .dual-agent.toml, AGENTS.md, provider files, role contracts,
   nested policies and Git history. Identify the installed version and local edits.
   If there is no installation, stop and recommend the install prompt.

2. Find the latest stable release of https://github.com/pattertj/dual-agent-workflow
   with gh api repos/pattertj/dual-agent-workflow/releases/latest --jq .tag_name
   or GET https://api.github.com/repos/pattertj/dual-agent-workflow/releases/latest.
   Fetch that exact tag into a temporary directory outside this project. Read its
   README.md, CHANGELOG.md, COMPATIBILITY.md and SETUP_PROMPT.md. Check the Python
   requirement. Use that checkout's daw executable except for required intermediate
   releases. Never downgrade a newer installation.

3. Summarize the version change, breaking changes and migration path. Compare
   the current model IDs, efforts and release defaults in a table. Offer to retain
   or revise the orchestrator, Architect, and each Engineer and Reviewer for
   frontend, high-stakes backend, routine backend and mechanical work. Include the
   Codex default, Claude Opus and Sonnet, and optional Neon via Antigravity.
   Check that Claude subagent model fields match the generated files. Offer
   lightweight, standard and strict. Confirm the ordered fallback reviewers.
   Require vendor independence under the routing rules. Wait for my choices before edits.

   Show the ordinary and high-stakes review defaults. Ask which confidence floors,
   minimum and maximum rounds, filing, acceptance and reviewer rotation rules to use.
   Keep all reviews after round 1 delta-only. Escalate unresolved work at the cap.

4. Follow the migration path in COMPATIBILITY.md. For a v0.4.0 wizard installation,
   first fetch the v0.5.0 tag separately and run its daw init with the original
   answers to adopt matching files. For older or customized installations, generate
   into an empty directory and compare both versions. Follow SETUP_PROMPT.md for
   a guided merge. Show me a plan for conflicts before resolving them.

5. Preserve project commands, settings, comments, nested rules and custom roles.
   Apply only the agreed configuration changes. For a managed installation, run
   daw diff in the project worktree. Exit 0 means the files match, 1 means changes
   are available, and 2 signals a conflict or invalid input. Resolve errors before
   running daw update. Skip the update if the files match. Review any existing
   GitHub verification workflow separately and ask before changing it.
   For v1.2 hand merges, sync the root author rule, routing, review, merge and reviewer
   contracts. Keep schema 1 and existing v1.1 records. Explain advisory fix verification
   and the optional orchestrator comment rule. Check the verifier pin and Git history
   checkout before enabling that exception.

6. Run daw doctor and daw diff again. Verify the installed version, selected
   clients, model access, TDD skills, role references and project gates.
   Demonstrate daw route backend and daw route high_stakes from the project root.
   Explain any failed or unverified checks and any remaining differences.

7. Report the old and new versions, worktree, branch, model assignments, profile,
   preserved customizations and full diff, including new files. Leave the changes
   for my review. Wait for my approval before installing extra tools, committing,
   pushing or merging.
```
